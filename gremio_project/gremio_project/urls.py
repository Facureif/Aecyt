from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from usuarios.views import CustomLoginView  

urlpatterns = [
    path('', RedirectView.as_view(url='/login/')),
    path('admin/', admin.site.urls),
    path('login/', CustomLoginView.as_view(), name='login'), 
    path('registro/', include('usuarios.urls')),  
    path('afiliados/', include('afiliados.urls')),
    path('comercios/', include('comercios.urls')),
    path('ordenes/', include('ordenes.urls')),
    path('cuentas/', include('cuentas.urls')),
    path('dashboard/', include('dashboard.urls')),
    path('logs/', include('logs.urls')),
    path('informes/', include('informes.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)