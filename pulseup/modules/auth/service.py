"""Registro e inicio de sesión."""
from pulseup.core import roles as R
from pulseup.core.database import conexion
from pulseup.core.errors import Conflicto, DemasiadosIntentos, NoAutenticado, SolicitudInvalida
from pulseup.core.security import (
    gastar_tiempo_de_verificacion,
    generar_token,
    hashear_password,
    password_correcta,
)
from pulseup.core.validacion import normalizar_email, validar_email, validar_nombre
from pulseup.modules.auth import limite_intentos as limite
from pulseup.modules.auth.politica_contrasena import validar_contrasena
from pulseup.modules.usuarios import repository as usuarios_repo
from pulseup.modules.usuarios.schemas import usuario_a_json

CREDENCIALES_INCORRECTAS = "Correo o contraseña incorrectos"


def registrar(nombre, email, password):
    if not nombre or not email or not password:
        raise SolicitudInvalida("Faltan campos requeridos")
    nombre = validar_nombre(nombre)
    email = validar_email(email)
    # El intento se anota en su propia transacción: si luego falla la política o el correo ya
    # existe, sigue contando (un error dentro de `conexion()` desharía la anotación)
    with conexion() as conn:
        excedido = limite.registro_excedido(conn, email)
        if not excedido:
            limite.anotar_registro(conn, email)
    if excedido:
        raise DemasiadosIntentos(limite.MENSAJE)
    validar_contrasena(password, email)
    with conexion() as conn:
        if usuarios_repo.buscar_por_email(conn, email):
            raise Conflicto("El correo ya está registrado")
        # Todo usuario nuevo nace con el rol Usuario
        return usuarios_repo.crear(conn, nombre, email, hashear_password(password), R.ID_USUARIO)


def _verificar(conn, email, password):
    """El usuario cuyo correo y contraseña coinciden, o None."""
    candidatos = usuarios_repo.buscar_por_email(conn, email) if email else []
    if not candidatos:
        # Correo inexistente: mismo costo que verificar una contraseña real
        gastar_tiempo_de_verificacion(password)
    # Si hay cuentas antiguas con el mismo correo en distintas mayúsculas, entra la primera
    # cuya contraseña coincida (así ninguna cuenta existente deja de poder entrar)
    return next((u for u in candidatos if password and password_correcta(u["password_hash"], password)), None)


def iniciar_sesion(email, password):
    # Sin política de contraseñas a propósito: las contraseñas anteriores siguen sirviendo
    if not isinstance(email, str) or not isinstance(password, str):
        # Mismo mensaje que unas credenciales malas (antes un número terminaba en 500)
        raise NoAutenticado(CREDENCIALES_INCORRECTAS)
    email = normalizar_email(email)
    usuario = roles = None
    # Los errores se lanzan FUERA del `with` para que el fallo anotado quede guardado
    with conexion() as conn:
        bloqueado = bool(email) and limite.login_bloqueado(conn, email)
        if not bloqueado:
            usuario = _verificar(conn, email, password)
            if usuario is None:
                if email:
                    limite.anotar_fallo_login(conn, email)  # cuenta aunque el correo no exista
            else:
                limite.reiniciar_login(conn, email)
                roles = usuarios_repo.roles_de_usuario(conn, usuario["id_usuario"])
    if bloqueado:
        raise DemasiadosIntentos(limite.MENSAJE)
    # Mismo mensaje si el correo no existe o la contraseña no coincide (por seguridad)
    if usuario is None:
        raise NoAutenticado(CREDENCIALES_INCORRECTAS)
    token = generar_token(usuario["id_usuario"], roles)
    return token, usuario_a_json(usuario, roles)
