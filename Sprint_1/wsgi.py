"""
Sprint_1/wsgi.py — CONFIGURACIÓN WSGI del proyecto.

Expone el objeto invocable `application` para servidores web síncronos
tradicionales en producción (por ejemplo, Gunicorn o mod_wsgi).
Más información: https://docs.djangoproject.com/en/6.1/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

# Define el módulo de configuración principal si no existe en las variables de entorno.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Sprint_1.settings')

# Instancia la aplicación WSGI utilizada por el servidor HTTP.
application = get_wsgi_application()
