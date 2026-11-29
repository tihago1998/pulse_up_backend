"""Cabeceras de seguridad que se añaden a todas las respuestas.

- X-Content-Type-Options: nosniff -> el navegador no "adivina" el tipo de contenido.
- Referrer-Policy: no-referrer -> no se envía la URL de origen a otros sitios.
- Cache-Control: no-store en /api -> respuestas con token o datos personales no quedan en
  cachés intermedias ni del dispositivo. Las fotos de /static conservan su caché normal.
- Strict-Transport-Security solo si la petición llegó por https (directo o detrás del proxy de
  PythonAnywhere, que lo indica con X-Forwarded-Proto). Por http el navegador lo ignoraría.
"""
from flask import request

HSTS = "max-age=31536000"


def llego_por_https():
    return request.is_secure or request.headers.get("X-Forwarded-Proto", "").split(",")[0].strip().lower() == "https"


def registrar_cabeceras_seguridad(app):
    @app.after_request
    def _cabeceras(respuesta):
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["Referrer-Policy"] = "no-referrer"
        if request.path.startswith("/api"):
            respuesta.headers["Cache-Control"] = "no-store"
        if llego_por_https():
            respuesta.headers["Strict-Transport-Security"] = HSTS
        return respuesta
