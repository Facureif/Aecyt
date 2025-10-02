from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from core.models import *

class UsuarioAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name', 'rol', 'is_staff')
    list_filter = ('rol', 'is_staff', 'is_superuser', 'activo')
    search_fields = ('username', 'first_name', 'last_name', 'email')
    ordering = ('-date_joined',)
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Información Personal', {'fields': ('first_name', 'last_name', 'email', 'rol')}),
        ('Permisos', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Fechas importantes', {'fields': ('last_login', 'date_joined')}),
    )

admin.site.register(Usuario, UsuarioAdmin)
admin.site.register(Plan)
admin.site.register(Comercio)
admin.site.register(Afiliado)
admin.site.register(OrdenCompra)
admin.site.register(CuentaCorriente)
admin.site.register(Log)
admin.site.register(Backup)