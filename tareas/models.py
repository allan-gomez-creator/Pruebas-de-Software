"""
tareas/models.py — MODELOS DE DATOS del módulo de tareas y calendario (Sprint 3).

Define la enumeración de estados permitidos (`EstadoTarea`) y la estructura de
la tabla `tareas_tarea` en la base de datos, incluyendo las restricciones de
integridad (rango de fechas válido y estados permitidos).
"""

from django.conf import settings
from django.db import models


class EstadoTarea(models.TextChoices):
    """Estados permitidos para una tarea (CA-10).

    Cada constante define (valor_en_base_de_datos, etiqueta_legible).
    """

    PENDIENTE = 'Pendiente', 'Pendiente'
    EN_PROGRESO = 'En progreso', 'En progreso'
    COMPLETADA = 'Completada', 'Completada'


class Tarea(models.Model):
    """Tabla `tareas_tarea` para el organizador de tareas y calendario (Sprint 3)."""

    # Propietario de la tarea: si se elimina el usuario, sus tareas se borran en cascada.
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tareas',
        verbose_name='usuario',
    )
    # Título corto y obligatorio de la tarea (máximo 150 caracteres).
    nombre = models.CharField('nombre', max_length=150)
    # Detalle extendido opcional; por defecto se guarda cadena vacía.
    descripcion = models.TextField('descripción', blank=True, default='')
    # Rango de fechas en el que la tarea aparecerá dentro del calendario mensual.
    fecha_inicio = models.DateField('fecha de inicio')
    fecha_fin = models.DateField('fecha de fin')
    # Estado actual limitado a los tres valores definidos en EstadoTarea.
    estado = models.CharField(
        'estado',
        max_length=20,
        choices=EstadoTarea.choices,
        default=EstadoTarea.PENDIENTE,
    )
    # Marcas de auditoría gestionadas automáticamente por Django.
    creado_en = models.DateTimeField('fecha de creación', auto_now_add=True)
    actualizado_en = models.DateTimeField('última actualización', auto_now=True)

    class Meta:
        # Nombre explícito de la tabla en PostgreSQL/SQLite.
        db_table = 'tareas_tarea'
        verbose_name = 'tarea'
        verbose_name_plural = 'tareas'
        # Orden natural: cronológico por fecha de inicio, fecha de fin y nombre.
        ordering = ['fecha_inicio', 'fecha_fin', 'nombre']
        constraints = [
            # Regla de integridad en BD (CA-11): la fecha de fin nunca puede ser menor a la de inicio.
            models.CheckConstraint(
                condition=models.Q(fecha_fin__gte=models.F('fecha_inicio')),
                name='tarea_fecha_fin_mayor_igual_inicio',
            ),
            # Regla de integridad en BD (CA-10): impide guardar estados fuera del catálogo permitido.
            models.CheckConstraint(
                condition=models.Q(
                    estado__in=[
                        EstadoTarea.PENDIENTE,
                        EstadoTarea.EN_PROGRESO,
                        EstadoTarea.COMPLETADA,
                    ]
                ),
                name='tarea_estado_valido',
            ),
        ]
