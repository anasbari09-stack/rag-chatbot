from django.urls import path
from . import views, auth_views

urlpatterns = [
    # Path: /api/auth/register/
    # Name: 'register' is like a "nickname." In your code, you use the nickname 
    # instead of the full URL. If you change the URL later, your code won't break!
    # Auth endpoints
    path('auth/register/', auth_views.register_view, name='register'),
    path('auth/login/', auth_views.login_view, name='login'),
    path('auth/logout/', auth_views.logout_view, name='logout'),
    path('auth/profile/', auth_views.profile_view, name='profile'),
    
    # chat
    path('chat/', views.chat_view, name='chat'),

    # Conversations
    path('conversations/', views.conversations_view, name='conversations'),
    # The '<int:conversation_id>' is a PLACEHOLDER. 
    # If the user goes to /conversations/45/messages/, 
    # Django captures the number '45' and sends it to your function.
    # We use 'int' to ensure the user doesn't type text where we expect a number.
    path('conversations/<int:conversation_id>/messages/',
         views.conversation_detail_view, name='conversation-detail'),
    
    path('conversations/<int:conversation_id>/',
     views.delete_conversation_view, name='delete-conversation'),

     path('conversations/<int:conversation_id>/rename/', 
     views.rename_conversation_view, name='rename-conversation'),
]
