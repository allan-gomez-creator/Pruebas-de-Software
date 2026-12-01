
"""
Sprint_1/settings.py — CONFIGURACIÓN GENERAL del proyecto Django.

Configuración de aplicaciones, base de datos, autenticación,
seguridad, idioma, sesiones y correo electrónico.
"""

import os
from pathlib import Path

# Carpeta raíz del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent


# =============================================================================
# RECUPERACIÓN DE CONTRASEÑA (HU-03)
# =============================================================================

# Vigencia del enlace de recuperación: 30 minutos.
PASSWORD_RESET_TIMEOUT = 60 * 30


# =============================================================================
# SEGURIDAD
# =============================================================================

# Clave criptográfica usada por Django para firmar cookies, sesiones y tokens CSRF.
# En producción debe provenir siempre de la variable de entorno DJANGO_SECRET_KEY.
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-ujdih_llus32=mmvpf+hwpq0^#oe@n=ab*7#sscrw28^&1%pze',
)

# Activa páginas detalladas de error en desarrollo; en producción debe ser False.
DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'

# Lista de dominios/hosts autorizados a servir la aplicación (protege contra Host Header attacks).
ALLOWED_HOSTS = os.environ.get(
    'DJANGO_ALLOWED_HOSTS',
    'localhost,127.0.0.1'
).split(',')


# =============================================================================
# APLICACIONES
# =============================================================================

INSTALLED_APPS = [
    'django.contrib.admin',          # Panel administrativo de Django
    'django.contrib.auth',           # Sistema base de autenticación y permisos
    'django.contrib.contenttypes',   # Registro de tipos de modelos
    'django.contrib.sessions',       # Gestión de sesiones en servidor/BD
    'django.contrib.messages',       # Mensajes flash temporales entre vistas
    'django.contrib.staticfiles',    # Servicio de archivos CSS, JS e imágenes

    # Aplicaciones propias del proyecto
    'despliegue',                    # Vistas iniciales de verificación del entorno
    'cuentas.apps.CuentasConfig',    # Autenticación, registro, recuperación y bloqueo (HU-01..HU-05)
    'tareas.apps.TareasConfig',      # Organizador de tareas y calendario mensual (Sprint 3)
]


# =============================================================================
# MIDDLEWARE
# =============================================================================

# Cada petición pasa por estos componentes en orden descendente y la respuesta en orden inverso.
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',             # Valida tokens CSRF en formularios POST
    'django.contrib.auth.middleware.AuthenticationMiddleware',  # Asocia request.user con la sesión

    # HU-04: evita almacenar en caché las páginas privadas.
    'cuentas.middleware.SinCachePrivadasMiddleware',

    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',  # Evita incrustar el sitio en iframes
]


# =============================================================================
# CONFIGURACIÓN GENERAL
# =============================================================================

# Módulo que contiene las rutas URL principales del proyecto.
ROOT_URLCONF = 'Sprint_1.urls'

# Configuración del motor de plantillas HTML de Django.
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],          # No hay carpeta global; cada app guarda sus plantillas en templates/
        'APP_DIRS': True,    # Busca automáticamente plantillas dentro de cada app instalada
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',  # Expone `request` en plantillas
                'django.contrib.auth.context_processors.auth', # Expone `user` y permisos
                'django.contrib.messages.context_processors.messages',  # Expone `messages`
            ],
        },
    },
]

# Punto de entrada WSGI para servidores síncronos.
WSGI_APPLICATION = 'Sprint_1.wsgi.application'


# =============================================================================
# BASE DE DATOS
# =============================================================================

# Permite alternar entre PostgreSQL (por defecto) y SQLite mediante la variable DB_ENGINE.
DB_ENGINE = os.environ.get('DB_ENGINE', 'postgresql')

