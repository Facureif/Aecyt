from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.utils import timezone
from datetime import datetime
from decimal import Decimal
from core.models import Afiliado, CuentaCorriente, OrdenCompra, Log, Usuario

@login_required
def cuentas_corrientes_dashboard(request):
    """Vista para buscar afiliados y ver sus cuentas corrientes desde el dashboard"""
    query = request.GET.get('q', '')
    afiliados = Afiliado.objects.filter(activo=True)
    
    if query:
        afiliados = afiliados.filter(
            Q(nombre__icontains=query) | 
            Q(apellido__icontains=query) | 
            Q(dni__icontains=query) |
            Q(numero_afiliado__icontains=query)
        )
    
    # Agregar información de saldo a cada afiliado
    afiliados_con_saldo = []
    for afiliado in afiliados:
        ultima_cuenta = CuentaCorriente.objects.filter(
            afiliado=afiliado
        ).order_by('-fecha', '-id').first()
        
        saldo = ultima_cuenta.saldo_afiliado if ultima_cuenta else Decimal('0.00')
        
        afiliados_con_saldo.append({
            'afiliado': afiliado,
            'saldo': saldo
        })
    
    paginator = Paginator(afiliados_con_saldo, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'afiliados_con_saldo': page_obj,
        'query': query,
        'desde_dashboard': True
    }
    return render(request, 'cuentas/cuentas_corrientes.html', context)

@login_required
def cuentas_corrientes_afiliado(request, afiliado_id):
    """Vista para ver las cuentas corrientes de un afiliado específico"""
    afiliado = get_object_or_404(Afiliado, id=afiliado_id, activo=True)
    
    # Obtener parámetros de filtro de fechas
    fecha_inicio = request.GET.get('fecha_inicio', '')
    fecha_fin = request.GET.get('fecha_fin', '')
    
    cuentas = CuentaCorriente.objects.filter(afiliado=afiliado)
    
    # Aplicar filtros de fecha si se proporcionan
    if fecha_inicio and fecha_fin:
        try:
            fecha_inicio_dt = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            fecha_fin_dt = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
            cuentas = cuentas.filter(fecha__range=[fecha_inicio_dt, fecha_fin_dt])
        except ValueError:
            # Si hay error en el formato de fecha, ignorar el filtro
            pass
    
    cuentas = cuentas.order_by('-fecha')
    
    # Calcular saldo total basado en el filtro aplicado
    if fecha_inicio and fecha_fin:
        try:
            # Obtener el saldo antes del rango de fechas
            saldo_anterior = CuentaCorriente.objects.filter(
                afiliado=afiliado,
                fecha__lt=fecha_inicio_dt
            ).order_by('-fecha', '-id').first()
            
            saldo_inicial = saldo_anterior.saldo_afiliado if saldo_anterior else Decimal('0.00')
            
            # Calcular la suma de importes en el rango de fechas
            suma_movimientos = cuentas.aggregate(total=Sum('importe'))['total'] or Decimal('0.00')
            
            # El saldo total en el rango sería el saldo inicial menos los movimientos del período
            saldo_total = saldo_inicial - suma_movimientos
        except:
            saldo_total = Decimal('0.00')
    else:
        # Obtener el último registro para el saldo actual
        ultima_cuenta = cuentas.first()
        saldo_total = ultima_cuenta.saldo_afiliado if ultima_cuenta else Decimal('0.00')
    
    # Calcular información de cuotas para cada movimiento
    cuentas_ordenadas = sorted(cuentas, key=lambda x: x.fecha)
    
    # Diccionario para llevar el acumulado de cuotas por orden
    acumulado_por_orden = {}
    
    for cuenta in cuentas_ordenadas:
        if cuenta.orden:
            orden_id = cuenta.orden.id
            
            # Inicializar acumulado si es la primera vez que vemos esta orden
            if orden_id not in acumulado_por_orden:
                acumulado_por_orden[orden_id] = 0
            
            # Sumar las cuotas pagadas en este movimiento al acumulado
            acumulado_por_orden[orden_id] += cuenta.cantidad_cuotas
            
            # Formatear N° Cuota como "acumulado/total"
            cuenta.numero_cuota_formateado = f"{acumulado_por_orden[orden_id]}/{cuenta.orden.cuotas}"
        else:
            cuenta.numero_cuota_formateado = f"{cuenta.numero_cuota}"
    
    # Volver a ordenar por fecha descendente para mostrar en la tabla
    cuentas = sorted(cuentas_ordenadas, key=lambda x: x.fecha, reverse=True)
    
    # Obtener órdenes con información de cuotas pendientes
    ordenes_pendientes = []
    for orden in OrdenCompra.objects.filter(afiliado=afiliado, estado='pendiente'):
        info_cuotas = obtener_info_cuotas_orden(orden)
        cuotas_pendientes = info_cuotas['cuotas_pendientes']
        
        if cuotas_pendientes > 0:
            ordenes_pendientes.append({
                'id': orden.id,
                'numero_orden': orden.numero_orden,
                'comercio': str(orden.comercio),
                'monto_total': float(orden.monto_total),
                'cuotas': orden.cuotas,
                'cuotas_pagadas': info_cuotas['cuotas_pagadas'],
                'cuotas_pendientes': cuotas_pendientes,
                'importe_cuota': float(orden.monto_total / orden.cuotas),
                'proxima_cuota': info_cuotas['proxima_cuota'],
                'fecha_vencimiento': orden.fecha_vencimiento.strftime('%d/%m/%Y')
            })
    
    context = {
        'afiliado': afiliado,
        'cuentas': cuentas,
        'saldo_total': saldo_total,
        'ordenes_pendientes': ordenes_pendientes,
        'ordenes_pendientes_count': len(ordenes_pendientes),
        'fecha_inicio': fecha_inicio,
        'fecha_fin': fecha_fin,
        'desde_dashboard': False
    }
    return render(request, 'cuentas/cuentas_corrientes.html', context)

