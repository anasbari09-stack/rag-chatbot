import os
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from google import genai
from google.genai import types
from .models import Conversation
from django.db import transaction
from .context_provider import get_context
from django.shortcuts import render, redirect
from .services import (
    get_or_create_conversation,
    get_conversation_history,
    save_message,
    build_gemini_contents
)

# Initialize once at module level — not inside the view function
# Why? Creating a client is expensive. If you put it inside the view,
# it runs on EVERY request. Module-level runs once when Django starts.
gemini_client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))

# This is the "Identity" of our bot. We use XML-style tags (<instructions>) 
# because LLMs are trained to understand structure. It's harder for the AI to "break" these rules.
SYSTEM_PROMPT="""
You are the official AI Assistant for OMNIA School of Business and Technology (OSBT) in Morocco.

<instructions>
1. SOURCE GROUNDING: Only answer using the <context>. (Prevents Hallucinations)
2. LANGUAGE MIRRORING: If they speak Darija, you speak Darija. (User Experience)
3. HONESTY: Don't guess. (Trust)
</instructions>

<context>
{context}
</context>
"""

@csrf_exempt
def chat_view(request):
    # --- STEP 1: AUTHENTICATION GUARD ---
    # Security First. If we don't know who you are, we don't talk to you.
    if not request.user.is_authenticated:
        return JsonResponse({"error":"Non authentifié"}, status=401)
    
    # --- STEP 2: PROTOCOL VALIDATION ---
    # We only accept POST because we are "Creating" data (Messages).
    if request.method != "POST":
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)
    
    # --- STEP 3: Parse and validate input (DEFENSIVE PARSING) ---
    # Users (and hackers) send bad data. We wrap this in 'try' to catch crashes.
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error":"JSON invalide"}, status=400)

    # --- STEP 4: DATA SANITIZATION ---
    # .strip() removes empty spaces. We also limit length to 2000 to prevent "Prompt Injection" 
    # or someone trying to break our DB with a massive text.
    user_message = body.get('message', '').strip()
    conversation_id = body.get('conversation_id')

    if not user_message or len(user_message) > 2000:
        return JsonResponse({"error": "Message invalide"}, status=400)
    
    # --- STEP 5: STATE MANAGEMENT (Get or create conversation) ---
    # We retrieve the conversation. Inside this service, we check if the user OWNS it.
    conversation, is_new = get_or_create_conversation(
        user=request.user,
        conversation_id=conversation_id,
        first_message=user_message
    )

    if conversation is None:
        return JsonResponse({"error": "Conversation non trouvée"}, status=404)
    
    # --- STEP 6: THE "CLEAN PIPELINE" LOGIC ---
    # Fetch history BEFORE saving the new message to avoid the "Double Message Bug."

    history = get_conversation_history(conversation, max_messages=20)

    

    # --- STEP 7: PROMPT ENGINEERING ---
    # This is where the "RAG" happens. We inject school data into the prompt.
    # Temperature 0.0 = "Deterministic." It means the AI won't be "creative" or "random."
    context, chunks_count = get_context(
    user_message=user_message,
    conversation_history=history
)
    grounded_prompt = SYSTEM_PROMPT.format(context=context)
    
    contents = build_gemini_contents(history, user_message)
    print(f"### The contents ###\n{contents}")
    # --- STEP 8: THE EXTERNAL API CALL ---
    try:
        response = gemini_client.models.generate_content(
            model="gemini-2.5-flash",
            contents = contents,
            config=types.GenerateContentConfig(
                system_instruction=grounded_prompt,
                temperature=0.0,
                max_output_tokens=800,
            )

        )
        answer = response.text

    except Exception as gemini_error:
        # FAIL-SAFE: We log the error internally but give the user a polite message.
        print(f"Gemini error: {gemini_error}")
        return JsonResponse({"error": "Le service IA est temporairement indisponible"}, status=503)
    
    # Step 9: Save user and bot response
    # Gemini succeeded — now save both messages atomically
    # If the database save fails, both saves are rolled back together
    # You never get a user message without a bot response
    with transaction.atomic():
        save_message(conversation, role="user", content=user_message)
        save_message(conversation, role="assistant", content=answer,chunks_retrieved=0)


    # --- STEP 10: API CONTRACT ---
    # We return exactly what the Frontend needs to update the UI.
    return JsonResponse({
        "response": answer,
        "conversation_id": conversation.id,
        "is_new_conversation": is_new
    })

    
