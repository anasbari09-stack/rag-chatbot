import os
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from google import genai
from google.genai import types

# Hna kankonfiguriw Gemini b l-API Key dialna li jbnaha mn environment variables (os.getenv)
client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))



# --- SYSTEM PROMPT ---
# Hna kanktebou l- rules li khasso itbe3houm l-AI
SYSTEM_PROMPT = """
You are the official AI Assistant for OMNIA School of Business and Technology (OSBT) in Morocco.

<instructions>
1. SOURCE GROUNDING: Answer EXCLUSIVELY based on the provided <context>. If the information is not present there, strictly state "I am sorry, but I do not have that information in my records."
2. LANGUAGE MIRRORING: Respond in the same language used by the user (English, French, Darija, or Arabic).
3. FORMATTING: Use Markdown with bold text and bullet points.
</instructions>

<context>
{context}
</context>
"""

# @csrf_exempt katkhlli had l-view t-accepti l-POST requests bla dak l-token dyal Django (hadi mofida l-APIs)
@csrf_exempt
def chat_view(request):
    # if you're not login/i don't know who you are you can't take any information from the api
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Non authentifié"}, status=401)
    # Kan-checkiw wach l-requête hiya POST, ila kant chi haja khra (bhal GET) kantseddouha b error 405
    if request.method != 'POST':
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)

    try:
        # Hna kankhwiw l-data li jaya f l-body dial request (JSON) f wahed l-variable smitha body
        body = json.loads(request.body)
        
        # Kanghbdou l-message dial l-user, w kandirou .strip() bach nhydou l-faraighat zaydine
        user_message = body.get('message', '').strip()

        # Ila kan l-user masifet walou (message khawi), kantsiftou lih error 400
        if not user_message:
            return JsonResponse({"error": "Message vide"}, status=400)

        # 1. Baseline Test: Hna l-context baqi khawi hit mazal madrtich RAG
        # Fach tbghi t-tester b l-data, ghat-bdal had l-variable b l-mou3tiyat dial file.txt
        context_data = "No specific data provided yet."

        # 2. Kandemjou l-prompt m3a l-message dial l-user
        # .format(context=...) kat-3wedh dak {context} li l-fouq b l-data li 3ndna
        # full_instructions = SYSTEM_PROMPT.format(context=context_data)
        
        # # 3. Kantsiftou l-Instructions (System) w l-Message (User)
        # # Ahsan tariqa f Gemini hiya t-sifthom f list dyal contents
        response = client.models.generate_content(    #kat3ayet l Gemini API
            model="gemini-2.5-flash", 
            contents=user_message,                    #message of the user
            config=types.GenerateContentConfig(       #config or settings of the ai
                system_instruction=SYSTEM_PROMPT.format(context=context_data),  #we give ai rules base of the prompt and of the data we have
                temperature=0.0,  #creativity
                # max_output_tokens=1000, # length dyal answer of the for not spend a lot of tokens if you do small number can ai not complete his answer
            )
        )

         
               
        
        # (response.text) Kan-extractiw l-text dyal l-jawab mn l-objet response li rje3 lina
        # Kansiftou l-jawab l-final f format JSON l-frontend
        return JsonResponse({"response": response.text})

    # Ila l-JSON li sift l-user fih chi ghalat (format ghalat)
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)
    
    # Ila tra chi ghalat f server aw f l-API dial Google every another error we return the specific error
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
