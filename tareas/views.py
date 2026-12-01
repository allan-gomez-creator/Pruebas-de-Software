"""
tareas/views.py — VISTAS CRUD Y LÓGICA DEL CALENDARIO MENSUAL (Sprint 3).

Todas las vistas de este módulo exigen sesión autenticada (`@login_required`)
y filtran estrictamente por `usuario=request.user` para garantizar que cada
persona únicamente vea, edite o elimine sus propias tareas (CA-09).
"""

import calendar
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import TareaForm
from .models import Tarea

# Nombres de meses indexados 1..12 (posición 0 vacía para coincidir con date.month).
MESES_ES = (
    '',
    'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
)
# Encabezados de la semana comenzando en lunes (firstweekday=0).
DIAS_SEMANA_ES = ('Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom')


def _mes_anterior_y_siguiente(anio: int, mes: int):
    """Calcula las tuplas (año, mes) del mes anterior y del mes siguiente."""
    # Si es enero, retrocede a diciembre del año anterior; en otro caso resta 1 al mes.
    ant = (anio - 1, 12) if mes == 1 else (anio, mes - 1)
    # Si es diciembre, avanza a enero del año siguiente; en otro caso suma 1 al mes.
    sig = (anio + 1, 1) if mes == 12 else (anio, mes + 1)
    return ant, sig


def _obtener_anio_mes(request, tareas_qs):
    """Determina el año y mes a mostrar en el calendario.

    Si vienen `?anio=YYYY&mes=MM` válidos en la URL, usa esos.
    Si no vienen y el usuario tiene tareas, posiciona el calendario en el mes
    de la primera tarea para que siempre sea visible de inmediato (CA-03 / CA-06);
    en caso contrario usa la fecha actual.
    """
    hoy = timezone.localdate()
    try:
        # Intenta leer los parámetros de navegación (?anio=...&mes=...) de la query string.
        anio = int(request.GET.get('anio', ''))
        mes = int(request.GET.get('mes', ''))
        # Valida rangos razonables para evitar errores de calendario con valores maliciosos.
        if 1 <= mes <= 12 and 1970 <= anio <= 2100:
            return anio, mes
    except (TypeError, ValueError):
        # Si faltan o no son enteros, continúa con el cálculo por defecto.
        pass

    # Si el usuario ya tiene tareas, abre directamente en el mes de su primera tarea.
    primera = tareas_qs.first()
    if primera is not None:
        return primera.fecha_inicio.year, primera.fecha_inicio.month
    # Sin tareas ni parámetros válidos, muestra el mes en curso.
    return hoy.year, hoy.month


def construir_calendario_mensual(tareas, anio: int, mes: int):
    """Construye la cuadrícula semanal del mes con las tareas dentro de su rango de fechas (CA-03 y CA-06)."""
    # Calendario con semanas de lunes (0) a domingo (6).
    cal = calendar.Calendar(firstweekday=0)
    hoy = timezone.localdate()
    # Materializa el queryset en memoria una sola vez para no repetir consultas por cada día.
    lista_tareas = list(tareas)
    semanas = []

    # monthdatescalendar() devuelve semanas completas (incluyendo días de relleno del mes anterior/siguiente).
    for semana in cal.monthdatescalendar(anio, mes):
        fila = []
        for fecha_dia in semana:
            # Una tarea se muestra en el día si dicha fecha cae dentro de [fecha_inicio, fecha_fin].
            tareas_dia = [
                t for t in lista_tareas
                if t.fecha_inicio <= fecha_dia <= t.fecha_fin
            ]
            fila.append({
                'fecha': fecha_dia,
                'dia': fecha_dia.day,
                'en_mes': fecha_dia.month == mes,  # Diferencia visualmente días fuera del mes activo
                'es_hoy': fecha_dia == hoy,        # Permite resaltar el día actual en CSS
                'tareas': tareas_dia,
            })
        semanas.append(fila)

    # Calcula enlaces de navegación para los botones "Anterior" y "Siguiente".
    (ant_anio, ant_mes), (sig_anio, sig_mes) = _mes_anterior_y_siguiente(anio, mes)
    return {
        'anio': anio,
        'mes': mes,
        'nombre_mes': MESES_ES[mes],
        'dias_semana': DIAS_SEMANA_ES,
        'semanas': semanas,
        'ant_anio': ant_anio,
        'ant_mes': ant_mes,
        'sig_anio': sig_anio,
        'sig_mes': sig_mes,
        'hoy': date(hoy.year, hoy.month, 1),
    }


