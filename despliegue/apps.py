"""
despliegue/apps.py — CONFIGURACIÓN DE LA APLICACIÓN `despliegue`.

Registra el nombre y metadatos del módulo inicial usado para comprobar
el arranque del servidor Django.
"""

from django.apps import AppConfig


class DespliegueConfig(AppConfig):
    """Configuración estándar de la app `despliegue`."""

    # Nombre interno con el que Django identifica esta aplicación.
    name = 'despliegue'
