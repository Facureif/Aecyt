import os
import django
import sys

# Configurar Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'gremio_project.settings')
django.setup()

from core.models import CuentaCorriente, OrdenCompra
from decimal import Decimal

def calcular_saldos_orden():
    print('🚀 Iniciando cálculo de saldos de orden...')
    print('=' * 50)
    
    # Para cada orden, procesar sus movimientos en orden cronológico
    ordenes_procesadas = 0
    movimientos_actualizados = 0
    
    for orden in OrdenCompra.objects.all():
        movimientos = CuentaCorriente.objects.filter(orden=orden).order_by('fecha', 'id')
        
        if movimientos.exists():
            saldo_orden = orden.monto_total
            print(f'\n📋 Orden: {orden.numero_orden} - Monto total: ${orden.monto_total}')
            print(f'   Movimientos encontrados: {movimientos.count()}')
            
            for movimiento in movimientos:
                saldo_anterior = saldo_orden
                saldo_orden -= movimiento.importe
                
                print(f'   • Movimiento {movimiento.id}: ${movimiento.importe} | '
                      f'Saldo anterior: ${saldo_anterior} → Nuevo saldo: ${saldo_orden}')
                
                movimiento.saldo_orden = saldo_orden
                movimiento.save()
                movimientos_actualizados += 1
            
            ordenes_procesadas += 1
            print(f'   ✅ Orden {orden.numero_orden} completada - Saldo final: ${saldo_orden}')
        else:
            print(f'   ⚠️ Orden {orden.numero_orden} - Sin movimientos')
    
    print('\n' + '=' * 50)
    print(f'🎉 Proceso completado!')
    print(f'   Órdenes procesadas: {ordenes_procesadas}')
    print(f'   Movimientos actualizados: {movimientos_actualizados}')

if __name__ == '__main__':
    calcular_saldos_orden()