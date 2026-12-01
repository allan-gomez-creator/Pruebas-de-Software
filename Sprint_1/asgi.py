"""
Sprint_1/asgi.py — CONFIGURACIÓN ASGI del proyecto.

Expone el objeto invocable `application` para servidores web asíncronos
compatibles con el estándar ASGI (por ejemplo, Uvicorn o Daphne).
Más información: https://docs.djangoproject.com/en/6.1/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

# Define el módulo de configuración principal si no existe en las variables de entorno.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Sprint_1.settings')

# Instancia la aplicación ASGI que atenderá las peticiones entrantes.
application = get_asgi_application()