@login_required
@user_passes_test(lambda u: u.rol in ['admin', 'operador'])
def registrar_pago(request):
    """Vista para registrar un pago en la cuenta corriente"""
    if request.method == 'POST':
        try:
            afiliado_id = request.POST.get('afiliado_id')
            orden_id = request.POST.get('orden_id')
            cuotas_a_pagar = int(request.POST.get('cuotas_a_pagar', 1))
            forma_pago = request.POST.get('forma_pago')
            movimiento = request.POST.get('movimiento')
            importe_total = Decimal(request.POST.get('importe', 0))
            
            print(f"Procesando pago: afiliado={afiliado_id}, orden={orden_id}, cuotas={cuotas_a_pagar}, importe={importe_total}")
            
            afiliado = get_object_or_404(Afiliado, id=afiliado_id)
            orden = get_object_or_404(OrdenCompra, id=orden_id) if orden_id and orden_id != '' else None
            
            # Calcular saldo actual del afiliado
            ultimo_movimiento = CuentaCorriente.objects.filter(
                afiliado=afiliado
            ).order_by('-fecha', '-id').first()
            
            saldo_actual = ultimo_movimiento.saldo_afiliado if ultimo_movimiento else Decimal('0.00')
            
            if orden:
                # Calcular cuotas ya pagadas de esta orden
                pagos_previos = CuentaCorriente.objects.filter(orden=orden)
                cuotas_pagadas = sum([pago.cantidad_cuotas for pago in pagos_previos])
                
                # Verificar que no se excedan las cuotas
                if cuotas_a_pagar > (orden.cuotas - cuotas_pagadas):
                    return JsonResponse({
                        'success': False, 
                        'error': f'No puedes pagar {cuotas_a_pagar} cuotas. Solo quedan {orden.cuotas - cuotas_pagadas} cuotas pendientes.'
                    })
                
                # Calcular importe por cuota y total
                importe_cuota = orden.monto_total / orden.cuotas
                importe_total = importe_cuota * Decimal(cuotas_a_pagar)
                proxima_cuota = cuotas_pagadas + 1

                # Calcular saldo pendiente de la orden
                monto_pagado_anterior = pagos_previos.aggregate(total=Sum('importe'))['total'] or Decimal('0.00')
                saldo_orden_anterior = orden.monto_total - monto_pagado_anterior
                nuevo_saldo_orden = saldo_orden_anterior - importe_total
                
                # Nuevo saldo del afiliado
                nuevo_saldo = saldo_actual - importe_total
                
                # Crear registro en cuenta corriente
                cuenta = CuentaCorriente(
                    afiliado=afiliado,
                    orden=orden,
                    numero_cuota=proxima_cuota,
                    cantidad_cuotas=cuotas_a_pagar,
                    importe=importe_total,
                    saldo_afiliado=nuevo_saldo,
                    saldo_orden=nuevo_saldo_orden,  
                    fecha=timezone.now().date(),
                    forma_pago=forma_pago,
                    movimiento=movimiento,
                    numero_recibo=generar_numero_recibo()
                )
                cuenta.save()
                
                # Verificar si la orden está completamente pagada
                total_cuotas_pagadas = cuotas_pagadas + cuotas_a_pagar
                if total_cuotas_pagadas >= orden.cuotas:
                    orden.estado = 'pagado'
                    orden.save()
                    
            else:
                # Pago general (sin orden específica)
                importe_total = Decimal(request.POST.get('importe', 0))
                nuevo_saldo = saldo_actual - importe_total
                
                cuenta = CuentaCorriente(
                    afiliado=afiliado,
                    importe=importe_total,
                    saldo_afiliado=nuevo_saldo,
                    saldo_orden=Decimal('0.00'),  
                    fecha=timezone.now().date(),
                    forma_pago=forma_pago,
                    movimiento=movimiento,
                    numero_recibo=generar_numero_recibo()
                )
                cuenta.save()
            
            # Registrar en logs
            Log.objects.create(
                usuario=request.user,
                afiliado_afectado=f"{afiliado.nombre} {afiliado.apellido}",
                orden_afectada=orden.numero_orden if orden else '',
                accion='pago',
                descripcion=f'Pago registrado: ${importe_total} - Recibo: {cuenta.numero_recibo} - Cuotas: {cuotas_a_pagar if orden else "N/A"}'
            )
            
            return JsonResponse({
                'success': True, 
                'numero_recibo': cuenta.numero_recibo,
                'importe': float(importe_total),
                'nuevo_saldo': float(nuevo_saldo)
            })
            
        except Exception as e:
            print(f"Error en registrar_pago: {str(e)}")
            return JsonResponse({'success': False, 'error': str(e)})
    
    return JsonResponse({'success': False, 'error': 'Método no permitido'})

