"""
despliegue/views.py — VISTAS BÁSICAS DE VERIFICACIÓN DEL DESPLIEGUE.

Contiene endpoints públicos muy simples (`/hola/` y `/about/`) útiles para
comprobar que el servidor Django responde correctamente.
"""

from django.http import HttpResponse
from django.shortcuts import render  # noqa: F401


def hello(request):
    """Devuelve un saludo HTML básico en la ruta `/hola/`."""
    return HttpResponse("<h1>Hola Mundo!</h1>")


def about(request):
    """Devuelve una página HTML mínima en la ruta `/about/`."""
    return HttpResponse("<h2>Acerca de</h2>")
