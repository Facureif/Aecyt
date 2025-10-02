from django.urls import path
from . import views

app_name = 'ordenes'

urlpatterns = [
    path('', views.ordenes_generica, name='ordenes_generica'),
    path('multiple/', views.ordenes_multiple, name='ordenes_multiple'),
    path('afiliado/<int:afiliado_id>/', views.ordenes_afiliado, name='ordenes_afiliado'),
    path('buscar-afiliado/', views.buscar_afiliado, name='buscar_afiliado'),
    path('nueva/<int:afiliado_id>/', views.nueva_orden, name='nueva_orden'),
    
    # URLs para órdenes múltiples
    path('multiple/', views.ordenes_multiple, name='ordenes_multiple'),
    path('crear-multiples/', views.crear_ordenes_multiples, name='crear_ordenes_multiples'),
    path('seleccionar-afiliados-modal/', views.seleccionar_afiliados_modal, name='seleccionar_afiliados_modal'),
    path('guardar-afiliados-seleccionados/', views.guardar_afiliados_seleccionados, name='guardar_afiliados_seleccionados'),
    path('remover-afiliado/', views.remover_afiliado, name='remover_afiliado'),
    path('limpiar-seleccion/', views.limpiar_seleccion, name='limpiar_seleccion'),
]