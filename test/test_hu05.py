"""
test/test_hu05.py — PRUEBA SENCILLA CON PYTEST PARA HU-05.

Esta es una versión breve y funcional: usa la base de datos real de pruebas de
Django y verifica el bloqueo, el reinicio del contador y el vencimiento del tiempo.
En otras palabras, no reemplaza el servicio por dobles; confirma el resultado final
de varias llamadas reales y guardadas.

Ejecutar en consola con:
    pytest
Patrón de cada prueba: Arrange (preparar) – Act (ejecutar) – Assert (verificar).
"""

from datetime import timedelta
import pytest
from django.utils import timezone

from cuentas.models import IntentoAcceso
from cuentas.services import LimitadorIntentosService


@pytest.mark.django_db
def test_bloqueo_al_quinto_intento_fallido():
    """CA-05.1 y CA-05.2: Al llegar a 5 intentos fallidos, la cuenta se bloquea."""
    # Arrange: define correo e IP y registra 4 intentos fallidos previos (aún sin bloqueo)
    correo = 'ana@test.local'
    ip = '127.0.0.1'
    for _ in range(4):
        LimitadorIntentosService.registrar_intento_fallido(correo, ip)
    assert LimitadorIntentosService.esta_bloqueado(correo, ip) is False

    # Act: ejecuta el 5.º intento fallido consecutivo
    LimitadorIntentosService.registrar_intento_fallido(correo, ip)

    # Assert: la combinación (correo, IP) debe quedar bloqueada
    assert LimitadorIntentosService.esta_bloqueado(correo, ip) is True


@pytest.mark.django_db
def test_login_exitoso_reinicia_contador():
    """CA-05.5: Un inicio de sesión exitoso reinicia los intentos fallidos a 0."""
    # Arrange: acumula 3 fallos seguidos para la misma cuenta e IP
    correo = 'ana@test.local'
    ip = '127.0.0.1'
    for _ in range(3):
        LimitadorIntentosService.registrar_intento_fallido(correo, ip)

    # Act: el usuario logra iniciar sesión y se reinicia su contador
    LimitadorIntentosService.reiniciar_intentos(correo, ip)

    # Assert: el contador persistido en base de datos vuelve a 0
    registro = IntentoAcceso.objects.get(email=correo, ip_address=ip)
    assert registro.intentos_fallidos == 0


@pytest.mark.django_db
def test_desbloqueo_despues_de_15_minutos():
    """CA-05.4: Después de 15 minutos el bloqueo termina automáticamente."""
    # Arrange: registra 5 intentos fallidos ocurridos hace 16 minutos (bloqueo ya vencido)
    correo = 'ana@test.local'
    ip = '127.0.0.1'
    hace_16_minutos = timezone.now() - timedelta(minutes=16)
    for _ in range(5):
        LimitadorIntentosService.registrar_intento_fallido(correo, ip, ahora=hace_16_minutos)

    # Act: consulta el estado actual de bloqueo una vez superados los 15 minutos
    bloqueado = LimitadorIntentosService.esta_bloqueado(correo, ip)

    # Assert: la cuenta ya NO debe estar bloqueada
    assert bloqueado is False
 