# Add to chatbot/views.py

def conversations_view(request):
    """
    GET /api/conversations/
    
    Returns all conversations for the authenticated user.
    No @csrf_exempt needed — GET requests don't modify data
    and aren't vulnerable to CSRF.
    """
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Non authentifié"}, status=401)

    if request.method != 'GET':
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)

    conversations = request.user.conversations.all()
    # Meta ordering handles newest-first already, but explicit is clearer

    data = []
    for conv in conversations:
        # Get last message for preview
        last_message = conv.messages.order_by('-created_at').first()
        
        preview = ""
        if last_message:
            preview = last_message.content[:80]
            if len(last_message.content) > 80:
                preview += "..."

        data.append({
            "id": conv.id,
            "title": conv.title,
            "created_at": conv.created_at.isoformat(),
            "message_count": conv.messages.count(),
            "last_message_preview": preview,
            "last_message_role": last_message.role if last_message else None
        })

    return JsonResponse({"conversations": data})


def conversation_detail_view(request, conversation_id):
    """
    GET /api/conversations/{id}/messages/
    
    Returns all messages in a specific conversation.
    The conversation must belong to the authenticated user.
    """
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Non authentifié"}, status=401)
    
    if request.method != "GET":
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)
    
    try:
        conversation = Conversation.objects.get(
            id=conversation_id,
            user=request.user
        )
    except Conversation.DoesNotExist:
        # SECURITY: return 404 not 403
        # Why? If you return 403 "forbidden", you confirm the conversation
        # exists. If you return 404 "not found", the requester learns nothing.
        # This is called "security through obscurity" — not always right, but
        # correct for user data isolation.
        return JsonResponse({"error": "Conversation non trouvée"}, status=404)
    
    messages = conversation.messages.all()

    return JsonResponse({
        "conversation":{
            "id": conversation.id,
            "title":conversation.title,
            "created_at":conversation.created_at,
            "message_count":messages.count()
        },
        "messages":[
            {
            "id":msg.id,
            "role":msg.role,
            "content":msg.content,
            "created_at":msg.created_at,
            "chunks_retrieved":msg.chunks_retrieved
        }
        for msg in messages
        ]
    })

@csrf_exempt
def delete_conversation_view(request, conversation_id):
    """
    DELETE /api/conversations/{id}/
    
    Permanently deletes a conversation and all its messages.
    Only the owner can delete their own conversations.
    """
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Non authentifié"}, status=401)
    
    if request.method != 'DELETE':
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)
    
    # check authorization
    try:
        conversation = Conversation.objects.get(
            id = conversation_id,
            user = request.user
        )
    except Conversation.DoesNotExist:
        return JsonResponse({"error": "Conversation non trouvée"}, status=404)
    
    message_count = conversation.messages.count()
    conversation.delete() # CASCADE deletes all messages

    return JsonResponse({
        "message": "Conversation supprimée",
        "deleted_messages": message_count
    })


@csrf_exempt
def rename_conversation_view(request, conversation_id):
    """
    PATCH /api/conversations/{id}/rename/
    
    Renames a conversation title.
    Only the owner can rename their own conversations.
    Uses PATCH because we're partially updating one field.
    (PUT would mean replacing the whole object.)
    """
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Non authentifié"}, status=401)
    
    if request.method != 'PATCH':
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)
    
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)
    
    new_title = body.get('title', '').strip()
    if not new_title:
        return JsonResponse({"error": "Titre requis"}, status=400)
    
    try:
        conversation = Conversation.objects.get(
            id=conversation_id,
            user=request.user  # ownership check — same pattern as delete
        )
    except Conversation.DoesNotExist:
        return JsonResponse({"error": "Conversation non trouvée"}, status=404)
    
    # Truncate to match model's max_length=200
    conversation.title = new_title[:200]
    conversation.save()
    
    return JsonResponse({
        "message": "Titre mis à jour",
        "title": conversation.title
    })



def login_page(request):
    # Already logged in? Redirect to chat
    if request.user.is_authenticated:
        return redirect('/chat/')
    return render(request, 'login.html')


def register_page(request):
    if request.user.is_authenticated:
        return redirect('/chat/')
    return render(request, 'register.html')


def chat_page(request):
    # Not logged in? Redirect to login
    if not request.user.is_authenticated:
        return redirect('/login/')
    return render(request, 'chat.html')