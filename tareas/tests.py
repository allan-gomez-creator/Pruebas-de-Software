"""
Pruebas funcionales del módulo de tareas.

Se prueban tanto el formulario como las vistas completas de Django:
crear, listar, consultar, editar y eliminar tareas. Estas pruebas usan
TestCase, por lo que cuentan con una base de datos aislada y con un cliente
HTTP que simula las solicitudes de un navegador.

Hay pruebas de validación (datos incorrectos), autorización (otro usuario),
integridad (la tarea pertenece a su dueño) y presentación (listado/calendario).

Patrón de cada prueba: Arrange (preparar) – Act (ejecutar) – Assert (verificar).
"""

from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .forms import TareaForm
from .models import EstadoTarea, Tarea
from .views import _mes_anterior_y_siguiente

# Modelo de usuario activo y contraseña estándar para las pruebas de tareas.
Usuario = get_user_model()
CLAVE = "Prueba2026Ok"
# Acelera la creación de usuarios en pruebas usando un hasher rápido (solo durante tests).
RAPIDO = override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])


def datos(**cambios):
    """Prepara datos válidos de formulario y permite reemplazar un campo."""
    d = {"nombre": "Entregar informe", "descripcion": "Informe final",
         "fecha_inicio": "2026-11-20", "fecha_fin": "2026-11-25", "estado": "Pendiente"}
    d.update(cambios)
    return d


def crear_tarea(usuario, nombre="Tarea base", **extra):
    """Crea rápidamente una tarea real en la base de datos de prueba."""
    campos = dict(nombre=nombre, descripcion="Detalle", fecha_inicio=date(2026, 11, 20),
                  fecha_fin=date(2026, 11, 25), estado=EstadoTarea.PENDIENTE)
    campos.update(extra)
    return Tarea.objects.create(usuario=usuario, **campos)


# ------------------------------------------------------------ FORMULARIO
class TareaFormTests(TestCase):
    """Pruebas de los campos y reglas antes de intentar guardar."""

    def test_valido_con_los_cinco_campos(self):  # CA-01
        # Arrange: instancia el formulario con los cinco datos principales válidos.
        form = TareaForm(datos())
        # Act: ejecuta la validación del formulario.
        es_valido = form.is_valid()
        # Assert: el formulario debe ser válido.
        self.assertTrue(es_valido)

    def test_descripcion_es_opcional(self):
        # Arrange: formulario válido pero con la descripción vacía.
        form = TareaForm(datos(descripcion=""))
        # Act: valida el formulario.
        es_valido = form.is_valid()
        # Assert: debe aceptar una descripción vacía sin errores.
        self.assertTrue(es_valido)

    def test_nombre_vacio(self):  # CA-02
        # Arrange: datos con el campo nombre vacío.
        form = TareaForm(datos(nombre=""))
        # Act: valida el formulario.
        es_valido = form.is_valid()
        # Assert: es inválido y muestra el mensaje configurado para nombre obligatorio.
        self.assertFalse(es_valido)
        self.assertIn("El nombre es obligatorio.", form.errors["nombre"])

    def test_nombre_solo_espacios(self):
        # Arrange: nombre compuesto únicamente por espacios en blanco.
        form = TareaForm(datos(nombre="   "))
        # Act: valida el formulario.
        es_valido = form.is_valid()
        # Assert: espacios vacíos no cuentan como un nombre real.
        self.assertFalse(es_valido)

    def test_fechas_obligatorias(self):  # CA-02
        # Arrange: formulario sin fecha de inicio ni fecha de fin.
        form = TareaForm(datos(fecha_inicio="", fecha_fin=""))
        # Act: valida el formulario.
        es_valido = form.is_valid()
        # Assert: ambos campos de fecha reportan error.
        self.assertFalse(es_valido)
        self.assertIn("fecha_inicio", form.errors)
        self.assertIn("fecha_fin", form.errors)

    def test_fechas_invertidas(self):  # CA-02 y CA-11
        # Arrange: fecha final anterior a la fecha de inicio.
        form = TareaForm(datos(fecha_inicio="2026-11-25", fecha_fin="2026-11-20"))
        # Act: valida el formulario.
        es_valido = form.is_valid()
        # Assert: debe ser rechazado con error en fecha_fin.
        self.assertFalse(es_valido)
        self.assertIn("fecha_fin", form.errors)

    def test_misma_fecha_es_valida(self):
        # Arrange: tarea que comienza y termina el mismo día.
        form = TareaForm(datos(fecha_inicio="2026-11-20", fecha_fin="2026-11-20"))
        # Act: valida el formulario.
        es_valido = form.is_valid()
        # Assert: el rango de un solo día es válido.
        self.assertTrue(es_valido)

    def test_estado_no_permitido(self):  # CA-10
        # Arrange: valor de estado fuera del catálogo EstadoTarea.
        form = TareaForm(datos(estado="Cancelada"))
        # Act: valida el formulario.
        es_valido = form.is_valid()
        # Assert: rechaza el estado y reporta error en el campo estado.
        self.assertFalse(es_valido)
        self.assertIn("estado", form.errors)

    def test_estados_permitidos(self):  # CA-10
        # Arrange: los tres estados oficiales del catálogo.
        estados = ("Pendiente", "En progreso", "Completada")
        for estado in estados:
            # Act: valida el formulario con cada estado permitido.
            es_valido = TareaForm(datos(estado=estado)).is_valid()
            # Assert: cada estado del catálogo debe ser aceptado.
            self.assertTrue(es_valido, estado)