if DB_ENGINE == 'sqlite3':
    # Configuración ligera basada en archivo local para pruebas o desarrollo rápido.
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    # Conexión principal a PostgreSQL (las credenciales pueden sobrescribirse por entorno).
    DATABASES = {
        'default': {
            'ENGINE': f'django.db.backends.{DB_ENGINE}',
            'NAME': os.environ.get('DB_NAME', 'postgres'),
            'USER': os.environ.get('DB_USER', 'postgres'),
            'PASSWORD': os.environ.get('DB_PASSWORD', '123456'),
            'HOST': os.environ.get('DB_HOST', 'localhost'),
            'PORT': os.environ.get('DB_PORT', ''),
        }
    }


# =============================================================================
# AUTENTICACIÓN (HU-01 / HU-02)
# =============================================================================

# Modelo de usuario personalizado que usa correo electrónico en lugar de username.
AUTH_USER_MODEL = 'cuentas.Usuario'

# Ruta a la que @login_required redirige cuando el visitante no tiene sesión activa.
LOGIN_URL = 'cuentas:login'

# Destino por defecto tras iniciar sesión exitosamente si no hay parámetro `next`.
LOGIN_REDIRECT_URL = 'cuentas:panel'

# =============================================================================
# CONTROL DE INTENTOS FALLIDOS DE AUTENTICACIÓN (HU-05)
# =============================================================================
# CA-05.1: máximo 5 intentos fallidos consecutivos para una misma combinación
#          de cuenta e IP durante una ventana de 15 minutos.
# CA-05.2: al superar el límite, bloqueo temporal durante 15 minutos.
AUTH_MAX_INTENTOS_FALLIDOS = int(os.environ.get('AUTH_MAX_INTENTOS_FALLIDOS', '5'))
AUTH_VENTANA_INTENTOS_MINUTOS = int(os.environ.get('AUTH_VENTANA_INTENTOS_MINUTOS', '15'))
AUTH_TIEMPO_BLOQUEO_MINUTOS = int(os.environ.get('AUTH_TIEMPO_BLOQUEO_MINUTOS', '15'))

# Algoritmo de hash de contraseñas (CA-01.7): PBKDF2-SHA256 con sal aleatoria
# y 1.500.000 iteraciones. Es el que Django usa por defecto; se deja escrito
# para que quede documentado. Nunca se guarda la contraseña en texto plano.
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
]

# Reglas de complejidad aplicadas tanto en registro (HU-01) como en recuperación (HU-03).
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8},
    },
    {
        'NAME': 'cuentas.validators.ComplejidadContrasenaValidator',
    },
]


# =============================================================================
# IDIOMA Y ZONA HORARIA
# =============================================================================

LANGUAGE_CODE = 'es-co'            # Mensajes y formatos en español de Colombia

TIME_ZONE = 'America/Bogota'       # Zona horaria local para fechas y calendario

USE_I18N = True                    # Habilita internacionalización de textos
USE_TZ = True                      # Guarda fechas con zona horaria (UTC en BD)


# =============================================================================
# ARCHIVOS ESTÁTICOS
# =============================================================================

# Prefijo URL desde el cual se sirven los archivos CSS y JS estáticos.
STATIC_URL = 'static/'


# =============================================================================
# CORREO ELECTRÓNICO (HU-03)
# =============================================================================

# Credenciales SMTP leídas únicamente desde variables de entorno (nunca en código).
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')

if EMAIL_HOST_USER:
    # Modo B: envío real mediante SMTP de Gmail con cifrado TLS.
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = 'smtp.gmail.com'
    EMAIL_PORT = 587
    EMAIL_USE_TLS = True
    EMAIL_USE_SSL = False
    EMAIL_TIMEOUT = 20
    DEFAULT_FROM_EMAIL = EMAIL_HOST_USER
else:
    # Modo A (desarrollo): imprime los correos en la consola con enlaces legibles.
    EMAIL_BACKEND = 'cuentas.correo_consola.EmailBackend'
    DEFAULT_FROM_EMAIL = 'no-reply@tudominio.com'

# ALTER USER postgres WITH PASSWORD '123456'
