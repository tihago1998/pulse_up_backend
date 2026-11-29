"""Configuración centralizada del proyecto (variables de entorno).

Entornos (PULSEUP_ENV):
- development (por defecto): si falta PULSEUP_SECRET_KEY se usa una clave de desarrollo y se
  muestra una advertencia. La base relativa se abre desde la carpeta actual, como siempre.
- production: PULSEUP_SECRET_KEY es obligatoria (al menos 32 caracteres y distinta de los
  ejemplos); sin ella la app NO arranca. El modo debug queda siempre apagado y una ruta relativa
  de la base se resuelve desde la raíz del proyecto (el directorio de trabajo de un servidor WSGI
  no es fiable). wsgi.py pone este entorno por defecto.
"""
import logging
import os
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent

# Lee las variables del archivo .env de la raíz (si existe), sin pisar las del sistema
load_dotenv(RAIZ / ".env")

log = logging.getLogger("pulseup.config")

DESARROLLO = "development"
PRODUCCION = "production"
ENTORNOS = (DESARROLLO, PRODUCCION)

# Solo para desarrollo local: nunca se acepta en producción
CLAVE_DE_DESARROLLO = "clave-solo-para-desarrollo-local-no-usar-en-produccion"
# Claves de ejemplo que tampoco valen en producción (.env.example)
CLAVES_DE_EJEMPLO = (CLAVE_DE_DESARROLLO, "cambia-esto-por-una-clave-larga-y-aleatoria")
LARGO_MINIMO_CLAVE = 32

DB_POR_DEFECTO = "pulseup.db"
# Tamaño máximo del cuerpo de una petición (la API solo recibe JSON pequeño). Más -> 413
MAX_CUERPO_BYTES = 64 * 1024
_VERDADERO = ("1", "true", "yes", "si", "sí", "on")


def entorno():
    valor = os.environ.get("PULSEUP_ENV", DESARROLLO).strip().lower()
    if valor not in ENTORNOS:
        raise RuntimeError(f"PULSEUP_ENV no válido: {valor!r}. Usa: {', '.join(ENTORNOS)}")
    return valor


def activado(valor):
    """"1", "true", "yes", "si" u "on" (sin distinguir mayúsculas) -> True; lo demás -> False."""
    return str(valor or "").strip().lower() in _VERDADERO


def ruta_bd(nombre_entorno=None):
    """Archivo de la base SQLite: PULSEUP_DB_PATH, si no PULSEUP_DB_NAME (nombre anterior), si no
    pulseup.db. En producción una ruta relativa se toma desde la raíz del proyecto."""
    ruta = os.environ.get("PULSEUP_DB_PATH") or os.environ.get("PULSEUP_DB_NAME") or DB_POR_DEFECTO
    if (nombre_entorno or entorno()) == PRODUCCION and not os.path.isabs(ruta):
        return str(RAIZ / ruta)
    return ruta


def origenes_cors():
    """Orígenes web permitidos (PULSEUP_CORS_ORIGINS, separados por coma). Vacío = sin CORS."""
    texto = os.environ.get("PULSEUP_CORS_ORIGINS", "")
    return tuple(o.strip().rstrip("/") for o in texto.split(",") if o.strip())


def _clave_secreta(config):
    clave = config["SECRET_KEY"]
    if config["ENV"] == PRODUCCION:
        if not clave:
            raise RuntimeError(
                "Falta la variable PULSEUP_SECRET_KEY: en producción es obligatoria. "
                'Genera una con: python -c "import secrets; print(secrets.token_hex(32))"'
            )
        if clave in CLAVES_DE_EJEMPLO or len(clave) < LARGO_MINIMO_CLAVE:
            raise RuntimeError(
                f"PULSEUP_SECRET_KEY no sirve para producción: debe tener al menos {LARGO_MINIMO_CLAVE} "
                "caracteres y no ser una clave de ejemplo."
            )
        return clave
    if not clave:
        log.warning(
            "PULSEUP_SECRET_KEY no está definida: se usa una clave de DESARROLLO. "
            "No despliegues así (en producción la app no arranca sin clave)."
        )
        return CLAVE_DE_DESARROLLO
    return clave


def cargar_config(overrides=None):
    """Arma la configuración desde el entorno. `overrides` sirve para las pruebas."""
    nombre_entorno = entorno()
    config = {
        "ENV": nombre_entorno,
        "SECRET_KEY": os.environ.get("PULSEUP_SECRET_KEY"),
        "DB_NAME": ruta_bd(nombre_entorno),
        "HOST": os.environ.get("PULSEUP_HOST", "0.0.0.0"),
        "PORT": int(os.environ.get("PULSEUP_PORT", 5050)),
        # Apagado salvo PULSEUP_DEBUG=1 (también acepta true/yes/si/on)
        "DEBUG": activado(os.environ.get("PULSEUP_DEBUG")),
        "CORS_ORIGINS": origenes_cors(),
        "MAX_CONTENT_LENGTH": MAX_CUERPO_BYTES,
        # Zona horaria con la que se decide qué día es "hoy" (plan semanal y calendario)
        "TZ": os.environ.get("PULSEUP_TZ", "America/Bogota"),
        # Descanso mínimo entre dos días que trabajan el mismo grupo muscular
        "DESCANSO_MUSCULAR_HORAS": int(os.environ.get("PULSEUP_DESCANSO_MUSCULAR_HORAS", 48)),
    }
    config.update(overrides or {})
    config["SECRET_KEY"] = _clave_secreta(config)
    if config["ENV"] == PRODUCCION and config["DEBUG"]:
        log.warning("PULSEUP_DEBUG se ignora en producción: el modo debug queda apagado.")
        config["DEBUG"] = False
    try:
        ZoneInfo(config["TZ"])
    except (ZoneInfoNotFoundError, ValueError):
        raise RuntimeError(
            f"Zona horaria no válida en PULSEUP_TZ: {config['TZ']!r} (ejemplo: America/Bogota)"
        )
    if config["DESCANSO_MUSCULAR_HORAS"] < 0:
        raise RuntimeError("PULSEUP_DESCANSO_MUSCULAR_HORAS no puede ser negativo")
    return config
