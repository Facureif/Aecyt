from decimal import Decimal
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from core.models import Afiliado, Plan, CuentaCorriente
from django.db.models import Subquery, OuterRef
from django.db.models.functions import Coalesce
from .forms import AfiliadoForm
import logging

logger = logging.getLogger(__name__)

def listar_afiliados(request):
    query = request.GET.get('q', '')
    estado = request.GET.get('estado', '')

    # Subconsulta para obtener el último saldo de cada afiliado
    ultimo_saldo = CuentaCorriente.objects.filter(
        afiliado=OuterRef('pk')
    ).order_by('-fecha', '-id').values('saldo_afiliado')[:1]

    # Ordenar primero por estado (activos primero) y luego por fecha de alta
    afiliados = Afiliado.objects.all().annotate(
        ultimo_saldo=Coalesce(Subquery(ultimo_saldo), Decimal('0.00'))
    ).order_by('-activo', '-fecha_alta')
    
    if query:
        afiliados = afiliados.filter(
            Q(nombre__icontains=query) | 
            Q(apellido__icontains=query) |
            Q(dni__icontains=query) |
            Q(numero_afiliado__icontains=query)
        )
    
    if estado:
        afiliados = afiliados.filter(activo=(estado == 'activo'))

    paginator = Paginator(afiliados, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'afiliados': page_obj,
        'planes': Plan.objects.filter(activo=True),
    }
    return render(request, 'afiliados/listado.html', context)

@csrf_exempt
def cambiar_estado_afiliado(request, id):
    if request.method == 'POST':
        afiliado = get_object_or_404(Afiliado, id=id)
        nuevo_estado = not afiliado.activo
        afiliado.activo = nuevo_estado
        afiliado.save()
        
        return JsonResponse({
            'success': True,
            'nuevo_estado': 'Activo' if nuevo_estado else 'Inactivo',
            'es_activo': nuevo_estado
        })
    return JsonResponse({'success': False, 'error': 'Método no permitido'})

@csrf_exempt
def crear_afiliado(request):
    if request.method == 'POST':
        # Copiar datos POST para modificar
        post_data = request.POST.copy()
        
        # Generar número de afiliado si no se proporcionó
        if not post_data.get('numero_afiliado') and post_data.get('dni'):
            post_data['numero_afiliado'] = f"AF-{post_data['dni']}"
        
        form = AfiliadoForm(post_data)
        
        if form.is_valid():
            try:
                afiliado = form.save()
                return JsonResponse({
                    'success': True,
                    'message': f'Afiliado {afiliado.dni} creado correctamente'
                })
            except Exception as e:
                return JsonResponse({
                    'success': False,
                    'error': str(e)
                }, status=400)
        else:
            # Formatear errores para respuesta JSON
            errors = {}
            for field, error_list in form.errors.items():
                errors[field] = [{'message': error, 'code': ''} for error in error_list]
            
            return JsonResponse({
                'success': False,
                'error': 'Errores de validación',
                'errors': errors
            }, status=400)
    
    return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)

@csrf_exempt
def editar_afiliado(request, id):
    afiliado = get_object_or_404(Afiliado, id=id)
    planes = Plan.objects.all()
    
    if request.method == 'POST':
        form = AfiliadoForm(request.POST, instance=afiliado)
        if form.is_valid():
            try:
                # Guardamos el formulario
                afiliado = form.save(commit=False)
                # Si el campo activo no viene en el POST (checkbox no marcado)
                if 'activo' not in request.POST:
                    afiliado.activo = False
                afiliado.save()
                
                messages.success(request, '¡Cambios guardados correctamente!')
                return redirect('afiliados:listado')
            except Exception as e:
                logger.error(f"Error al guardar: {str(e)}")
                messages.error(request, f'Error al guardar los cambios: {str(e)}')
        else:
            logger.error(f"Errores de validación: {form.errors.as_json()}")
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
    else:
        form = AfiliadoForm(instance=afiliado)
    
    return render(request, 'afiliados/editar.html', {
        'form': form,
        'planes': planes,
        'afiliado': afiliado
    })

def eliminar_afiliado(request, id):
    afiliado = get_object_or_404(Afiliado, id=id)
    
    if request.method == 'POST':
        try:
            afiliado.delete()
            messages.success(request, 'Afiliado eliminado correctamente')
            return JsonResponse({'success': True, 'redirect': reverse('afiliados:listado')})
        except Exception as e:
            messages.error(request, f'Error al eliminar afiliado: {str(e)}')
            return JsonResponse({'success': False, 'error': str(e)}, status=400)
    
    # Si no es POST, devolvemos error
    return JsonResponse({'success': False, 'error': 'Método no permitido'}, status=405)