# ----------------------------------------------------------------- VISTAS
@RAPIDO
class AccesoSinSesionTests(TestCase):
    """Pruebas de seguridad: ninguna vista debe funcionar sin iniciar sesión."""

    def test_visitante_redirigido_al_login(self):  # CA-09
        # Arrange: crea una tarea existente y prepara todas las URLs privadas del módulo.
        tarea = crear_tarea(Usuario.objects.create_user("a@test.local", "Ana", CLAVE))
        urls = [reverse("tareas:lista"), reverse("tareas:calendario"),
                reverse("tareas:crear"),
                reverse("tareas:detalle", args=[tarea.pk]),
                reverse("tareas:editar", args=[tarea.pk]),
                reverse("tareas:eliminar", args=[tarea.pk])]
        for url in urls:
            # Act: solicita cada ruta sin iniciar sesión.
            r = self.client.get(url)
            # Assert: redirige al login conservando ?next=<url>.
            self.assertRedirects(r, f"{reverse('cuentas:login')}?next={url}", msg_prefix=url)

    def test_visitante_no_puede_crear_editar_ni_eliminar(self):  # CA-09
        # Arrange: crea una tarea base con cliente sin autenticar.
        tarea = crear_tarea(Usuario.objects.create_user("a@test.local", "Ana", CLAVE))
        # Act: intenta crear, editar y eliminar mediante POST directos sin sesión.
        self.client.post(reverse("tareas:crear"), datos())
        self.client.post(reverse("tareas:editar", args=[tarea.pk]), datos(nombre="Hackeada"))
        self.client.post(reverse("tareas:eliminar", args=[tarea.pk]))
        # Assert: la base de datos permanece intacta.
        self.assertEqual(Tarea.objects.count(), 1)
        tarea.refresh_from_db()
        self.assertEqual(tarea.nombre, "Tarea base")


@RAPIDO
class CrearTareaTests(TestCase):
    """Pruebas funcionales del formulario y proceso de creación."""

    def setUp(self):
        # Arrange común: crea e inicia sesión con un usuario de prueba antes de cada caso.
        self.usuario = Usuario.objects.create_user("a@test.local", "Ana", CLAVE)
        self.client.force_login(self.usuario)
        self.url = reverse("tareas:crear")

    def test_get_muestra_formulario(self):
        # Arrange: usuario autenticado en setUp.
        # Act: abre la vista de creación mediante GET.
        respuesta = self.client.get(self.url)
        # Assert: responde HTTP 200 con el formulario vacío.
        self.assertEqual(respuesta.status_code, 200)

    def test_crear_valida(self):  # CA-01
        # Arrange: carga útil válida para nueva tarea.
        carga = datos()
        # Act: envía el POST de creación.
        r = self.client.post(self.url, carga)
        # Assert: redirige al listado y persiste la tarea asociada al usuario actual.
        self.assertRedirects(r, reverse("tareas:lista"))
        tarea = Tarea.objects.get()
        self.assertEqual(tarea.usuario, self.usuario)
        self.assertEqual(tarea.estado, "Pendiente")

    def test_nombre_vacio_no_crea(self):  # CA-02
        # Arrange: datos con nombre vacío.
        carga = datos(nombre="")
        # Act: envía el POST inválido.
        r = self.client.post(self.url, carga)
        # Assert: re-renderiza el formulario (200) sin crear registros en BD.
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Tarea.objects.count(), 0)

    def test_fechas_invertidas_no_crea(self):  # CA-02
        # Arrange: datos con fecha_fin menor a fecha_inicio.
        carga = datos(fecha_inicio="2026-11-25", fecha_fin="2026-11-20")
        # Act: intenta crear la tarea.
        r = self.client.post(self.url, carga)
        # Assert: responde 200 con error y no guarda la tarea.
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Tarea.objects.count(), 0)

    def test_estado_no_permitido_no_crea(self):  # CA-10
        # Arrange: datos con un estado fuera del catálogo.
        carga = datos(estado="Cancelada")
        # Act: intenta crear la tarea.
        r = self.client.post(self.url, carga)
        # Assert: responde 200 y no crea ningún registro.
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Tarea.objects.count(), 0)

    def test_metodo_no_permitido(self):
        # Arrange: usuario autenticado en setUp.
        # Act: envía un método HTTP DELETE no permitido por la vista.
        respuesta = self.client.delete(self.url)
        # Assert: @require_http_methods(['GET', 'POST']) responde HTTP 405.
        self.assertEqual(respuesta.status_code, 405)


