from django import forms
from django.forms import DateInput
from core.models import Comercio, OrdenCompra

class OrdenCompraSearchForm(forms.Form):
    search = forms.CharField(
        label='Buscar Afiliado... (por nombre o DNI)',
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'Buscar Afiliado... (por nombre o DNI)'})
    )
    
    estado = forms.ChoiceField(
        label='Estado',
        choices=[('', 'Todos')] + OrdenCompra.ESTADO_CHOICES,
        required=False
    )
    
    fecha_desde = forms.DateField(
        label='Desde',
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    
    fecha_hasta = forms.DateField(
        label='Hasta',
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )

class NuevaOrdenForm(forms.ModelForm):
    class Meta:
        model = OrdenCompra
        fields = ['comercio', 'descripcion', 'cuotas', 'monto_total', 'fecha_vencimiento']
        widgets = {
            'fecha_vencimiento': forms.DateInput(attrs={'type': 'date'}),
            'descripcion': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['comercio'].queryset = Comercio.objects.filter(activo=True)
        self.fields['comercio'].label_from_instance = lambda obj: f"{obj.codigo} - {obj.nombre}"
        
        for field in self.fields:
            self.fields[field].widget.attrs.update({'class': 'form-control'})