import os
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import google.generativeai as genai

genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
model = genai.GenerativeModel('gemini-2.5-flash')

@csrf_exempt
def chat_view(request):
    if request.method != 'POST':
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)

    try:
        body = json.loads(request.body)
        user_message = body.get('message', '').strip()

        if not user_message:
            return JsonResponse({"error": "Message vide"}, status=400)

        system_prompt = "Tu es un assistant pour une école marocaine. Réponds en français."
        full_prompt = f"{system_prompt}\n\nQuestion: {user_message}"

        response = model.generate_content(full_prompt)
        answer = response.text

        return JsonResponse({"response": answer})

    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)
    except Exception as e:
        return JsonResponse({"error": "Erreur serveur"}, status=500)