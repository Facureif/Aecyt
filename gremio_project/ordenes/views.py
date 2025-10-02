from django.utils import timezone 
import random
import json
from django.contrib import messages
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from core.models import Afiliado, OrdenCompra
from django.db.models import Q
from .forms import NuevaOrdenForm
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

# Pantalla principal con búsqueda (similar a cuentas corrientes)
@login_required
def ordenes_generica(request):
    query = request.GET.get('q', '')
    afiliados = Afiliado.objects.filter(activo=True)
    
    if query:
        afiliados = afiliados.filter(
            Q(nombre__icontains=query) | 
            Q(apellido__icontains=query) | 
            Q(dni__icontains=query) |
            Q(numero_afiliado__icontains=query)
        )
    
    paginator = Paginator(afiliados, 10)
    page_number = request.GET.get('page')
    try:
        afiliados_paginados = paginator.page(page_number)
    except PageNotAnInteger:
        afiliados_paginados = paginator.page(1)
    except EmptyPage:
        afiliados_paginados = paginator.page(paginator.num_pages)
    
    return render(request, 'ordenes/ordenes_generica.html', {
        'afiliados': afiliados_paginados,
        'query': query
    })

# Pantalla específica (afiliado precargado)
@login_required
def ordenes_afiliado(request, afiliado_id):
    afiliado = get_object_or_404(Afiliado, id=afiliado_id)
    ordenes = afiliado.ordencompra_set.all().order_by('-fecha_creacion')
    
    return render(request, 'ordenes/ordenes_afiliado.html', {
        'afiliado': afiliado,
        'ordenes': ordenes
    })

# Búsqueda AJAX
@login_required
def buscar_afiliado(request):
    query = request.GET.get('q', '')
    resultados = Afiliado.objects.filter(
        Q(nombre__icontains=query) | 
        Q(apellido__icontains=query) |
        Q(dni__icontains=query)
    )[:10]  # Limitar resultados
    
    return render(request, 'ordenes/modals/resultados_busqueda.html', {
        'resultados': resultados
    })

# Nueva orden individual
@login_required
def nueva_orden(request, afiliado_id):
    afiliado = get_object_or_404(Afiliado, id=afiliado_id)
    
    if request.method == 'POST':
        form = NuevaOrdenForm(request.POST)
        if form.is_valid():
            orden = form.save(commit=False)
            orden.afiliado = afiliado
            orden.numero_orden = f"OC-{random.randint(100000, 999999)}"
            orden.estado = 'pendiente'
            orden.save()
            return redirect('ordenes:ordenes_afiliado', afiliado_id=afiliado.id)
    else:
        form = NuevaOrdenForm(initial={
            'fecha_vencimiento': timezone.now().date()
        })
    
    return render(request, 'ordenes/nueva_orden.html', {
        'afiliado': afiliado,
        'form': form
    })

# Modal para seleccionar afiliados
@login_required
def seleccionar_afiliados_modal(request):
    """Modal para seleccionar afiliados para órdenes múltiples"""
    query = request.GET.get('q', '')
    afiliados = Afiliado.objects.filter(activo=True)
    
    if query:
        afiliados = afiliados.filter(
            Q(nombre__icontains=query) | 
            Q(apellido__icontains=query) | 
            Q(dni__icontains=query) |
            Q(numero_afiliado__icontains=query)
        )
    
    # Obtener afiliados ya seleccionados de la sesión
    afiliados_seleccionados = request.session.get('afiliados_seleccionados', [])
    afiliados_seleccionados_objs = Afiliado.objects.filter(id__in=afiliados_seleccionados, activo=True)
    
    paginator = Paginator(afiliados, 10)
    page_number = request.GET.get('page')
    try:
        afiliados_paginados = paginator.page(page_number)
    except PageNotAnInteger:
        afiliados_paginados = paginator.page(1)
    except EmptyPage:
        afiliados_paginados = paginator.page(paginator.num_pages)
    
    # Si es una solicitud AJAX para búsqueda, devolver solo el contenido del modal
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        template = 'ordenes/modals/seleccionar_afiliados_content.html'
    else:
        template = 'ordenes/modals/seleccionar_afiliados.html'
    
    return render(request, template, {
        'afiliados': afiliados_paginados,
        'query': query,
        'afiliados_seleccionados': afiliados_seleccionados,
        'afiliados_seleccionados_objs': afiliados_seleccionados_objs
    })

