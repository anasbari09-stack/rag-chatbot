from django.shortcuts import render

# Create your views here.
from django.http import JsonResponse

def chat_view(request):
    return JsonResponse({"message": "Serveur opérationnel"})


