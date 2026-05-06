import json
from django.http import JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
import re

@csrf_exempt
def register_view(request):
    if request.method != 'POST':
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)
    
    try :
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)
    
    username = body.get('username', '').strip()
    email = body.get('email', '').strip()
    password = body.get('password', '').strip()

    if not username:
        return JsonResponse({"error": "Username requis"}, status=400)
    
    if not password:
        return JsonResponse({"error": "Password requis"}, status=400)
    
    if len(username) < 3:
        return JsonResponse({"error": "Username trop court (min 3 caractères)"}, status=400)
    
    if len(password) < 8:
        return JsonResponse({"error": "Password trop court (min 8 caractères)"}, status=400)
    
    # Check for uppercase
    if not re.search(r'[A-Z]', password):
        return JsonResponse({"error": "Le mot de passe doit contenir au moins une lettre majuscule"}, status=400)
        
    # Check for lowercase
    if not re.search(r'[a-z]', password):
        return JsonResponse({"error": "Le mot de passe doit contenir au moins une lettre minuscule"}, status=400)
        
    # Check for numbers
    if not re.search(r'[0-9]', password):
        return JsonResponse({"error": "Le mot de passe doit contenir au moins un chiffre"}, status=400) 
        
    # Check for symbols (special characters)
    if not re.search(r'[!@#$%^&*(),.?":{}|<>+=\-_]', password):
        return JsonResponse({"error": "Le mot de passe doit contenir au moins un caractère spécial"}, status=400) 
    
    if ' ' in username:
        return JsonResponse({"error": "Username ne peut pas contenir d'espaces"}, status=400)
    
    if User.objects.filter(username = username).exists():
        return JsonResponse({"error": "Ce username est déjà utilisé"}, status=409)
    
    try:
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
    )
    except:    # in the  race condition(f7alat nadira ila 2 users dakhlo with the same username in the same milisecond )should our programe handle also this case even is rare
        return JsonResponse({"error": "Ce username est déjà utilisé"}, status=409)

    return JsonResponse({
        "message": "Compte créé avec succès",
        "user_id": user.id,
        "username": user.username
    }, status=201)

    
@csrf_exempt
def login_view(request):
    if request.method != 'POST':
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)
    
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)
    
    username = body.get('username', '').strip()
    password = body.get('password', '').strip()

    if not username or not password:
        return JsonResponse({"error": "Username and password required"}, status=400)
    
    # authenticate() does two things:
    # 1. Finds the user by username
    # 2. Hashes the submitted password and compares to stored hash
    # Returns User object if match, None if not
    user = authenticate(request, username=username, password=password)

    if user is None:
        # CRITICAL: same error message whether username doesn't exist
        # OR password is wrong. Never specify which.
        return JsonResponse({"error": "Identifiants incorrects"}, status=401)
    
    # Creates session in database, sets cookie on response
    login(request, user)

    return JsonResponse({
        "message": "Conexion réussie",
        "username": user.username,
        "user_id": user.id
    })

@csrf_exempt
def logout_view(request):
    # Engineering Coice: I use POST for logout
    #why? because logout changes data on the server (it deletes a session)
    #if it was a GET request , a browser might "pre-fetch" the link and 
    # and accidently log the user out(had l3ayba kyna in modern browser , lbrowser bach ikone sri3 kisefete pre request FOR THE LINKS limkine idkhol lihom user
    if request.method != 'POST':
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)
    
    # GUARD CLAUSE: Don't try to log out someone who isn't even logged in.
    # It wastes server resources and doesn't make logical sense.
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Pas de session active"}, status=400)
    
    # the action: This function does two physical things
    # 1. it deletes session From DATA BASE
    # 2. it tells the browser to delete the "session_id" cookie
    logout(request)

    return JsonResponse({"message": "Déconection réussie"})

def profile_view(request):
    """
    This is a GET endpoint. We don't use @csrf_exempt here 
    because GET requests (reading data) are safe by default in Django.
    """

    # THE GATEKEEPER: This is the most common pattern in backend engineering.
    # If the user has no valid session cookie, we stop them immediately.
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Non authentifié"}, status=401)
    
    # DATA RETRIEVAL: Since the guard passed, "request.user" now is a full object containing all the information  From DATA BASE 
    return JsonResponse({
        "user_id": request.user.id,
        "username": request.user.username,
        "email":request.user.email,
        # .isoformat() turns a Python date object into a standard string 
        # that any Frontend (React, Vue, JavaScript) can easily read.
        "date_joined": request.user.date_joined.isoformat(),
        # Performance Tip: This counts the rows in the conversation table
        # linked to this specific user. It's efficient because it happens
        # inside the DATA BASE, not in python memory
        "conversation_count": request.user.conversations.count() 
    })