@login_required
def guardar_afiliados_seleccionados(request):
    """Guardar afiliados seleccionados en sesión"""
    if request.method == 'POST':
        try:
            afiliados_ids = request.POST.getlist('afiliados_seleccionados', [])
            
            # Convertir a enteros
            afiliados_ids = [int(id) for id in afiliados_ids if id and str(id).isdigit()]
            
            # Guardar en sesión
            request.session['afiliados_seleccionados'] = afiliados_ids
            request.session.modified = True
            
            return JsonResponse({'success': True, 'count': len(afiliados_ids)})
            
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Método no permitido'})

@login_required
def ordenes_multiple(request):
    """Pantalla principal para crear órdenes múltiples"""
    afiliados_seleccionados = request.session.get('afiliados_seleccionados', [])
    afiliados = Afiliado.objects.filter(id__in=afiliados_seleccionados, activo=True)
    
    form = NuevaOrdenForm(initial={
        'fecha_vencimiento': timezone.now().date()
    })
    
    return render(request, 'ordenes/ordenes_multiple.html', {
        'form': form,
        'afiliados': afiliados,
        'total_afiliados': afiliados.count()
    })

# Crear órdenes para múltiples afiliados
@login_required
def crear_ordenes_multiples(request):
    """Crear órdenes para múltiples afiliados"""
    if request.method == 'POST':
        afiliados_seleccionados = request.session.get('afiliados_seleccionados', [])
        afiliados = Afiliado.objects.filter(id__in=afiliados_seleccionados, activo=True)
        
        if not afiliados:
            messages.error(request, 'No hay afiliados seleccionados')
            return redirect('ordenes:ordenes_multiple')
        
        form = NuevaOrdenForm(request.POST)
        if form.is_valid():
            orden_data = form.cleaned_data
            ordenes_creadas = []
            
            # Crear orden para cada afiliado
            for afiliado in afiliados:
                orden = OrdenCompra(
                    afiliado=afiliado,
                    numero_orden=f"OC-{random.randint(100000, 999999)}",
                    estado='pendiente',
                    descripcion=orden_data['descripcion'],
                    monto_total=orden_data['monto_total'],
                    cuotas=orden_data['cuotas'],
                    comercio=orden_data['comercio'],
                    fecha_vencimiento=orden_data['fecha_vencimiento']
                )
                orden.save()
                ordenes_creadas.append(orden)
            
            # Limpiar sesión
            if 'afiliados_seleccionados' in request.session:
                del request.session['afiliados_seleccionados']
            
            messages.success(request, f'Se crearon {len(ordenes_creadas)} órdenes correctamente')
            return redirect('ordenes:ordenes_generica')
        else:
            # Si el formulario no es válido, regresar con errores
            messages.error(request, 'Por favor corrige los errores en el formulario')
            return render(request, 'ordenes/ordenes_multiple.html', {
                'form': form,
                'afiliados': afiliados,
                'total_afiliados': afiliados.count()
            })
    
    return redirect('ordenes:ordenes_multiple')

# Remover un afiliado de la selección
@login_required
def remover_afiliado(request):
    """Remover un afiliado de la selección"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            afiliado_id = data.get('afiliado_id')
            afiliados_seleccionados = request.session.get('afiliados_seleccionados', [])
            
            if afiliado_id and int(afiliado_id) in afiliados_seleccionados:
                afiliados_seleccionados.remove(int(afiliado_id))
                request.session['afiliados_seleccionados'] = afiliados_seleccionados
                request.session.modified = True
                
            return JsonResponse({'success': True})
        except (json.JSONDecodeError, ValueError):
            return JsonResponse({'success': False, 'error': 'ID inválido'})
    
    return JsonResponse({'success': False})

# Limpiar toda la selección
@login_required
def limpiar_seleccion(request):
    """Limpiar toda la selección"""
    if 'afiliados_seleccionados' in request.session:
        del request.session['afiliados_seleccionados']
    return JsonResponse({'success': True})


