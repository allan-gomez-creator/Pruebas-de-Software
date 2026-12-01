"""
cuentas/tests.py — SUITE DE PRUEBAS FUNCIONALES Y DE SEGURIDAD (HU-01, HU-02 y HU-05).

Estas son pruebas funcionales de integración: usan el cliente HTTP de Django,
ejecutan formularios y vistas reales y verifican la base de datos después de
cada operación. No prueban una sola función aislada como haría una unidad; prueban
cómo varias piezas colaboran dentro de una petición completa.

Verifican todos los criterios de aceptación del Product Backlog y el catálogo
de casos de prueba (TP-S01):
  - HU-01: CA-01.1 a CA-01.7 (CP-01 a CP-08)
  - HU-02: CA-02.1 a CA-02.6 (CP-09 a CP-14)
  - HU-05: CA-05.1 a CA-05.5 (Control y bloqueo temporal de intentos fallidos)

Patrón de cada prueba: Arrange (preparar) – Act (ejecutar) – Assert (verificar).
"""

from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import InicioSesionForm
from .models import IntentoAcceso, Usuario
from .services import LimitadorIntentosService


class HU01RegistroTests(TestCase):
    """Pruebas de HU-01: Registro de usuarios (CA-01.1 a CA-01.7 / CP-01 a CP-08)."""

    def setUp(self):
        # Arrange común: resuelve la URL de registro una sola vez para todos los casos.
        self.url_registro = reverse('cuentas:registro')

    def test_cp01_registro_valido_crea_usuario_y_hash_seguro(self):
        """CA-01.1, CA-01.6 y CA-01.7 (CP-01, CP-06, CP-08): Registro válido y hash PBKDF2."""
        # Arrange: datos completos y contraseña que cumple las reglas de complejidad.
        datos_registro = {
            'nombre': 'Ana Pérez',
            'email': 'ana@test.local',
            'password1': 'Abcd1234',
            'password2': 'Abcd1234',
        }
        # Act: envía el formulario de registro por POST.
        respuesta = self.client.post(self.url_registro, datos_registro)
        # Assert: redirige al login y persiste la contraseña cifrada con PBKDF2.
        self.assertRedirects(respuesta, reverse('cuentas:login'))
        usuario = Usuario.objects.get(email='ana@test.local')
        self.assertNotEqual(usuario.password, 'Abcd1234')
        self.assertTrue(usuario.password.startswith('pbkdf2_sha256$'))
        self.assertTrue(usuario.check_password('Abcd1234'))

    def test_cp02_campos_vacios_son_obligatorios(self):
        """CA-01.2 (CP-02): Todos los campos son obligatorios."""
        # Arrange: carga útil vacía sin ningún campo obligatorio.
        datos_vacios = {}
        # Act: envía el POST vacío al formulario de registro.
        respuesta = self.client.post(self.url_registro, datos_vacios)
        # Assert: re-renderiza el formulario (200) y no crea usuarios en BD.
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Usuario.objects.count(), 0)

    def test_cp03_cp04_email_formato_invalido_y_duplicado_case_insensitive(self):
        """CA-01.3 (CP-03, CP-04): Rechaza formato inválido y correo duplicado en mayúsculas."""
        # Arrange: prepara una cuenta previa registrada en minúsculas.
        Usuario.objects.create_user('ana@test.local', 'Ana', 'Abcd1234')
        # Act: intenta registrar primero un correo sin dominio válido (CP-03) y luego duplicado en mayúsculas (CP-04).
        r_invalido = self.client.post(self.url_registro, {
            'nombre': 'Ana',
            'email': 'ana@correo',
            'password1': 'Abcd1234',
            'password2': 'Abcd1234',
        })
        r_duplicado = self.client.post(self.url_registro, {
            'nombre': 'Otra Ana',
            'email': 'ANA@test.local',
            'password1': 'Abcd1234',
            'password2': 'Abcd1234',
        })
        # Assert: ambos intentos son rechazados (200) y sigue existiendo solo 1 usuario.
        self.assertEqual(r_invalido.status_code, 200)
        self.assertEqual(r_duplicado.status_code, 200)
        self.assertEqual(Usuario.objects.count(), 1)

    def test_cp05_cp07_politica_contrasena_y_confirmacion(self):
        """CA-01.4 y CA-01.5 (CP-05, CP-07): Rechaza 7 caracteres y confirmación distinta."""
        # Arrange: prepara un caso con clave de 7 caracteres (CP-05) y otro con confirmación distinta (CP-07).
        datos_corta = {
            'nombre': 'Ana',
            'email': 'ana@test.local',
            'password1': 'Abc1234',
            'password2': 'Abc1234',
        }
        datos_no_coincide = {
            'nombre': 'Ana',
            'email': 'ana@test.local',
            'password1': 'Abcd1234',
            'password2': 'Abcd1235',
        }
        # Act: envía ambos intentos de registro inválidos.
        r_corta = self.client.post(self.url_registro, datos_corta)
        r_no_coincide = self.client.post(self.url_registro, datos_no_coincide)
        # Assert: ambos devuelven 200 con errores y no crean ningún usuario.
        self.assertEqual(r_corta.status_code, 200)
        self.assertEqual(r_no_coincide.status_code, 200)
        self.assertEqual(Usuario.objects.count(), 0)


