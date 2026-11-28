"""Entrada WSGI para producción (PythonAnywhere u otro servidor WSGI).

Expone `application` y NO ejecuta app.run(). Pone PULSEUP_ENV=production si no viene definido,
así la app exige PULSEUP_SECRET_KEY y apaga el modo debug. Las variables se leen del entorno o del
archivo .env de la raíz del proyecto. Al importarse se aplican el esquema y las semillas
(idempotente).

En PythonAnywhere el archivo WSGI de la web app solo tiene que hacer:

    import sys
    sys.path.insert(0, "/home/<usuario>/pulseup-backend")
    from wsgi import application
"""
import os
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

os.environ.setdefault("PULSEUP_ENV", "production")

from pulseup import create_app  # noqa: E402  (después de ajustar sys.path y el entorno)

application = create_app()
