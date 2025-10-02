# afiliados/urls.py
from django.urls import path
from . import views

app_name = 'afiliados'

urlpatterns = [
    path('', views.listar_afiliados, name='listado'),
    path('crear/', views.crear_afiliado, name='crear'),
    path('editar/<int:id>/', views.editar_afiliado, name='editar'),
    path('eliminar/<int:id>/', views.eliminar_afiliado, name='eliminar'),
    path('cambiar-estado/<int:id>/', views.cambiar_estado_afiliado, name='cambiar_estado'),
]