@RAPIDO
class LeerTareasYCalendarioTests(TestCase):
    """Pruebas de consulta, aislamiento de datos y representación en el calendario."""

    def setUp(self):
        # Arrange común: prepara dos usuarios distintos para verificar el aislamiento de tareas.
        self.ana = Usuario.objects.create_user("a@test.local", "Ana", CLAVE)
        self.luis = Usuario.objects.create_user("l@test.local", "Luis", CLAVE)
        self.client.force_login(self.ana)

    def test_listado_muestra_tarea_guardada(self):  # CA-03
        # Arrange: crea una tarea para Ana.
        crear_tarea(self.ana, nombre="Estudiar Django")
        # Act: consulta el listado principal.
        r = self.client.get(reverse("tareas:lista"))
        # Assert: la tarea recién creada aparece en la respuesta.
        self.assertContains(r, "Estudiar Django")

    def test_tarea_aparece_en_listado_y_calendario_en_rango_de_fechas(self):  # CA-03
        # Arrange: crea una tarea que abarca del 20 al 22 de noviembre de 2026.
        tarea = crear_tarea(
            self.ana,
            nombre="Sprint Review",
            fecha_inicio=date(2026, 11, 20),
            fecha_fin=date(2026, 11, 22),
            estado=EstadoTarea.EN_PROGRESO,
        )
        for nombre_url in ("tareas:lista", "tareas:calendario"):
            # Act: solicita la vista (listado o calendario dedicado) para noviembre 2026.
            r = self.client.get(reverse(nombre_url), {"anio": 2026, "mes": 11})
            # Assert: aparece en los días 20..22 y NO aparece en los días 19 ni 23.
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, "Sprint Review")
            for dia in ("2026-11-20", "2026-11-21", "2026-11-22"):
                self.assertContains(r, f'data-evento-fecha="{dia}"')
            self.assertNotContains(r, 'data-evento-fecha="2026-11-19"')
            self.assertNotContains(r, 'data-evento-fecha="2026-11-23"')
            self.assertContains(r, f'data-tarea-id="{tarea.pk}"')

    def test_calendario_sin_tareas_usa_mes_actual_y_maneja_parametros_invalidos(self):
        # Arrange: usuario sin tareas y parámetros GET corruptos.
        parametros = {"anio": "invalido", "mes": "99"}
        # Act: solicita el calendario con parámetros inválidos.
        r = self.client.get(reverse("tareas:calendario"), parametros)
        # Assert: responde 200 sin fallar y renderiza el calendario del mes actual.
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Calendario")

    def test_mes_anterior_y_siguiente_cambio_de_anio(self):
        # Arrange: meses límite del año (enero y diciembre de 2026).
        # Act: calcula los meses adyacentes para ambos bordes.
        borde_enero = _mes_anterior_y_siguiente(2026, 1)
        borde_diciembre = _mes_anterior_y_siguiente(2026, 12)
        # Assert: cruza correctamente de año hacia atrás y hacia adelante.
        self.assertEqual(borde_enero, ((2025, 12), (2026, 2)))
        self.assertEqual(borde_diciembre, ((2026, 11), (2027, 1)))

    def test_listado_solo_muestra_tareas_propias(self):
        # Arrange: crea una tarea de Ana y otra de Luis.
        crear_tarea(self.ana, nombre="De Ana")
        crear_tarea(self.luis, nombre="De Luis")
        # Act: Ana consulta su listado de tareas.
        r = self.client.get(reverse("tareas:lista"))
        # Assert: solo ve su propia tarea y nunca la de Luis.
        self.assertContains(r, "De Ana")
        self.assertNotContains(r, "De Luis")

    def test_detalle_muestra_datos_completos(self):  # CA-04
        # Arrange: crea una tarea con nombre y descripción detallada.
        tarea = crear_tarea(self.ana, nombre="Con detalle", descripcion="Descripcion completa")
        # Act: consulta la vista de detalle.
        r = self.client.get(reverse("tareas:detalle", args=[tarea.pk]))
        # Assert: responde 200 mostrando título y descripción completos.
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Con detalle")
        self.assertContains(r, "Descripcion completa")

    def test_detalle_de_otro_usuario_da_404(self):
        # Arrange: crea una tarea propiedad de Luis.
        ajena = crear_tarea(self.luis)
        # Act: Ana intenta consultar el detalle de esa tarea por PK.
        respuesta = self.client.get(reverse("tareas:detalle", args=[ajena.pk]))
        # Assert: responde 404 (protección IDOR).
        self.assertEqual(respuesta.status_code, 404)

    def test_detalle_inexistente_da_404(self):  # CA-12
        # Arrange: identificador inexistente en la base de datos.
        pk_inexistente = 9999
        # Act: consulta el detalle de esa PK.
        respuesta = self.client.get(reverse("tareas:detalle", args=[pk_inexistente]))
        # Assert: responde 404.
        self.assertEqual(respuesta.status_code, 404)


