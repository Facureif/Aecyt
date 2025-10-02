from django.urls import path
from . import views

app_name = 'informes'

urlpatterns = [
    path('informes/', views.informes_afiliados, name='informes_afiliados'),
]