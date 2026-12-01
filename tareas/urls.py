"""
tareas/urls.py — RUTAS DEL MÓDULO DE TAREAS Y CALENDARIO (Sprint 3).

Se incluye en `Sprint_1/urls.py` bajo el prefijo `/tareas/`.
Provee el CRUD completo de tareas (crear, listar, detallar, editar y eliminar)
junto con la vista dedicada del calendario mensual.
"""

from django.urls import path

from . import views

# Espacio de nombres para resolver rutas como 'tareas:lista', 'tareas:crear', etc.
app_name = 'tareas'

urlpatterns = [
    path('', views.listar_tareas, name='lista'),                  # /tareas/ -> listado + calendario
    path('calendario/', views.calendario_tareas, name='calendario'),  # /tareas/calendario/ -> vista de calendario
    path('nueva/', views.crear_tarea, name='crear'),              # /tareas/nueva/ -> crear tarea
    path('<int:pk>/', views.detalle_tarea, name='detalle'),       # /tareas/<id>/ -> detalle de tarea
    path('<int:pk>/editar/', views.editar_tarea, name='editar'),  # /tareas/<id>/editar/ -> editar tarea
    path('<int:pk>/eliminar/', views.eliminar_tarea, name='eliminar'),  # /tareas/<id>/eliminar/ -> confirmar y borrar
]
