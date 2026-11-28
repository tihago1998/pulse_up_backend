"""CORS mínimo y explícito.

La app Android no es un navegador: no necesita CORS. Por defecto no se envía ninguna cabecera
(desde un navegador solo puede llamar el mismo origen). Si algún día hay un cliente web, se listan
sus orígenes en PULSEUP_CORS_ORIGINS (separados por coma, por ejemplo https://panel.ejemplo.com).
"*" permite cualquiera; no se recomienda.
"""
from flask import request

METODOS = "GET, POST, PUT, DELETE, OPTIONS"
CABECERAS = "Authorization, Content-Type"
MAX_AGE_SEG = "600"


def registrar_cors(app):
    permitidos = tuple(app.config.get("CORS_ORIGINS") or ())
    if not permitidos:
        return

    @app.after_request
    def _cabeceras_cors(respuesta):
        origen = (request.headers.get("Origin") or "").rstrip("/")
        if origen and ("*" in permitidos or origen in permitidos):
            respuesta.headers["Access-Control-Allow-Origin"] = "*" if "*" in permitidos else origen
            respuesta.headers["Access-Control-Allow-Methods"] = METODOS
            respuesta.headers["Access-Control-Allow-Headers"] = CABECERAS
            respuesta.headers["Access-Control-Max-Age"] = MAX_AGE_SEG
            respuesta.headers.add("Vary", "Origin")
        return respuesta
