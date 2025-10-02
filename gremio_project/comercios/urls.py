from django.urls import path
from . import views

app_name = 'comercios'

urlpatterns = [
    path('', views.gestion_comercios, name='gestion_comercios'),
    path('ajax/crear-editar/', views.crear_editar_comercio, name='crear_editar_comercio'),
    path('ajax/eliminar/', views.eliminar_comercio, name='eliminar_comercio'),
    path('ajax/get-comercio/<int:comercio_id>/', views.get_comercio_data, name='get_comercio_data'),
]