# This file contains business logic, separate from HTTP handling
from .models import Conversation, Message

def get_or_create_conversation(user, conversation_id=None, first_message=""):
    """
    Get an existing conversation or create a new one.
    
    Why a service function instead of inline in the view?
    1. Testable in isolation — no HTTP request needed to test this
    2. Reusable — if you add a WhatsApp endpoint later, same logic
    3. Readable — view becomes a thin HTTP layer, logic lives here
    
    Returns: (conversation, is_new) tuple
    """
    if conversation_id is not None:
        try:
            conversation = Conversation.objects.get(
                id = conversation_id,
                user = user  # check security(authorization) is this conversation_id linked to user or not if not you can't see a conversation not billong to you
            )
            return conversation , False
        except Conversation.DoesNotExist:
            # Return None to signal not found
            return None, False
        
    # Create new conversation
    # Use first 60 chars of message as title — meaningful and automatic
    title = first_message[:60] if first_message else "Nouvelle conversation"
    conversation = Conversation.objects.create(user=user, title=title)
    return conversation, True

def get_conversation_history(conversation, max_messages=20):
    """
    Retrieve recent messages formatted for Gemini.
    
    Why max_messages=20?
    Balance between context and token cost.
    20 messages = roughly 2000-4000 tokens of history.
    Enough for coherent conversation, not enough to hit limits.
    
    Why most recent? Recent context is most relevant.
    A student asking "et le samedi?" needs the last 3 messages,
    not the conversation from 3 days ago.
    
    Returns: list of dicts formatted for Gemini API
    """
    messages = conversation.messages.order_by('-created_at')[:max_messages]

    # Reverse to chronological order (we got them newest-first)
    messages = list(reversed(messages))

    history = []
    for msg in messages:
        # Gemini requires 'model' instead of 'assistant'
        gemini_role = "model" if msg.role == "assistant" else "user"

        history.append({
            "role": gemini_role,
            "content":msg.content
        })

    return history

def save_message(conversation, role, content, chunks_retrieved=0):
    """
    Save a message to the database.
    
    Why a separate function for this?
    Because you'll call this from multiple places — save user message
    before the API call, save bot response after. Single function,
    consistent behavior, one place to change if needed.
    """
    return Message.objects.create(
        conversation=conversation,
        role=role,
        content=content,
        chunks_retrieved=chunks_retrieved
    )

def build_gemini_contents(history, current_message):
    """
    Build the contents list for Gemini API.
    
    Why separate from the view?
    The format Gemini expects might change. Having it in one
    place means you change it once, not in every view that
    calls Gemini.
    """
    contents = []
    
    for msg in history:
        contents.append({
            "role":msg["role"],
            "parts":[{"text": msg["content"]}]
        })

    # Add current message
    contents.append({
        "role": "user",
        "parts":[{"text": current_message}]
    })

    return contents

