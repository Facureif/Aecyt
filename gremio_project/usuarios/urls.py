from django.urls import path
from .views import RegistroView, custom_logout, perfil_view

app_name = 'usuarios'

urlpatterns = [
    path('registro/', RegistroView.as_view(), name='registro'),
    path('logout/', custom_logout, name='logout'),
    path('perfil/', perfil_view, name='perfil'),
]