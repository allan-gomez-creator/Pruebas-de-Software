"""
Pruebas de servicios y utilidades auxiliares.

Estas pruebas cubren la lógica de IP, las ventanas de intentos, la forma legible
de los registros y el envío de correo por consola. También realizan pequeñas
pruebas de las vistas de despliegue.

Patrón de cada prueba: Arrange (preparar) – Act (ejecutar) – Assert (verificar).
"""

import io
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.mail import EmailMessage
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from cuentas.correo_consola import EmailBackend
from cuentas.models import IntentoAcceso
from cuentas.services import LimitadorIntentosService as Servicio
from despliegue import views as vistas_despliegue

Usuario = get_user_model()
CLAVE = "Prueba2026Ok"


class ObtenerIpTests(TestCase):
    """Prueba cómo el sistema identifica la computadora que hace la petición."""

    def test_sin_request_devuelve_localhost(self):
        # Arrange: petición ausente (None).
        request = None
        # Act: consulta la IP del cliente.
        ip = Servicio.obtener_ip_cliente(request)
        # Assert: devuelve 127.0.0.1 como valor seguro por defecto.
        self.assertEqual(ip, "127.0.0.1")

    def test_x_forwarded_for_toma_la_primera_ip(self):
        # Arrange: petición detrás de un proxy con múltiples IPs en X-Forwarded-For.
        request = RequestFactory().get("/", HTTP_X_FORWARDED_FOR="10.0.0.1, 10.0.0.2")
        # Act: extrae la IP del cliente.
        ip = Servicio.obtener_ip_cliente(request)
        # Assert: toma la primera IP de la lista (cliente original).
        self.assertEqual(ip, "10.0.0.1")

    def test_remote_addr(self):
        # Arrange: petición directa sin proxy usando REMOTE_ADDR.
        request = RequestFactory().get("/", REMOTE_ADDR="192.168.1.5")
        # Act: extrae la IP del cliente.
        ip = Servicio.obtener_ip_cliente(request)
        # Assert: conserva exactamente la IP de REMOTE_ADDR.
        self.assertEqual(ip, "192.168.1.5")


class VentanaExpiradaTests(TestCase):
    """Comprueba el reinicio automático después de que vence una ventana."""

    def test_ventana_vencida_sin_bloqueo_reinicia_contador(self):
        # Arrange: registra 1 fallo en t0 y prepara un instante 16 minutos después.
        t0 = timezone.now()
        Servicio.registrar_intento_fallido("ana@test.local", "1.1.1.1", ahora=t0)
        despues = t0 + timedelta(minutes=16)
        # Act: evalúa el estado de bloqueo tras vencer la ventana de 15 minutos.
        bloqueado = Servicio.esta_bloqueado("ana@test.local", "1.1.1.1", ahora=despues)
        # Assert: no está bloqueado y el contador persistido se reinició a 0.
        self.assertFalse(bloqueado)
        registro = Servicio.obtener_registro("ana@test.local", "1.1.1.1")
        self.assertEqual(registro.intentos_fallidos, 0)


class IntentoAccesoStrTests(TestCase):
    """Comprueba que los registros puedan describirse claramente en un panel."""

    def test_str_con_fallos(self):
        # Arrange: crea un registro con 1 intento fallido.
        registro = Servicio.registrar_intento_fallido("ana@test.local", "1.1.1.1")
        # Act: convierte el registro a su representación legible.
        texto = str(registro)
        # Assert: comunica la cantidad de fallos acumulados.
        self.assertIn("1 fallos", texto)

    def test_str_bloqueado(self):
        # Arrange: alcanza el máximo de intentos fallidos para activar el bloqueo.
        for _ in range(Servicio.max_intentos()):
            registro = Servicio.registrar_intento_fallido("ana@test.local", "1.1.1.1")
        # Act: convierte el registro bloqueado a texto.
        texto = str(registro)
        # Assert: refleja explícitamente el estado BLOQUEADO.
        self.assertIn("BLOQUEADO", texto)


class LoginNextInternoTests(TestCase):
    """Prueba el parámetro next usado para regresar al lugar solicitado."""

    def test_next_interno_redirige_a_esa_pagina(self):
        # Arrange: registra el usuario y prepara la URL interna de destino `next`.
        Usuario.objects.create_user(email="ana@test.local", nombre="Ana", password=CLAVE)
        panel = reverse("cuentas:panel")
        # Act: envía el login incluyendo el parámetro `next`.
        r = self.client.post(
            reverse("cuentas:login"),
            {"email": "ana@test.local", "password": CLAVE, "next": panel},
        )
        # Assert: redirige exactamente a la ruta interna solicitada.
        self.assertRedirects(r, panel)


class CorreoConsolaTests(TestCase):
    """Prueba el backend alternativo que muestra correos en vez de enviarlos."""

    def test_write_message_imprime_asunto_destinatario_y_cuerpo(self):
        # Arrange: buffer en memoria, backend de consola y mensaje de prueba.
        salida = io.StringIO()
        backend = EmailBackend(stream=salida)
        mensaje = EmailMessage("Hola", "Cuerpo del correo", "origen@test.local", ["dest@test.local"])
        # Act: escribe el correo en el flujo de salida simulado.
        backend.write_message(mensaje)
        texto = salida.getvalue()
        # Assert: incluye asunto, destinatario y cuerpo legibles en texto plano.
        self.assertIn("Asunto: Hola", texto)
        self.assertIn("Para: dest@test.local", texto)
        self.assertIn("Cuerpo del correo", texto)


class DespliegueViewsTests(TestCase):
    """Pruebas básicas de las vistas públicas del módulo despliegue."""

    def test_hello(self):
        # Arrange: petición GET simulada hacia la vista hello.
        request = RequestFactory().get("/")
        # Act: ejecuta la vista.
        r = vistas_despliegue.hello(request)
        # Assert: responde HTTP 200 con el saludo esperado.
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Hola Mundo", r.content)

    def test_about(self):
        # Arrange: petición GET simulada hacia la vista about.
        request = RequestFactory().get("/")
        # Act: ejecuta la vista.
        r = vistas_despliegue.about(request)
        # Assert: responde HTTP 200 con el texto informativo principal.
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Acerca de", r.content)