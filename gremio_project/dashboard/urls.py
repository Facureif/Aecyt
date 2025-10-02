# dashboard/urls.py
from django.urls import path
from . import views

app_name = 'dashboard'  # ← Asegúrate de que tenga app_name

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),  # ← Y este sea el nombre
]