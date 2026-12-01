"""
Pruebas adicionales de cuentas.

Este archivo amplía la cobertura de casos que no aparecen en la suite principal:
reglas del modelo de usuario, validaciones de contraseña, protección de vistas
y errores inesperados. Son pruebas funcionales con base de datos de Django, salvo
cuando se usa el parche (patch) para simular un error concreto.

Patrón de cada prueba: Arrange (preparar) – Act (ejecutar) – Assert (verificar).
"""

from unittest.mock import patch

from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

Usuario = get_user_model()
CLAVE = "Prueba2026Ok"


def crear(email="ana@test.local", nombre="Ana Prueba", **extra):
    """Ayuda a preparar un usuario de prueba sin repetir el password en cada caso."""
    return Usuario.objects.create_user(email=email, nombre=nombre, password=CLAVE, **extra)


class ModeloExtraTests(TestCase):
    """Comprueba las reglas propias del modelo Usuario."""

    def test_create_user_sin_email(self):
        # Arrange: datos sin correo electrónico.
        # Act & Assert: debe impedir crear cuentas sin identidad lanzando ValueError.
        with self.assertRaises(ValueError):
            Usuario.objects.create_user(email="", nombre="Ana", password=CLAVE)

    def test_create_user_sin_nombre(self):
        # Arrange: datos sin nombre.
        # Act & Assert: el nombre es obligatorio y debe lanzar ValueError.
        with self.assertRaises(ValueError):
            Usuario.objects.create_user(email="a@test.local", nombre="", password=CLAVE)

    def test_create_superuser(self):
        # Arrange: credenciales de administrador válidas.
        # Act: crea un superusuario usando el manager personalizado.
        u = Usuario.objects.create_superuser("admin@test.local", "Admin", CLAVE)
        # Assert: debe quedar marcado como staff y superusuario.
        self.assertTrue(u.is_staff)
        self.assertTrue(u.is_superuser)

    def test_create_superuser_con_flags_invalidos(self):
        # Arrange: banderas administrativas en False (inconsistentes para superusuario).
        # Act & Assert: Django debe rechazar ambas configuraciones con ValueError.
        with self.assertRaises(ValueError):
            Usuario.objects.create_superuser("a@test.local", "A", CLAVE, is_staff=False)
        with self.assertRaises(ValueError):
            Usuario.objects.create_superuser("b@test.local", "B", CLAVE, is_superuser=False)

    def test_str_y_nombres(self):
        # Arrange: crea un usuario con nombre completo "Ana Prueba".
        u = crear()
        # Act: obtiene la representación en texto, el nombre completo y el nombre corto.
        texto = str(u)
        nombre_completo = u.get_full_name()
        nombre_corto = u.get_short_name()
        # Assert: verifica cada formato de presentación.
        self.assertIn("ana@test.local", texto)
        self.assertEqual(nombre_completo, "Ana Prueba")
        self.assertEqual(nombre_corto, "Ana")

    def test_short_name_sin_nombre_usa_email(self):
        # Arrange: instancia en memoria sin nombre.
        usuario = Usuario(email="x@test.local", nombre="")
        # Act: consulta su nombre corto.
        corto = usuario.get_short_name()
        # Assert: el correo actúa como nombre corto de respaldo.
        self.assertEqual(corto, "x@test.local")

    def test_existe_email_ignora_mayusculas(self):
        # Arrange: registra el usuario con correo en minúsculas.
        crear()
        # Act: busca el mismo correo en mayúsculas y otro correo inexistente.
        existe_mayus = Usuario.objects.existe_email("ANA@test.local")
        existe_otro = Usuario.objects.existe_email("otro@test.local")
        # Assert: la búsqueda no distingue mayúsculas de minúsculas.
        self.assertTrue(existe_mayus)
        self.assertFalse(existe_otro)


class ValidadorExtraTests(TestCase):
    """Prueba por separado cada elemento de la política de contraseñas."""

    def test_sin_minuscula(self):
        # Arrange: contraseña sin letras minúsculas.
        clave = "PRUEBA2026OK"
        # Act & Assert: el validador debe rechazarla con ValidationError.
        with self.assertRaises(ValidationError):
            password_validation.validate_password(clave)

    def test_sin_numero(self):
        # Arrange: contraseña sin dígitos numéricos.
        clave = "PruebaSinNumero"
        # Act & Assert: debe lanzar ValidationError.
        with self.assertRaises(ValidationError):
            password_validation.validate_password(clave)

    def test_sin_mayuscula(self):
        # Arrange: contraseña únicamente en minúsculas y números.
        clave = "prueba2026ok"
        # Act & Assert: debe lanzar ValidationError.
        with self.assertRaises(ValidationError):
            password_validation.validate_password(clave)

    def test_textos_de_ayuda(self):
        # Arrange: validadores configurados en settings.AUTH_PASSWORD_VALIDATORS.
        # Act: solicita la lista de textos de ayuda generados por Django.
        ayudas = password_validation.password_validators_help_texts()
        # Assert: debe existir al menos un texto explicativo de la política.
        self.assertTrue(ayudas)


class VistasExtraTests(TestCase):
    """Comprueba comportamientos de registro y acceso desde las vistas HTTP."""

    def test_registro_autenticado_va_al_panel(self):
        # Arrange: inicia sesión con un usuario válido.
        self.client.force_login(crear())
        # Act: intenta abrir la página de registro estando ya autenticado.
        respuesta = self.client.get(reverse("cuentas:registro"))
        # Assert: redirige directamente al panel privado.
        self.assertRedirects(respuesta, reverse("cuentas:panel"))

    def test_registro_integrity_error_muestra_error_en_email(self):
        # Arrange: datos válidos y simulación de colisión IntegrityError al guardar.
        datos = {"nombre": "Ana Prueba", "email": "ana@test.local",
                 "password1": CLAVE, "password2": CLAVE}
        # Act: envía el POST con RegistroForm.save parcheado para lanzar IntegrityError.
        with patch("cuentas.views.RegistroForm.save", side_effect=IntegrityError):
            r = self.client.post(reverse("cuentas:registro"), datos)
        # Assert: responde 200 y agrega el mensaje de error en el campo email.
        self.assertEqual(r.status_code, 200)
        self.assertIn("email", r.context["form"].errors)

    def test_login_autenticado_va_al_panel(self):
        # Arrange: inicia sesión con un usuario válido.
        self.client.force_login(crear())
        # Act: solicita la pantalla de inicio de sesión.
        respuesta = self.client.get(reverse("cuentas:login"))
        # Assert: redirige al panel privado.
        self.assertRedirects(respuesta, reverse("cuentas:panel"))

    def test_panel_autenticado(self):
        # Arrange: inicia sesión con un usuario válido.
        self.client.force_login(crear())
        # Act: solicita la vista del panel privado.
        respuesta = self.client.get(reverse("cuentas:panel"))
        # Assert: responde 200 permitiendo el acceso.
        self.assertEqual(respuesta.status_code, 200)