@RAPIDO
class EditarTareaTests(TestCase):
    """Pruebas de edición y de actualización visible en listado y calendario."""

    def setUp(self):
        # Arrange común: crea dos usuarios y una tarea base propiedad de Ana para editarla.
        self.ana = Usuario.objects.create_user("a@test.local", "Ana", CLAVE)
        self.luis = Usuario.objects.create_user("l@test.local", "Luis", CLAVE)
        self.client.force_login(self.ana)
        self.tarea = crear_tarea(
            self.ana,
            nombre="Tarea original",
            descripcion="Descripcion inicial",
            fecha_inicio=date(2026, 11, 10),
            fecha_fin=date(2026, 11, 12),
            estado=EstadoTarea.PENDIENTE,
        )
        self.url = reverse("tareas:editar", args=[self.tarea.pk])

    def test_get_muestra_formulario_precargado(self):  # CA-05
        # Arrange: tarea original preparada en setUp.
        # Act: solicita el formulario de edición por GET.
        r = self.client.get(self.url)
        # Assert: responde 200 con los valores actuales precargados.
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Editar tarea")
        self.assertContains(r, "Tarea original")
        self.assertContains(r, "Descripcion inicial")

    def test_modificar_nombre_descripcion_fechas_y_estado_se_refleja_en_listado_y_calendario(self):  # CA-05 y CA-06
        # Arrange: nuevos valores para todos los campos editables de la tarea.
        nuevos_datos = {
            "nombre": "Tarea actualizada",
            "descripcion": "Nueva descripcion detallada",
            "fecha_inicio": "2026-11-15",
            "fecha_fin": "2026-11-17",
            "estado": EstadoTarea.COMPLETADA,
        }

        # Act: envía la actualización por POST.
        r = self.client.post(self.url, nuevos_datos)

        # Assert (BD — CA-05): redirige al listado y persiste todos los campos modificados.
        self.assertRedirects(r, reverse("tareas:lista"))
        self.tarea.refresh_from_db()
        self.assertEqual(self.tarea.nombre, "Tarea actualizada")
        self.assertEqual(self.tarea.descripcion, "Nueva descripcion detallada")
        self.assertEqual(self.tarea.fecha_inicio, date(2026, 11, 15))
        self.assertEqual(self.tarea.fecha_fin, date(2026, 11, 17))
        self.assertEqual(self.tarea.estado, EstadoTarea.COMPLETADA)

        # Assert (UI — CA-06): los cambios se reflejan en el listado y en el nuevo rango 15..17 del calendario.
        r_lista = self.client.get(reverse("tareas:lista"), {"anio": 2026, "mes": 11})
        self.assertContains(r_lista, "Tarea actualizada")
        self.assertNotContains(r_lista, "Tarea original")
        self.assertContains(r_lista, "15/11/2026")
        self.assertContains(r_lista, "17/11/2026")
        self.assertContains(r_lista, "Completada")

        for dia_nuevo in ("2026-11-15", "2026-11-16", "2026-11-17"):
            self.assertContains(r_lista, f'data-evento-fecha="{dia_nuevo}"')
        for dia_antiguo in ("2026-11-10", "2026-11-11", "2026-11-12"):
            self.assertNotContains(r_lista, f'data-evento-fecha="{dia_antiguo}"')

        r_cal = self.client.get(reverse("tareas:calendario"), {"anio": 2026, "mes": 11})
        self.assertContains(r_cal, "Tarea actualizada")
        for dia_nuevo in ("2026-11-15", "2026-11-16", "2026-11-17"):
            self.assertContains(r_cal, f'data-evento-fecha="{dia_nuevo}"')

    def test_editar_con_datos_invalidos_no_modifica(self):  # CA-02 y CA-05
        # Arrange: datos inválidos (nombre vacío y fechas invertidas).
        carga_invalida = datos(nombre="", fecha_inicio="2026-11-25", fecha_fin="2026-11-20")
        # Act: envía el POST de edición con errores.
        r = self.client.post(self.url, carga_invalida)
        # Assert: responde 200 y conserva intacta la tarea original en BD.
        self.assertEqual(r.status_code, 200)
        self.tarea.refresh_from_db()
        self.assertEqual(self.tarea.nombre, "Tarea original")

    def test_no_puede_editar_tarea_de_otro_usuario(self):
        # Arrange: crea una tarea perteneciente a Luis.
        ajena = crear_tarea(self.luis, nombre="De Luis")
        # Act: Ana intenta modificarla enviando un POST.
        r = self.client.post(reverse("tareas:editar", args=[ajena.pk]), datos(nombre="Intruso"))
        # Assert: responde 404 y el nombre original de Luis no cambia.
        self.assertEqual(r.status_code, 404)
        ajena.refresh_from_db()
        self.assertEqual(ajena.nombre, "De Luis")

    def test_editar_inexistente_da_404(self):  # CA-12
        # Arrange: URL de edición para un identificador inexistente.
        url_inexistente = reverse("tareas:editar", args=[9999])
        # Act: realiza tanto GET como POST sobre esa URL.
        r_get = self.client.get(url_inexistente)
        r_post = self.client.post(url_inexistente, datos())
        # Assert: ambas peticiones devuelven 404.
        self.assertEqual(r_get.status_code, 404)
        self.assertEqual(r_post.status_code, 404)


