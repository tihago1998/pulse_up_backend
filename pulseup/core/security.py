"""Contraseñas y tokens JWT."""
from datetime import datetime, timedelta, timezone

import jwt
from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash

HORAS_DE_VIDA_DEL_TOKEN = 24
# Un token sin alguno de estos datos se rechaza aunque la firma sea válida
CLAIMS_OBLIGATORIOS = ["exp", "id_usuario", "roles"]


# Hash fijo de una contraseña que nadie usa, con los mismos parámetros que generate_password_hash
# (scrypt n=32768, r=8, p=1). Cuando el correo no existe se verifica contra él para que el login
# tarde lo mismo que con un correo registrado y no se pueda saber por el tiempo si existe.
HASH_FICTICIO = (
    "scrypt:32768:8:1$JEMkPZ49fiWPOtQe$3a753846e0ac91a00374038bfd5a2e023cb98978574c6aded75f806aff9b09c"
    "ff6b12dfa88fe077b53f6476ccb7024f2cb83598e868120a0c1b47cb6992af29a"
)


def hashear_password(password):
    return generate_password_hash(password)


def password_correcta(password_hash, password):
    return check_password_hash(password_hash, password)


def gastar_tiempo_de_verificacion(password):
    """Hace el mismo trabajo que verificar una contraseña real; el resultado se descarta."""
    check_password_hash(HASH_FICTICIO, password or "")


def generar_token(id_usuario, roles):
    payload = {
        "id_usuario": id_usuario,
        "roles": roles,
        "exp": datetime.now(timezone.utc) + timedelta(hours=HORAS_DE_VIDA_DEL_TOKEN),
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def decodificar_token(token):
    return jwt.decode(
        token, current_app.config["SECRET_KEY"], algorithms=["HS256"], options={"require": CLAIMS_OBLIGATORIOS}
    )
