from django.urls import path
from . import views


app_name = 'logs' 

urlpatterns = [
    path('logs/', views.lista_logs, name='lista_logs'),
    path('logs/<int:log_id>/', views.detalle_log, name='detalle_log'),
]