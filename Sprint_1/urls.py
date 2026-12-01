"""
Sprint_1/urls.py — ENRUTADOR PRINCIPAL (URLs raíz) del proyecto Django.

Conecta las rutas base del sitio con el panel administrativo y con las
aplicaciones internas (`cuentas`, `tareas` y `despliegue`).
"""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from despliegue import views

urlpatterns = [
    # Panel de administración integrado de Django (gestión de Usuario, IntentoAcceso y Tarea).
    path('admin/', admin.site.urls),
    # Rutas del módulo de autenticación: registro, login, logout, panel y recuperación (HU-01 a HU-05).
    path('cuentas/', include('cuentas.urls')),
    # Rutas del organizador de tareas y calendario mensual (Sprint 3).
    path('tareas/', include('tareas.urls')),
    # Raíz del sitio ('/'): redirige temporalmente (302) a la pantalla de inicio de sesión.
    path('', RedirectView.as_view(pattern_name='cuentas:login', permanent=False)),
    # Vistas básicas de prueba/despliegue del módulo inicial.
    path('hola/', views.hello),
    path('about/', views.about),
]