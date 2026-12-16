"""Configuración del Sistema de programas de PROBOSQUE.

Todo lo que cambia entre equipos se lee de variables de entorno (ver .env.ejemplo).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env(nombre, defecto=""):
    return os.environ.get(nombre, defecto)


def _lista(nombre, defecto=""):
    return [v.strip() for v in _env(nombre, defecto).split(",") if v.strip()]


SECRET_KEY = _env("DJANGO_SECRET_KEY", "desarrollo-no-usar-en-produccion")
DEBUG = _env("DJANGO_DEBUG", "0") == "1"
ALLOWED_HOSTS = _lista("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = _lista("DJANGO_CSRF_TRUSTED_ORIGINS", "http://localhost:8080")

if _env("GDAL_LIBRARY_PATH"):
    GDAL_LIBRARY_PATH = _env("GDAL_LIBRARY_PATH")
if _env("GEOS_LIBRARY_PATH"):
    GEOS_LIBRARY_PATH = _env("GEOS_LIBRARY_PATH")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.gis",
    "simple_history",
    "nucleo",
    "recepcion",
    "dictamen",
    "contrato",
    "pagos",
    "ejecucion",
    "seguimiento",
    "portal",
    "convocatorias",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "portal.middleware.SoloPortalMiddleware",
    "nucleo.middleware.CambioContrasenaObligatorioMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "simple_history.middleware.HistoryRequestMiddleware",
]

ROOT_URLCONF = "probosque.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "plantillas"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "nucleo.contexto.sistema",
            ],
        },
    },
]

WSGI_APPLICATION = "probosque.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "NAME": _env("BD_NOMBRE", "probosque"),
        "USER": _env("BD_USUARIO", "probosque"),
        "PASSWORD": _env("BD_CONTRASENA", "probosque-desarrollo"),
        "HOST": _env("BD_SERVIDOR", "localhost"),
        "PORT": _env("BD_PUERTO", "5432"),
        "CONN_MAX_AGE": 60,
    }
}

AUTH_USER_MODEL = "nucleo.Usuario"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
]
LOGIN_URL = "nucleo:entrar"
LOGIN_REDIRECT_URL = "nucleo:bandeja"
LOGOUT_REDIRECT_URL = "nucleo:entrar"

LANGUAGE_CODE = "es-mx"
# Único idioma del sistema: sin esta lista, LocaleMiddleware toma el idioma del navegador y un navegador en inglés
# recibía las fechas largas en inglés («Wednesday 16 de December»), también en los acuses PDF que se guardan.
LANGUAGES = [("es-mx", "Español (México)")]
TIME_ZONE = "America/Mexico_City"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "estaticos"]
STATIC_ROOT = _env("ESTATICOS_RAIZ", str(BASE_DIR / "estaticos_recolectados"))

# Archivos del expediente en disco (FileSystemStorage, volumen de Docker). No hay MEDIA_URL
# pública: se descargan por la vista nucleo:archivo, que revisa el permiso.
MEDIA_ROOT = _env("ARCHIVOS_RAIZ", str(BASE_DIR / "archivos_locales"))
MEDIA_URL = "/archivos/"
USAR_X_ACCEL = _env("USAR_X_ACCEL", "0") == "1"
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 10 * 1024 * 1024

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Carpetas de datos del sistema
REGLAS_DIR = BASE_DIR / "reglas"
DATOS_DIR = BASE_DIR / "datos"
# Certificados públicos (.cer/.pem) de Autoridades Certificadoras (AC) de confianza para e.firma local (V-01, W-03, Y-01).
# Vacío por omisión: sin AC configurada no se acepta ningún certificado. En producción apuntar a las AC públicas del SAT;
# en desarrollo/pruebas se configura en docker-compose.yml hacia la AC de prueba.
# EFIRMA_PERMITIR_AC_PRUEBA silencia nucleo.W001 solo en demostración/pruebas (CARGAR_DEMO=1); en producción vale False.
_efirma_ac_dir = _env("EFIRMA_AC_DIR", "").strip()
EFIRMA_AC_DIR = Path(_efirma_ac_dir) if _efirma_ac_dir else None
EFIRMA_PERMITIR_AC_PRUEBA = _env("EFIRMA_PERMITIR_AC_PRUEBA", _env("CARGAR_DEMO", "0")) == "1"

# Correo electrónico para los avisos a las personas (R-1 y D-157; ver nucleo/correo.py).
# Con EMAIL_HOST configurado usa SMTP (sin credenciales en el repositorio); sin EMAIL_HOST usa consola en desarrollo.
EMAIL_HOST = _env("EMAIL_HOST", "").strip()
EMAIL_PORT = int(_env("EMAIL_PORT", "587"))
EMAIL_HOST_USER = _env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = _env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = _env("EMAIL_USE_TLS", "1") == "1"
EMAIL_USE_SSL = _env("EMAIL_USE_SSL", "0") == "1"
EMAIL_TIMEOUT = 15   # segundos: un servidor que no responde no deja esperando la pantalla (D-157)
DEFAULT_FROM_EMAIL = _env("DEFAULT_FROM_EMAIL", "no-responder@probosque.edomex.gob.mx")
EMAIL_BACKEND = _env(
    "EMAIL_BACKEND",
    "django.core.mail.backends.smtp.EmailBackend" if EMAIL_HOST else "django.core.mail.backends.console.EmailBackend",
)

MAPA_TESELAS_URL = _env("MAPA_TESELAS_URL", "https://tile.openstreetmap.org/{z}/{x}/{y}.png")
# Calculadora forestal (página estática de docs/calculadora): Nginx la sirve en /calculadora/ (docker/nginx.conf).
CALCULADORA_URL = _env("CALCULADORA_URL", "/calculadora/")
# Rásters locales de la Calculadora forestal montados de solo lectura para la revisión satelital preliminar (HU-4.2, Cambio 2).
_calc_res_dir = _env("CALCULADORA_RESULTADOS_DIR", "").strip()
CALCULADORA_RESULTADOS_DIR = Path(_calc_res_dir) if _calc_res_dir else None

SESSION_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = "DENY"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"consola": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["consola"], "level": "INFO"},
    "loggers": {"weasyprint": {"level": "ERROR"}, "fontTools": {"level": "ERROR"}},
}