@RAPIDO
class EliminarTareaTests(TestCase):
    """Pruebas de confirmación, eliminación y restricciones por propietario."""

    def setUp(self):
        # Arrange común: prepara dos usuarios e inicia sesión con Ana.
        self.ana = Usuario.objects.create_user("a@test.local", "Ana", CLAVE)
        self.luis = Usuario.objects.create_user("l@test.local", "Luis", CLAVE)
        self.client.force_login(self.ana)

    def test_get_pide_confirmacion_y_no_borra(self):  # CA-07
        # Arrange: crea una tarea propiedad de Ana.
        tarea = crear_tarea(self.ana)
        # Act: abre la pantalla de confirmación mediante GET.
        r = self.client.get(reverse("tareas:eliminar", args=[tarea.pk]))
        # Assert: responde 200 y la tarea sigue existiendo en BD.
        self.assertEqual(r.status_code, 200)
        self.assertTrue(Tarea.objects.filter(pk=tarea.pk).exists())

    def test_post_elimina_y_desaparece_del_listado(self):  # CA-07 y CA-08
        # Arrange: crea una tarea destinada a ser eliminada.
        tarea = crear_tarea(self.ana, nombre="Para borrar")
        # Act: confirma la eliminación enviando POST.
        r = self.client.post(reverse("tareas:eliminar", args=[tarea.pk]))
        # Assert: redirige al listado, borra el registro de BD y ya no aparece en pantalla.
        self.assertRedirects(r, reverse("tareas:lista"))
        self.assertFalse(Tarea.objects.filter(pk=tarea.pk).exists())
        self.assertNotContains(self.client.get(reverse("tareas:lista")), "Para borrar")

    def test_eliminar_inexistente_da_404(self):  # CA-12
        # Arrange: URL de eliminación de una PK inexistente.
        url_inexistente = reverse("tareas:eliminar", args=[9999])
        # Act: intenta eliminar mediante POST.
        respuesta = self.client.post(url_inexistente)
        # Assert: responde 404.
        self.assertEqual(respuesta.status_code, 404)

    def test_no_puede_eliminar_tarea_ajena(self):
        # Arrange: crea una tarea perteneciente a Luis.
        ajena = crear_tarea(self.luis)
        # Act: Ana intenta eliminarla enviando POST.
        r = self.client.post(reverse("tareas:eliminar", args=[ajena.pk]))
        # Assert: responde 404 y preserva la tarea en BD.
        self.assertEqual(r.status_code, 404)
        self.assertTrue(Tarea.objects.filter(pk=ajena.pk).exists())
