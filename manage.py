#!/usr/bin/env python
"""
manage.py — UTILIDAD DE LÍNEA DE COMANDOS de Django.

Punto de entrada para ejecutar tareas administrativas del proyecto
(iniciar el servidor con `runserver`, aplicar migraciones con `migrate`,
crear superusuarios, correr pruebas con `test`, etc.).
"""
import os
import sys


def main():
    """Configura el módulo de settings y delega la ejecución a Django."""
    # Indica a Django qué archivo de configuración cargar si no fue definido en el entorno.
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Sprint_1.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        # Falla con un mensaje claro si Django no está instalado o el entorno virtual no está activo.
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    # Pasa los argumentos recibidos por consola (ej. ['manage.py', 'runserver']) a Django.
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
