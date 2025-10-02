from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager

class Rol(models.TextChoices):
    ADMIN = 'admin', 'Administrador'
    OPERADOR = 'operador', 'Operador'
    AFILIADO = 'afiliado', 'Afiliado'

class UsuarioManager(BaseUserManager):
    def create_user(self, username, password=None, **extra_fields):
        if not username:
            raise ValueError('El documento es obligatorio')
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('rol', Rol.ADMIN)
        return self.create_user(username, password, **extra_fields)

class Usuario(AbstractUser):
    rol = models.CharField(max_length=10, choices=Rol.choices, default=Rol.AFILIADO)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    ultimo_acceso = models.DateTimeField(null=True, blank=True)
    activo = models.BooleanField(default=True)
    
    objects = UsuarioManager()
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.rol})"

class Plan(models.Model):
    codigo = models.CharField(max_length=50, unique=True)
    descripcion = models.CharField(max_length=100, blank=True)
    beneficios = models.TextField(blank=True)
    activo = models.BooleanField(default=True)  # Añade este campo
    
    def __str__(self):
        return f"{self.codigo} - {self.descripcion}"

class Comercio(models.Model):
    nombre = models.CharField(max_length=100)
    codigo = models.CharField(max_length=50)
    fecha_inicio = models.DateField()
    fecha_final = models.DateField(null=True, blank=True)
    TIPO_CHOICES = [
        ('alimentos', 'Alimentos'),
        ('servicios', 'Servicios'),
        ('comercio', 'Comercio General'),
    ]
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    activo = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.nombre} ({self.codigo})"

class Afiliado(models.Model):
    numero_afiliado = models.CharField(max_length=100, unique=True)
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    dni = models.CharField(max_length=10, unique=True)
    fecha_nacimiento = models.DateField()
    telefono = models.CharField(max_length=20)
    domicilio = models.CharField(max_length=100)
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT)
    fecha_alta = models.DateField(auto_now_add=True)
    domicilio_trabajo = models.CharField(max_length=100, blank=True)
    telefono_trabajo = models.CharField(max_length=20, blank=True)
    observaciones = models.TextField(blank=True)
    activo = models.BooleanField(default=True)
    email = models.EmailField()
    
    def __str__(self):
        return f"{self.nombre} {self.apellido} ({self.numero_afiliado})"
    
    def save(self, *args, **kwargs):
        if not self.numero_afiliado:
            self.numero_afiliado = f"AF-{self.dni}"
        super().save(*args, **kwargs)

class OrdenCompra(models.Model):
    numero_orden = models.CharField(max_length=10, unique=True)
    afiliado = models.ForeignKey(Afiliado, on_delete=models.CASCADE)
    comercio = models.ForeignKey(Comercio, on_delete=models.PROTECT)
    descripcion = models.TextField(blank=True)
    cuotas = models.PositiveIntegerField(default=1)
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('pagado', 'Pagado'),
        ('cancelado', 'Cancelado'),
        ('moroso', 'Moroso'),
    ]
    estado = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='pendiente')
    fecha_creacion = models.DateField(auto_now_add=True)
    fecha_vencimiento = models.DateField()
    monto_total = models.DecimalField(max_digits=10, decimal_places=2)
    
    def __str__(self):
        return f"Orden {self.numero_orden} - {self.afiliado}"

class CuentaCorriente(models.Model):
    numero_cuenta = models.CharField(max_length=20, unique=True, blank=True)
    afiliado = models.ForeignKey(Afiliado, on_delete=models.CASCADE)
    orden = models.ForeignKey(OrdenCompra, on_delete=models.CASCADE, null=True, blank=True)
    numero_cuota = models.PositiveIntegerField(default=1)  # Cuota específica que se está pagando
    cantidad_cuotas = models.PositiveIntegerField(default=1)  # Cuántas cuotas paga en este movimiento
    importe = models.DecimalField(max_digits=10, decimal_places=2)
    saldo_afiliado = models.DecimalField(max_digits=10, decimal_places=2)  # Saldo total del afiliado
    fecha = models.DateField()
    saldo_orden = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    FORMA_PAGO_CHOICES = [
        ('efectivo', 'Efectivo'),
        ('transferencia', 'Transferencia'),
        ('debito', 'Débito Automático'),
    ]
    forma_pago = models.CharField(max_length=20, choices=FORMA_PAGO_CHOICES)
    movimiento = models.CharField(max_length=100)
    numero_recibo = models.CharField(max_length=20, unique=True)
    mora = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    def save(self, *args, **kwargs):
        if not self.numero_cuenta:
            ultimo = CuentaCorriente.objects.order_by('-id').first()
            ultimo_numero = int(ultimo.numero_cuenta.split('-')[1]) + 1 if ultimo else 1
            self.numero_cuenta = f"CC-{ultimo_numero:06d}"
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"Cuenta {self.numero_cuenta} - {self.afiliado}"

class Log(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True)
    afiliado_afectado = models.CharField(max_length=100, blank=True)
    orden_afectada = models.CharField(max_length=100, blank=True)
    ACCION_CHOICES = [
        ('creacion', 'Creación'),
        ('edicion', 'Edición'),
        ('eliminacion', 'Eliminación'),
        ('login', 'Inicio de sesión'),
        ('logout', 'Cierre de sesión'),
        ('pago', 'Registro de pago'),
    ]
    accion = models.CharField(max_length=20, choices=ACCION_CHOICES)
    fecha_hora = models.DateTimeField(auto_now_add=True)
    descripcion = models.TextField()
    
    def __str__(self):
        return f"{self.accion} - {self.fecha_hora}"

class Backup(models.Model):
    fecha = models.DateTimeField(auto_now_add=True)
    tamaño = models.CharField(max_length=10)
    TIPO_CHOICES = [
        ('manual', 'Manual'),
        ('automatico', 'Automático'),
    ]
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    ubicacion = models.CharField(max_length=100)
    
    def __str__(self):
        return f"Backup {self.fecha} ({self.tipo})"