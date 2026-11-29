"""Validaciones pequeñas que comparten varios módulos."""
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
