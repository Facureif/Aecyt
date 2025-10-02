from django.db.models import Count, Sum, Max, Q
from django.shortcuts import render
from django.utils import timezone
from datetime import timedelta, datetime
from core.models import Afiliado, OrdenCompra

def informes_afiliados(request):
    # Obtener parámetros de filtro si existen
    fecha_inicio = request.GET.get('fecha_inicio')
    fecha_fin = request.GET.get('fecha_fin')
    
    # Construir filtros base para órdenes activas
    filtros_ordenes = Q(estado='pendiente')
    
    # Aplicar filtros de fecha si se proporcionaron
    if fecha_inicio:
        try:
            fecha_inicio_obj = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            filtros_ordenes &= Q(fecha_creacion__gte=fecha_inicio_obj)
        except ValueError:
            pass
    
    if fecha_fin:
        try:
            fecha_fin_obj = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            filtros_ordenes &= Q(fecha_creacion__lte=fecha_fin_obj)
        except ValueError:
            pass
    
    # Informe: Afiliados con más órdenes de compra activas
    afiliados_mas_ordenes = Afiliado.objects.filter(
        ordencompra__in=OrdenCompra.objects.filter(filtros_ordenes)
    ).annotate(
        num_ordenes=Count('ordencompra')
    ).order_by('-num_ordenes')[:5]

    # Informe: Órdenes de compra más grandes (mayor monto)
    ordenes_mas_grandes = OrdenCompra.objects.filter(
        filtros_ordenes
    ).order_by('-monto_total')[:5]

    # Informe: Órdenes de compra con más cuotas
    ordenes_mas_cuotas = OrdenCompra.objects.filter(
        filtros_ordenes
    ).order_by('-cuotas')[:5]

    # Informe: Próximos vencimientos (próximos 7 días)
    fecha_limite = timezone.now().date() + timedelta(days=7)
    proximos_vencimientos = OrdenCompra.objects.filter(
        filtros_ordenes,
        fecha_vencimiento__gte=timezone.now().date(),
        fecha_vencimiento__lte=fecha_limite
    ).order_by('fecha_vencimiento')

    context = {
        'afiliados_mas_ordenes': afiliados_mas_ordenes,
        'ordenes_mas_grandes': ordenes_mas_grandes,
        'ordenes_mas_cuotas': ordenes_mas_cuotas,
        'proximos_vencimientos': proximos_vencimientos,
        'fecha_inicio': fecha_inicio,
        'fecha_fin': fecha_fin,
    }
    
    return render(request, 'informes/informes.html', context)