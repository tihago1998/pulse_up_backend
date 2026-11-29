"""Registro e inicio de sesión."""
from pulseup.core import roles as R
from pulseup.core.database import conexion
from pulseup.core.errors import Conflicto, NoAutenticado, SolicitudInvalida
from pulseup.core.security import (
    gastar_tiempo_de_verificacion,
    generar_token,
    hashear_password,
    password_correcta,
)
from pulseup.core.validacion import normalizar_email, validar_email, validar_nombre
from pulseup.modules.auth.politica_contrasena import validar_contrasena
from pulseup.modules.usuarios import repository as usuarios_repo
from pulseup.modules.usuarios.schemas import usuario_a_json


def registrar(nombre, email, password):
    if not nombre or not email or not password:
        raise SolicitudInvalida("Faltan campos requeridos")
    nombre = validar_nombre(nombre)
    email = validar_email(email)
    validar_contrasena(password, email)
    with conexion() as conn:
        if usuarios_repo.buscar_por_email(conn, email):
            raise Conflicto("El correo ya está registrado")
        # Todo usuario nuevo nace con el rol Usuario
        return usuarios_repo.crear(conn, nombre, email, hashear_password(password), R.ID_USUARIO)


def iniciar_sesion(email, password):
    # Sin política de contraseñas a propósito: las contraseñas anteriores siguen sirviendo
    if not isinstance(email, str) or not isinstance(password, str):
        # Mismo mensaje que unas credenciales malas (antes un número terminaba en 500)
        raise NoAutenticado("Correo o contraseña incorrectos")
    email = normalizar_email(email)
    with conexion() as conn:
        candidatos = usuarios_repo.buscar_por_email(conn, email) if email else []
        if not candidatos:
            # Correo inexistente: mismo costo que verificar una contraseña real
            gastar_tiempo_de_verificacion(password)
        # Si hay cuentas antiguas con el mismo correo en distintas mayúsculas, entra la primera
        # cuya contraseña coincida (así ninguna cuenta existente deja de poder entrar)
        usuario = next(
            (u for u in candidatos if password and password_correcta(u["password_hash"], password)), None
        )
        # Mismo mensaje si el correo no existe o la contraseña no coincide (por seguridad)
        if usuario is None:
            raise NoAutenticado("Correo o contraseña incorrectos")
        roles = usuarios_repo.roles_de_usuario(conn, usuario["id_usuario"])
    token = generar_token(usuario["id_usuario"], roles)
    return token, usuario_a_json(usuario, roles)
