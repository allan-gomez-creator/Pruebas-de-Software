"""
cuentas/middleware.py — MIDDLEWARE ANTI-CACHÉ PARA PÁGINAS PRIVADAS (HU-04).

Evita que el navegador guarde en caché respuestas entregadas a usuarios con
sesión iniciada, impidiendo que al pulsar "Atrás" tras cerrar sesión se
muestre información privada almacenada localmente.
"""

from django.utils.cache import add_never_cache_headers


class SinCachePrivadasMiddleware:
    """Agrega 'Cache-Control: no-store' a toda respuesta dada a un usuario autenticado.

    Así, al cerrar sesión y pulsar Atrás, el navegador debe volver a pedir la página
    al servidor, y como ya no hay sesión, lo manda al inicio de sesión (CA-04.4).
    """

    def __init__(self, get_response):
        # Django inyecta el siguiente eslabón de la cadena (otro middleware o la vista).
        self.get_response = get_response

    def __call__(self, request):
        # Ejecuta la vista normalmente y obtiene la respuesta HTTP resultante.
        response = self.get_response(request)
        # Solo añade cabeceras anti-caché cuando la petición pertenece a un usuario autenticado.
        if request.user.is_authenticated:
            add_never_cache_headers(response)
        return response