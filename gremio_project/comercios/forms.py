from django import forms
from core.models import Comercio

class ComercioForm(forms.ModelForm):
    class Meta:
        model = Comercio
        fields = ['codigo', 'nombre', 'fecha_inicio', 'fecha_final', 'tipo']
        widgets = {
            'fecha_inicio': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'fecha_final': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if field not in ['fecha_inicio', 'fecha_final']:
                self.fields[field].widget.attrs.update({'class': 'form-control'})