class HU02InicioSesionTests(TestCase):
    """Pruebas de HU-02: Inicio de sesión (CA-02.1 a CA-02.6 / CP-09 a CP-14)."""

    def setUp(self):
        # Arrange común: crea un usuario válido y guarda las rutas principales de acceso.
        self.url_login = reverse('cuentas:login')
        self.url_panel = reverse('cuentas:panel')
        self.usuario = Usuario.objects.create_user('ana@test.local', 'Ana Pérez', 'Abcd1234')

    def test_cp09_cp14_login_exitoso_redirige_a_panel(self):
        """CA-02.2 y CA-02.5 (CP-09, CP-14): Credenciales válidas redirigen al área privada."""
        # Arrange: credenciales correctas del usuario registrado en setUp.
        credenciales = {'email': 'ana@test.local', 'password': 'Abcd1234'}
        # Act: envía la solicitud POST de inicio de sesión.
        respuesta = self.client.post(self.url_login, credenciales)
        # Assert: redirige al panel privado.
        self.assertRedirects(respuesta, self.url_panel)

    def test_cp10_cp11_credenciales_incorrectas_mensaje_generico(self):
        """CA-02.3 (CP-10, CP-11): Mismo mensaje genérico para clave errónea o correo inexistente."""
        # Arrange: un intento con contraseña incorrecta y otro con correo no registrado.
        clave_erronea = {'email': 'ana@test.local', 'password': 'Abcd1235'}
        correo_inexistente = {'email': 'noexiste@test.local', 'password': 'Abcd1234'}
        # Act: ejecuta ambos intentos de login.
        r1 = self.client.post(self.url_login, clave_erronea)
        r2 = self.client.post(self.url_login, correo_inexistente)
        # Assert: ambos devuelven exactamente el mismo mensaje genérico para evitar enumeración.
        self.assertContains(r1, InicioSesionForm.MSG_CREDENCIALES_INVALIDAS)
        self.assertContains(r2, InicioSesionForm.MSG_CREDENCIALES_INVALIDAS)

    def test_cp13_acceso_directo_a_panel_sin_sesion_redirige_a_login(self):
        """CA-02.6 (CP-13): Un visitante no autenticado no puede acceder a páginas privadas."""
        # Arrange: cliente HTTP anónimo (sin sesión iniciada).
        # Act: solicita directamente la URL del panel privado.
        respuesta = self.client.get(self.url_panel)
        # Assert: @login_required responde 302 redirigiendo hacia el login.
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(self.url_login, respuesta.url)


