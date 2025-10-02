from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db.models import Q
from core.models import Log

@login_required
@permission_required('logs.view_log', raise_exception=True)
def lista_logs(request):
    # Obtener parámetros de filtrado
    accion = request.GET.get('accion', '')
    usuario = request.GET.get('usuario', '')
    fecha_desde = request.GET.get('fecha_desde', '')
    fecha_hasta = request.GET.get('fecha_hasta', '')
    
    # Construir consulta
    logs = Log.objects.all().select_related('usuario').order_by('-fecha_hora')
    
    # Aplicar filtros
    if accion:
        logs = logs.filter(accion=accion)
    if usuario:
        logs = logs.filter(usuario__username__icontains=usuario)
    if fecha_desde:
        logs = logs.filter(fecha_hora__gte=fecha_desde)
    if fecha_hasta:
        logs = logs.filter(fecha_hora__lte=fecha_hasta)
    
    # Paginación
    paginator = Paginator(logs, 25)  # 25 logs por página
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'acciones': Log.ACCION_CHOICES,
        'filtros': {
            'accion': accion,
            'usuario': usuario,
            'fecha_desde': fecha_desde,
            'fecha_hasta': fecha_hasta,
        }
    }
    
    return render(request, 'logs/lista_logs.html', context)

@login_required
@permission_required('logs.view_log', raise_exception=True)
def detalle_log(request, log_id):
    log = get_object_or_404(Log.objects.select_related('usuario'), id=log_id)
    
    context = {
        'log': log
    }
    
    return render(request, 'logs/detalle_log.html', context)