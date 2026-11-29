"""Validaciones pequeñas que comparten varios módulos."""
import re
from datetime import datetime

from pulseup.core.errors import SolicitudInvalida


def fecha_valida(texto):
    """Acepta solo YYYY-MM-DD."""
    try:
        datetime.strptime(texto, "%Y-%m-%d")
        return True
    except (ValueError, TypeError):
        return False


def exigir_fecha(texto, mensaje="Fecha inválida, usa el formato YYYY-MM-DD"):
    if not fecha_valida(texto):
        raise SolicitudInvalida(mensaje)
    return texto


NOMBRE_MAX = 80
EMAIL_MIN = 5
EMAIL_MAX = 254
# Simple a propósito: algo@algo.algo, sin espacios ni una segunda @
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validar_nombre(valor):
    """Nombre de usuario: texto, sin espacios a los lados, 1 a 80 caracteres y no solo números."""
    if not isinstance(valor, str):
        raise SolicitudInvalida("El nombre debe ser un texto")
    nombre = valor.strip()
    if not 1 <= len(nombre) <= NOMBRE_MAX:
        raise SolicitudInvalida(f"El nombre debe tener entre 1 y {NOMBRE_MAX} caracteres")
    if all(c.isdigit() or c.isspace() for c in nombre):
        raise SolicitudInvalida("El nombre no puede ser solo números")
    return nombre


def normalizar_email(valor):
    """Forma canónica del correo: sin espacios a los lados y en minúsculas."""
    return valor.strip().lower()


def validar_email(valor):
    """Correo: texto, 5 a 254 caracteres y con forma algo@algo.algo. Lo devuelve normalizado
    (sin espacios a los lados y en minúsculas)."""
    if not isinstance(valor, str):
        raise SolicitudInvalida("El correo debe ser un texto")
    email = normalizar_email(valor)
    if not EMAIL_MIN <= len(email) <= EMAIL_MAX:
        raise SolicitudInvalida(f"El correo debe tener entre {EMAIL_MIN} y {EMAIL_MAX} caracteres")
    if not _EMAIL.match(email):
        raise SolicitudInvalida("El correo no es válido (ejemplo: nombre@correo.com)")
    return email


def cuerpo_json(request):
    """El JSON de la petición, o un diccionario vacío si no llegó, está mal formado o es null.

    Si llega JSON válido que no es un objeto (lista, texto, número...) responde 400: los
    servicios esperan un diccionario y antes eso terminaba en un 500.
    """
    datos = request.get_json(silent=True)
    if datos is None:
        return {}
    if not isinstance(datos, dict):
        raise SolicitudInvalida("El cuerpo debe ser un objeto JSON")
    return datos