def generar_numero_recibo():
    """Función auxiliar para generar número de recibo único"""
    ultimo_recibo = CuentaCorriente.objects.order_by('-id').first()
    if ultimo_recibo and ultimo_recibo.numero_recibo:
        try:
            ultimo_numero = int(ultimo_recibo.numero_recibo.split('-')[1])
        except (IndexError, ValueError):
            ultimo_numero = 0
    else:
        ultimo_numero = 0
    return f"R-{(ultimo_numero + 1):06d}"

def obtener_info_cuotas_orden(orden):
    """Obtener información detallada de cuotas de una orden"""
    pagos = CuentaCorriente.objects.filter(orden=orden)
    
    cuotas_pagadas = 0
    monto_pagado = Decimal('0.00')
    
    for pago in pagos:
        cuotas_pagadas += pago.cantidad_cuotas
        monto_pagado += pago.importe
    
    cuotas_pendientes = orden.cuotas - cuotas_pagadas
    importe_cuota = orden.monto_total / orden.cuotas
    monto_pendiente = orden.monto_total - monto_pagado
    
    return {
        'cuotas_pagadas': cuotas_pagadas,
        'cuotas_pendientes': cuotas_pendientes,
        'monto_pagado': float(monto_pagado),
        'monto_pendiente': float(monto_pendiente),
        'importe_cuota': float(importe_cuota),
        'proxima_cuota': cuotas_pagadas + 1
    }

@login_required
def obtener_info_orden(request, orden_id):
    """Obtener información detallada de una orden"""
    orden = get_object_or_404(OrdenCompra, id=orden_id)
    
    info_cuotas = obtener_info_cuotas_orden(orden)
    
    data = {
        'numero_orden': orden.numero_orden,
        'comercio': str(orden.comercio),
        'monto_total': float(orden.monto_total),
        'cuotas_totales': orden.cuotas,
        'cuotas_pagadas': info_cuotas['cuotas_pagadas'],
        'cuotas_pendientes': info_cuotas['cuotas_pendientes'],
        'monto_pagado': float(info_cuotas['monto_pagado']),
        'monto_pendiente': float(info_cuotas['monto_pendiente']),
        'importe_cuota': float(info_cuotas['importe_cuota']),
        'proxima_cuota': info_cuotas['proxima_cuota'],
        'max_cuotas_a_pagar': info_cuotas['cuotas_pendientes']
    }
    
    return JsonResponse(data)

@login_required
def obtener_datos_afiliado(request, afiliado_id):
    """Vista para obtener datos de un afiliado en formato JSON"""
    afiliado = get_object_or_404(Afiliado, id=afiliado_id)
    
    data = {
        'id': afiliado.id,
        'nombre': f"{afiliado.nombre} {afiliado.apellido}",
        'dni': afiliado.dni,
        'numero_afiliado': afiliado.numero_afiliado,
        'plan': str(afiliado.plan),
    }
    
    return JsonResponse(data)

@login_required
def obtener_ordenes_afiliado(request, afiliado_id):
    """Vista para obtener las órdenes de compra de un afiliado"""
    afiliado = get_object_or_404(Afiliado, id=afiliado_id)
    ordenes = OrdenCompra.objects.filter(afiliado=afiliado, estado='pendiente')
    
    data = [{
        'id': orden.id,
        'numero_orden': orden.numero_orden,
        'comercio': str(orden.comercio),
        'monto_total': float(orden.monto_total),
        'fecha_vencimiento': orden.fecha_vencimiento.strftime('%d/%m/%Y'),
        'saldo_pendiente': float(orden.monto_total) - float(CuentaCorriente.objects.filter(orden=orden).aggregate(total=Sum('importe'))['total'] or 0)
    } for orden in ordenes]
    
    return JsonResponse({'ordenes': data})