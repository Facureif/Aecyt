# dashboard/views.py
from django.shortcuts import render
from django.db.models import Sum, Q
from django.utils import timezone
from datetime import datetime, timedelta
from core.models import OrdenCompra, CuentaCorriente, Afiliado
from django.contrib.auth.decorators import login_required

@login_required
def dashboard_view(request):
    # Obtener el mes y año actual para el balance mensual
    ahora = timezone.now()
    primer_dia_mes = ahora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    # Calcular balance mensual
    balance_mensual = CuentaCorriente.objects.filter(
        fecha__gte=primer_dia_mes
    ).aggregate(total=Sum('importe'))['total'] or 0
    
    # Obtener las últimas 10 órdenes de compra
    ultimas_ordenes = OrdenCompra.objects.select_related('afiliado', 'comercio').order_by('-fecha_creacion')[:5]
    
    # Obtener las últimas 10 transacciones
    ultimos_pagos = CuentaCorriente.objects.select_related('afiliado', 'orden').order_by('-fecha')[:5]
    
    # Calcular información de cuotas
    for pago in ultimos_pagos:
        if pago.orden:
            transacciones_orden = CuentaCorriente.objects.filter(orden=pago.orden).order_by('fecha')
            cuotas_pagadas_hasta_ahora = 0
            for transaccion in transacciones_orden:
                cuotas_pagadas_hasta_ahora += transaccion.cantidad_cuotas
                if transaccion.id == pago.id:
                    break
            pago.numero_cuota_formateado = f"{cuotas_pagadas_hasta_ahora}/{pago.orden.cuotas}"
            pago.numero_orden_relacionado = pago.orden.numero_orden
        else:
            pago.numero_cuota_formateado = f"{pago.numero_cuota}"
            pago.numero_orden_relacionado = "N/A"
    
    # Estadísticas rápidas
    total_afiliados = Afiliado.objects.filter(activo=True).count()
    ordenes_pendientes = OrdenCompra.objects.filter(estado='pendiente').count()
    ordenes_morosas = OrdenCompra.objects.filter(estado='moroso').count()
    
    context = {
        'balance_mensual': balance_mensual,
        'ultimas_ordenes': ultimas_ordenes,
        'ultimos_pagos': ultimos_pagos,
        'total_afiliados': total_afiliados,
        'ordenes_pendientes': ordenes_pendientes,
        'ordenes_morosas': ordenes_morosas,
        'mes_actual': ahora.strftime("%B %Y"),
        'ahora': ahora
    }
    
    return render(request, 'dashboard/dashboard.html', context)