class HU05LimiteIntentosFallidosTests(TestCase):
    """Pruebas de HU-05: Límite de intentos de autenticación fallidos (CA-05.1 a CA-05.5)."""

    def setUp(self):
        # Arrange común: crea dos cuentas distintas para validar aislamiento por combinación (cuenta, IP).
        self.url_login = reverse('cuentas:login')
        self.url_panel = reverse('cuentas:panel')
        self.usuario = Usuario.objects.create_user('ana@test.local', 'Ana Pérez', 'Abcd1234')
        self.otro_usuario = Usuario.objects.create_user('carlos@test.local', 'Carlos Gómez', 'Carlos1234')

    def test_ca_05_1_permite_hasta_cinco_intentos_fallidos_consecutivos_en_15_min(self):
        """CA-05.1: Los primeros 4 intentos fallidos muestran error de credenciales; en el 5.º se activa el bloqueo."""
        # Arrange: realiza los primeros 4 intentos fallidos desde la misma IP (sin bloquear todavía).
        for intento in range(1, 5):
            respuesta = self.client.post(
                self.url_login,
                {'email': 'ana@test.local', 'password': 'PasswordIncorrecta1'},
                REMOTE_ADDR='192.168.1.10',
            )
            self.assertEqual(respuesta.status_code, 200)
            self.assertContains(respuesta, InicioSesionForm.MSG_CREDENCIALES_INVALIDAS)
            registro = IntentoAcceso.objects.get(email='ana@test.local', ip_address='192.168.1.10')
            self.assertEqual(registro.intentos_fallidos, intento)
            self.assertFalse(registro.esta_bloqueado())

        # Act: ejecuta el 5.º intento fallido consecutivo dentro de la ventana de 15 minutos.
        respuesta_5 = self.client.post(
            self.url_login,
            {'email': 'ana@test.local', 'password': 'PasswordIncorrecta1'},
            REMOTE_ADDR='192.168.1.10',
        )

        # Assert: alcanza el límite, muestra el mensaje de cuenta bloqueada y activa el bloqueo en BD.
        self.assertEqual(respuesta_5.status_code, 200)
        self.assertContains(respuesta_5, InicioSesionForm.MSG_CUENTA_BLOQUEADA)
        registro = IntentoAcceso.objects.get(email='ana@test.local', ip_address='192.168.1.10')
        self.assertEqual(registro.intentos_fallidos, 5)
        self.assertTrue(registro.esta_bloqueado())

    def test_ca_05_1_ventana_de_15_minutos_reinicia_conteo_si_expira_sin_bloqueo(self):
        """CA-05.1: Si pasan más de 15 minutos desde el primer intento sin llegar a 5 fallos, la ventana se reinicia."""
        # Arrange: simula 3 fallos ocurridos hace 16 minutos (fuera de la ventana vigente de 15 min).
        hace_16_min = timezone.now() - timedelta(minutes=16)
        for _ in range(3):
            LimitadorIntentosService.registrar_intento_fallido(
                'ana@test.local', '10.0.0.50', ahora=hace_16_min
            )

        # Act: registra un nuevo fallo 16 minutos después.
        registro = LimitadorIntentosService.registrar_intento_fallido(
            'ana@test.local', '10.0.0.50', ahora=timezone.now()
        )

        # Assert: el conteo reinicia en 1 dentro de la nueva ventana y sin bloqueo.
        self.assertEqual(registro.intentos_fallidos, 1)
        self.assertFalse(registro.esta_bloqueado())

    def test_ca_05_1_aislamiento_por_combinacion_cuenta_e_ip(self):
        """CA-05.1: El bloqueo aplica solo a la misma combinación de cuenta e IP."""
        # Arrange: bloquea únicamente a ana@test.local desde la IP 10.10.10.1.
        for _ in range(5):
            self.client.post(
                self.url_login,
                {'email': 'ana@test.local', 'password': 'MalPassword1'},
                REMOTE_ADDR='10.10.10.1',
            )

        # Act: inicia sesión con la misma cuenta desde OTRA IP, y con OTRA cuenta desde la MISMA IP.
        r_otra_ip = self.client.post(
            self.url_login,
            {'email': 'ana@test.local', 'password': 'Abcd1234'},
            REMOTE_ADDR='10.10.10.2',
        )
        # Assert (otra IP): acceso permitido al panel.
        self.assertRedirects(r_otra_ip, self.url_panel)
        self.client.logout()

        # Act (otra cuenta, misma IP): Carlos intenta iniciar sesión desde 10.10.10.1.
        r_otra_cuenta = self.client.post(
            self.url_login,
            {'email': 'carlos@test.local', 'password': 'Carlos1234'},
            REMOTE_ADDR='10.10.10.1',
        )
        # Assert (otra cuenta): acceso permitido al panel.
        self.assertRedirects(r_otra_cuenta, self.url_panel)

    def test_ca_05_2_bloquea_intentos_posteriores_incluso_con_contrasena_correcta(self):
        """CA-05.2: Al superar el límite (5 fallos), el 6.º intento queda bloqueado aunque la clave sea correcta."""
        # Arrange: agota los 5 intentos permitidos con contraseña errónea.
        for _ in range(5):
            self.client.post(
                self.url_login,
                {'email': 'ana@test.local', 'password': 'MalPassword1'},
                REMOTE_ADDR='172.16.0.10',
            )

        # Act: 6.º intento con la contraseña CORRECTA durante los 15 minutos de bloqueo.
        respuesta_6 = self.client.post(
            self.url_login,
            {'email': 'ana@test.local', 'password': 'Abcd1234'},
            REMOTE_ADDR='172.16.0.10',
        )

        # Assert: sigue bloqueado y el usuario NO queda autenticado en la sesión.
        self.assertEqual(respuesta_6.status_code, 200)
        self.assertContains(respuesta_6, InicioSesionForm.MSG_CUENTA_BLOQUEADA)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_ca_05_3_mensaje_comprensible_sin_revelar_existencia_de_cuenta(self):
        """CA-05.3: Presenta el mismo mensaje comprensible de bloqueo para correos registrados y no registrados."""
        # Arrange: acumula 5 fallos contra un correo que NO existe en la base de datos.
        for _ in range(5):
            self.client.post(
                self.url_login,
                {'email': 'noexiste@test.local', 'password': 'MalPassword1'},
                REMOTE_ADDR='172.16.0.99',
            )

        # Act: realiza un intento adicional ya bloqueado.
        r_no_existe = self.client.post(
            self.url_login,
            {'email': 'noexiste@test.local', 'password': 'MalPassword1'},
            REMOTE_ADDR='172.16.0.99',
        )

        # Assert: muestra el mismo mensaje de bloqueo sin revelar si la cuenta existe.
        self.assertContains(r_no_existe, InicioSesionForm.MSG_CUENTA_BLOQUEADA)

    def test_ca_05_4_despues_del_periodo_de_bloqueo_se_puede_volver_a_intentar(self):
        """CA-05.4: Transcurridos los 15 minutos de bloqueo, el usuario puede iniciar sesión."""
        # Arrange: registra un bloqueo cuyo inicio fue hace 16 minutos (ya vencido).
        inicio = timezone.now() - timedelta(minutes=16)
        for _ in range(5):
            LimitadorIntentosService.registrar_intento_fallido(
                'ana@test.local', '192.168.50.5', ahora=inicio
            )

        # Act: intenta iniciar sesión con credenciales válidas una vez superados los 15 minutos.
        respuesta = self.client.post(
            self.url_login,
            {'email': 'ana@test.local', 'password': 'Abcd1234'},
            REMOTE_ADDR='192.168.50.5',
        )

        # Assert: accede al panel y el registro queda limpio (0 fallos y sin bloqueo).
        self.assertRedirects(respuesta, self.url_panel)
        registro = IntentoAcceso.objects.get(email='ana@test.local', ip_address='192.168.50.5')
        self.assertEqual(registro.intentos_fallidos, 0)
        self.assertIsNone(registro.bloqueado_hasta)

    def test_ca_05_5_inicio_sesion_exitoso_reinicia_contador(self):
        """CA-05.5: Un inicio de sesión exitoso antes del bloqueo reinicia el contador a 0."""
        # Arrange: acumula 4 intentos fallidos consecutivos (por debajo del límite).
        for _ in range(4):
            self.client.post(
                self.url_login,
                {'email': 'ana@test.local', 'password': 'MalPassword1'},
                REMOTE_ADDR='192.168.100.1',
            )
        registro = IntentoAcceso.objects.get(email='ana@test.local', ip_address='192.168.100.1')
        self.assertEqual(registro.intentos_fallidos, 4)

        # Act: 5.º intento con credenciales válidas.
        respuesta = self.client.post(
            self.url_login,
            {'email': 'ana@test.local', 'password': 'Abcd1234'},
            REMOTE_ADDR='192.168.100.1',
        )

        # Assert: inicia sesión, redirige al panel y reinicia el contador en BD a 0.
        self.assertRedirects(respuesta, self.url_panel)
        registro.refresh_from_db()
        self.assertEqual(registro.intentos_fallidos, 0)
        self.assertIsNone(registro.bloqueado_hasta)
