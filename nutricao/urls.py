from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('cadastro/', views.cadastro_view, name='cadastro'),
    path('login/', auth_views.LoginView.as_view(template_name='nutricao/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('perfil/', views.perfil_view, name='perfil'),
    path('exames/', views.exames_view, name='exames'),
    path('chatbot/', views.chatbot_view, name='chatbot'),
    path('historico/', views.historico_view, name='historico'),
]