@login_required
def listar_tareas(request):
    """Leer: lista solo las tareas del usuario con sesión iniciada y las muestra en el calendario (CA-03 y CA-06)."""
    # Filtra estrictamente por propietario para aislar datos entre usuarios.
    tareas = Tarea.objects.filter(usuario=request.user)
    anio, mes = _obtener_anio_mes(request, tareas)
    calendario = construir_calendario_mensual(tareas, anio, mes)
    return render(
        request,
        'tareas/lista.html',
        {
            'tareas': tareas,
            'calendario': calendario,
        },
    )


@login_required
def calendario_tareas(request):
    """Vista dedicada del calendario mensual con las tareas en su rango de fechas (CA-03 y CA-06)."""
    tareas = Tarea.objects.filter(usuario=request.user)
    anio, mes = _obtener_anio_mes(request, tareas)
    calendario = construir_calendario_mensual(tareas, anio, mes)
    return render(
        request,
        'tareas/calendario.html',
        {
            'tareas': tareas,
            'calendario': calendario,
        },
    )


@login_required
def detalle_tarea(request, pk):
    """Leer: detalle de una tarea propia (CA-04). Devuelve 404 si no existe o pertenece a otro usuario."""
    tarea = get_object_or_404(Tarea, pk=pk, usuario=request.user)
    return render(request, 'tareas/detalle.html', {'tarea': tarea})


@login_required
@require_http_methods(['GET', 'POST'])
def crear_tarea(request):
    """Crear: la tarea queda asociada al usuario autenticado (CA-01, CA-02, CA-03)."""
    # En GET el formulario se instancia vacío; en POST se carga con los datos enviados.
    form = TareaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        # commit=False crea la instancia en memoria para asignar el dueño antes de guardar en BD.
        tarea = form.save(commit=False)
        tarea.usuario = request.user
        tarea.save()
        messages.success(request, f'Tarea "{tarea.nombre}" creada con éxito.')
        # Patrón Post/Redirect/Get hacia el listado actualizado.
        return redirect('tareas:lista')
    return render(request, 'tareas/formulario.html', {'form': form, 'modo_edicion': False})


@login_required
@require_http_methods(['GET', 'POST'])
def editar_tarea(request, pk):
    """Actualizar: modifica nombre, descripción, fechas y estado de una tarea existente propia (CA-05 y CA-06)."""
    # Protege contra IDOR: si la tarea es de otro usuario o no existe, responde 404.
    tarea = get_object_or_404(Tarea, pk=pk, usuario=request.user)
    # instance=tarea precarga el formulario con los valores actuales en GET y actualiza el registro en POST.
    form = TareaForm(request.POST or None, instance=tarea)
    if request.method == 'POST' and form.is_valid():
        tarea_actualizada = form.save()
        messages.success(request, f'Tarea "{tarea_actualizada.nombre}" actualizada con éxito.')
        return redirect('tareas:lista')
    return render(
        request,
        'tareas/formulario.html',
        {
            'form': form,
            'tarea': tarea,
            'modo_edicion': True,
        },
    )


@login_required
@require_http_methods(['GET', 'POST'])
def eliminar_tarea(request, pk):
    """Eliminar: GET muestra la confirmación, POST borra definitivamente (CA-07 y CA-08)."""
    # Verifica existencia y propiedad antes de mostrar confirmación o borrar.
    tarea = get_object_or_404(Tarea, pk=pk, usuario=request.user)
    if request.method == 'POST':
        nombre = tarea.nombre
        tarea.delete()
        messages.success(request, f'Tarea "{nombre}" eliminada.')
        return redirect('tareas:lista')
    # En GET nunca se elimina: primero se solicita confirmación explícita al usuario.
    return render(request, 'tareas/confirmar_eliminar.html', {'tarea': tarea})
