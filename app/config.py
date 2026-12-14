"""Configuración por ambiente.

El ambiente se elige con la variable ``AUTOMATE_ENV`` (development, testing, production).
Todos los valores sensibles se leen de variables de entorno o del archivo ``.env``
(no versionado). Ver ``.env.example``.
"""
import os
import tempfile
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Se carga aquí (y no en create_app) porque las clases de configuración leen el
# entorno al importarse. Las variables ya definidas en el sistema tienen prioridad.
load_dotenv(BASE_DIR / ".env")


def _env(nombre: str, defecto=None):
    """Lee una variable de entorno; vacía equivale a no definida."""
    valor = os.getenv(nombre)
    return defecto if valor is None or not valor.strip() else valor.strip()


def _bool(nombre: str, defecto: bool = False) -> bool:
    valor = _env(nombre)
    if valor is None:
        return defecto
    return valor.strip().lower() in {"1", "true", "si", "sí", "yes", "on"}


def _lista(nombre: str) -> list[str] | None:
    valor = _env(nombre)
    if not valor:
        return None
    return [v.strip() for v in valor.split(",") if v.strip()]


class Config:

    SECRET_KEY = _env("SECRET_KEY")

    # Base de datos: SQL Server AUTOMATE_CANELLA (obligatoria; ver scripts/sqlserver/README.md).
    SQLALCHEMY_DATABASE_URI = _env("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # Un firewall, la VPN o un reinicio de SQL Server cortan conexiones del pool sin avisar; sin
    # esto, la siguiente petición falla con «conexión perdida». pool_recycle (por debajo del
    # timeout típico de un firewall) las renueva antes; pool_pre_ping atrapa las que igual caen.
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": int(_env("DB_POOL_RECYCLE_SEGUNDOS", "280")),
    }

    # Sesiones
    SESSION_COOKIE_NAME = "automate_canella_session"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", False)
    # Inactividad y jornada máxima: las controla app/core/sesion.py. La cookie vive lo que la
    # jornada para que el servidor pueda decir por qué venció (inactividad o jornada).
    SESION_INACTIVIDAD_MINUTOS = float(_env("SESION_INACTIVIDAD_MINUTOS", "60"))
    SESION_MAXIMA_HORAS = float(_env("SESION_MAXIMA_HORAS", "10"))
    SESION_AVISO_SEGUNDOS = int(_env("SESION_AVISO_SEGUNDOS", "120"))
    PERMANENT_SESSION_LIFETIME = timedelta(hours=SESION_MAXIMA_HORAS)

    # Tope de tamaño de cualquier petición (formularios y archivos), para todo el hub: el servidor
    # corta la subida antes de que una vista la lea, así un módulo que olvide su propio límite no
    # llena el disco. Un módulo puede validar un límite menor (p. ej. la factura de Expedientes).
    SUBIDA_MAXIMA_MB = int(_env("SUBIDA_MAXIMA_MB", "25"))
    MAX_CONTENT_LENGTH = SUBIDA_MAXIMA_MB * 1024 * 1024

    # CSRF (Flask-WTF). Aplica a formularios y a peticiones POST/PUT/PATCH/DELETE de la API.
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None  # el token vive lo que dure la sesión

    # Bloqueo por intentos fallidos de inicio de sesión (lo aplica el hub; no se escribe en STOD)
    LOGIN_MAX_INTENTOS = int(_env("LOGIN_MAX_INTENTOS", "5"))
    LOGIN_BLOQUEO_MINUTOS = int(_env("LOGIN_BLOQUEO_MINUTOS", "15"))

    # Identidad: usuarios de STOD (ASP.NET Membership). Ver app/integraciones/stod.py.
    AUTH_PROVEEDOR = "stod"
    STOD_SERVER = _env("STOD_SERVER")
    STOD_DATABASE = _env("STOD_DATABASE", "STOD_SAPBONE")
    STOD_USERNAME = _env("STOD_USERNAME")
    STOD_PASSWORD = _env("STOD_PASSWORD")
    STOD_ODBC_DRIVER = _env("STOD_ODBC_DRIVER", "ODBC Driver 17 for SQL Server")
    STOD_TIMEOUT = int(_env("STOD_TIMEOUT", "10"))
    # Cada cuánto se vuelve a comprobar en STOD que un usuario con sesión abierta siga activo.
    STOD_REVALIDAR_MINUTOS = int(_env("STOD_REVALIDAR_MINUTOS", "15"))

    # Correo del hub (avisos de usuarios y permisos): SMTP del Exchange de Canella desde el buzón de
    # automatizaciones, como Expedientes y CODA Reports. Ver docs/NOTIFICACIONES.md.
    CORREO_PROVEEDOR = "smtp"
    CORREO_SMTP_SERVIDOR = _env("CORREO_SMTP_SERVIDOR")
    CORREO_SMTP_PUERTO = int(_env("CORREO_SMTP_PUERTO", "587"))
    CORREO_SMTP_TLS = _bool("CORREO_SMTP_TLS", True)
    CORREO_SMTP_USUARIO = _env("CORREO_SMTP_USUARIO", "")
    CORREO_SMTP_CONTRASENA = _env("CORREO_SMTP_CONTRASENA", "")
    CORREO_REMITENTE = _env("CORREO_REMITENTE", "ORBIT Canella <automatizacionescaja@canella.com.gt>")
    CORREO_INTENTOS = int(_env("CORREO_INTENTOS", "3"))
    # apagado (por defecto: no sale nada) | real | redirigir (todo a NOTIFICACIONES_REDIRIGIR_A).
    NOTIFICACIONES_MODO = _env("NOTIFICACIONES_MODO", "apagado")
    NOTIFICACIONES_REDIRIGIR_A = _env("NOTIFICACIONES_REDIRIGIR_A", "")
    NOTIFICACIONES_EN_SEGUNDO_PLANO = True
    # Dirección con que la gente entra al hub: el botón «Entrar a ORBIT» de los avisos.
    HUB_URL_PUBLICA = _env("HUB_URL_PUBLICA", "https://128.1.200.70:8443")

    # Ejecuciones: al arrancar, las que siguen "en_curso" tras estas horas se marcan "interrumpida".
    # Debe ser mayor que la duración de la tarea más larga.
    EJECUCIONES_INTERRUMPIDAS_HORAS = float(_env("EJECUCIONES_INTERRUMPIDAS_HORAS", "2"))
    # Candados de archivo de las ejecuciones en curso: si su proceso muere, la siguiente corrida del
    # mismo equipo lo nota al momento en vez de esperar las horas de arriba (app/core/candados.py).
    EJECUCIONES_CANDADOS_DIR = str(BASE_DIR / "instance" / "ejecuciones")
    # Días que se conservan las ejecuciones "sin_cambios" (corridas sin nada que procesar).
    EJECUCIONES_SIN_CAMBIOS_DIAS = float(_env("EJECUCIONES_SIN_CAMBIOS_DIAS", "7"))

    # Logs
    LOG_DIR = _env("LOG_DIR", str(BASE_DIR / "logs"))
    LOG_LEVEL = _env("LOG_LEVEL", "INFO")
    LOG_RETENCION_DIAS = int(_env("LOG_RETENCION_DIAS", "90"))
    LOG_CONSOLA = _bool("LOG_CONSOLA", True)
    LOG_ARCHIVO = _bool("LOG_ARCHIVO", True)

    # Módulos: None = descubrir automáticamente todos los paquetes en app/modulos.
    # También puede fijarse una lista separada por comas en AUTOMATE_MODULOS.
    MODULOS = _lista("AUTOMATE_MODULOS")


class DevelopmentConfig(Config):
    LOG_LEVEL = _env("LOG_LEVEL", "DEBUG")
    LOG_RETENCION_DIAS = int(_env("LOG_RETENCION_DIAS", "14"))


class TestingConfig(Config):
    TESTING = True
    SECRET_KEY = "clave-solo-para-pruebas"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    AUTH_PROVEEDOR = "simulado"
    CORREO_PROVEEDOR = "simulado"
    NOTIFICACIONES_MODO = "real"          # al enviador simulado: nada sale a la red
    NOTIFICACIONES_EN_SEGUNDO_PLANO = False
    WTF_CSRF_ENABLED = False
    LOG_CONSOLA = False
    LOG_LEVEL = "DEBUG"
    LOG_RETENCION_DIAS = 1
    EJECUCIONES_CANDADOS_DIR = str(Path(tempfile.gettempdir()) / "orbit_pruebas_candados")


class ProductionConfig(Config):
    SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", True)
    LOG_LEVEL = _env("LOG_LEVEL", "INFO")
    LOG_RETENCION_DIAS = int(_env("LOG_RETENCION_DIAS", "180"))


CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
