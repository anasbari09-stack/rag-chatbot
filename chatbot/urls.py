from django.urls import path
from . import views, auth_views

urlpatterns = [
     # Auth endpoints
    path('auth/register/', auth_views.register_view, name='register'),
    path('auth/login/', auth_views.login_view, name='login'),
    path('auth/logout/', auth_views.logout_view, name='logout'),
    path('auth/profile/', auth_views.profile_view, name='profile'),
    
    path('chat/', views.chat_view, name='chat'),
]
