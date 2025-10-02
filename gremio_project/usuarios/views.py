from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.views.generic import CreateView
from django.contrib.auth.views import LoginView
from django.urls import reverse_lazy
from django.contrib import messages
from core.models import Log
from .forms import LoginForm, RegistroForm

class CustomLoginView(LoginView):
    form_class = LoginForm
    template_name = 'usuarios/login.html'
    
    def form_valid(self, form):
        response = super().form_valid(form)
        Log.objects.create(
            usuario=self.request.user,
            accion='login',
            descripcion=f"Inicio de sesión exitoso"
        )
        messages.success(self.request, f"Bienvenido {form.get_user().get_full_name()}!")
        return response
    
    def get_success_url(self):
        return reverse_lazy('dashboard:dashboard')

        
class RegistroView(CreateView):
    form_class = RegistroForm
    template_name = 'usuarios/registro.html'
    success_url = reverse_lazy('login')
    
    def form_valid(self, form):
        response = super().form_valid(form)
        Log.objects.create(
            usuario=self.request.user if self.request.user.is_authenticated else None,
            accion='creacion',
            descripcion=f"Nuevo usuario registrado: {form.instance.username}"
        )
        messages.success(self.request, "¡Registro exitoso! Ahora puedes iniciar sesión.")
        return response

@login_required
def custom_logout(request):
    Log.objects.create(
        usuario=request.user,
        accion='logout',
        descripcion=f"Cierre de sesión"
    )
    logout(request)
    messages.info(request, "Has cerrado sesión correctamente.")
    return redirect('login')

@login_required
def perfil_view(request):
    return render(request, 'usuarios/perfil.html')