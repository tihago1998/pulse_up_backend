"""Límite de intentos de login y de registro, por correo normalizado (capa service).

Login: 5 fallos en 10 minutos bloquean ese correo 5 minutos (429), contados desde el último
fallo. Durante el bloqueo no se verifica la contraseña (ni siquiera la correcta) y los intentos
no alargan el bloqueo. Un login correcto borra los fallos. Pasado el bloqueo, si los fallos
siguen dentro de la ventana de 10 minutos, un nuevo fallo vuelve a bloquear otros 5 minutos.
Cuenta igual un correo que no existe, para no revelar cuáles están registrados.

Registro: 10 intentos por hora por correo. No se usa la IP: detrás del proxy de PythonAnywhere
no es fiable.

Se guarda en la base (intento_acceso) para que funcione con varios procesos del servidor. La
hora sale de tiempo.ahora(), así las pruebas pueden fijarla.
"""
from pulseup.core import tiempo
from pulseup.modules.auth import repository as repo

LOGIN = "login"
REGISTRO = "registro"

MAX_FALLOS_LOGIN = 5
VENTANA_LOGIN_SEG = 10 * 60
BLOQUEO_LOGIN_SEG = 5 * 60

MAX_REGISTROS = 10
VENTANA_REGISTRO_SEG = 60 * 60

CONSERVAR_SEG = 24 * 60 * 60

MENSAJE = "Demasiados intentos. Espera unos minutos e inténtalo de nuevo."


def _ahora():
    return tiempo.ahora().timestamp()


def _anotar(conn, tipo, clave):
    momento = _ahora()
    repo.anotar(conn, tipo, clave, momento)
    repo.purgar_antes(conn, momento - CONSERVAR_SEG)


def login_bloqueado(conn, email):
    ahora = _ahora()
    if repo.contar_desde(conn, LOGIN, email, ahora - VENTANA_LOGIN_SEG) < MAX_FALLOS_LOGIN:
        return False
    return repo.ultimo(conn, LOGIN, email) > ahora - BLOQUEO_LOGIN_SEG


def anotar_fallo_login(conn, email):
    _anotar(conn, LOGIN, email)


def reiniciar_login(conn, email):
    repo.borrar(conn, LOGIN, email)


def registro_excedido(conn, email):
    return repo.contar_desde(conn, REGISTRO, email, _ahora() - VENTANA_REGISTRO_SEG) >= MAX_REGISTROS


def anotar_registro(conn, email):
    _anotar(conn, REGISTRO, email)
