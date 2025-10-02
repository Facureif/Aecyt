from django import forms
from django.core.validators import validate_email
from django.utils import timezone  
from core.models import Afiliado, Plan
import re

class AfiliadoForm(forms.ModelForm):
    class Meta:
        model = Afiliado
        exclude = ['numero_afiliado']  # Excluimos solo el número de afiliado
        widgets = {
            'fecha_nacimiento': forms.DateInput(attrs={'type': 'date'}),
            'observaciones': forms.Textarea(attrs={'rows': 3}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),  # Widget para campo booleano
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Hacer que algunos campos no sean obligatorios
        self.fields['domicilio_trabajo'].required = False
        self.fields['telefono_trabajo'].required = False
        self.fields['observaciones'].required = False
        # Configurar el campo activo
        self.fields['activo'].label = "Activo"
        self.fields['activo'].required = False
    
    def clean_dni(self):
        dni = self.cleaned_data.get('dni')
        if not re.match(r'^\d{7,8}$', dni):
            raise forms.ValidationError("El DNI debe tener 7 u 8 dígitos")
        return dni
    
    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data.get('fecha_nacimiento')
        if fecha and fecha > timezone.now().date():
            raise forms.ValidationError("La fecha de nacimiento no puede ser futura")
        return fecha
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        try:
            validate_email(email)
        except forms.ValidationError:
            raise forms.ValidationError("Ingrese un email válido")
        return email