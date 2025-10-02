from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from core.models import Comercio
from .forms import ComercioForm
from django.db.models import Q

@login_required
def gestion_comercios(request):
    comercios = Comercio.objects.filter(activo=True).order_by('codigo')
    
    # Filtros
    tipo_filter = request.GET.get('tipo')
    if tipo_filter:
        comercios = comercios.filter(tipo=tipo_filter)
    
    search_query = request.GET.get('q')
    if search_query:
        comercios = comercios.filter(
            Q(codigo__icontains=search_query) |
            Q(nombre__icontains=search_query)
        )
    
    form = ComercioForm()
    
    context = {
        'comercios': comercios,
        'form': form,
        'tipos': Comercio.TIPO_CHOICES,
    }
    return render(request, 'comercios/gestion_comercios.html', context)

@login_required
def crear_editar_comercio(request):
    if request.method == 'POST':
        comercio_id = request.POST.get('comercio_id')
        
        if comercio_id:
            comercio = get_object_or_404(Comercio, id=comercio_id)
            form = ComercioForm(request.POST, instance=comercio)
        else:
            form = ComercioForm(request.POST)
        
        if form.is_valid():
            form.save()
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    
    return JsonResponse({'success': False, 'error': 'Método no permitido'})

@login_required
def eliminar_comercio(request):
    if request.method == 'POST':
        comercio_id = request.POST.get('comercio_id')
        comercio = get_object_or_404(Comercio, id=comercio_id)
        comercio.activo = False
        comercio.save()
        return JsonResponse({'success': True})
    
    return JsonResponse({'success': False, 'error': 'Método no permitido'})

@login_required
def get_comercio_data(request, comercio_id):
    comercio = get_object_or_404(Comercio, id=comercio_id)
    data = {
        'id': comercio.id,
        'codigo': comercio.codigo,
        'nombre': comercio.nombre,
        'fecha_inicio': comercio.fecha_inicio.strftime('%Y-%m-%d'),
        'fecha_final': comercio.fecha_final.strftime('%Y-%m-%d') if comercio.fecha_final else '',
        'tipo': comercio.tipo,
    }
    return JsonResponse(data)