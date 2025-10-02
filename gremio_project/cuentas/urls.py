from django.urls import path
from . import views

app_name = 'cuentas'

urlpatterns = [
    path('', views.cuentas_corrientes_dashboard, name='cuentas_dashboard'),
    path('afiliado/<int:afiliado_id>/', views.cuentas_corrientes_afiliado, name='cuentas_afiliado'),
    path('registrar-pago/', views.registrar_pago, name='registrar_pago'),
    path('obtener-info-orden/<int:orden_id>/', views.obtener_info_orden, name='obtener_info_orden'),
    path('obtener-datos-afiliado/<int:afiliado_id>/', views.obtener_datos_afiliado, name='obtener_datos_afiliado'),
    path('obtener-ordenes-afiliado/<int:afiliado_id>/', views.obtener_ordenes_afiliado, name='obtener_ordenes_afiliado'),
]