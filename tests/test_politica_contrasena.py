"""Política de contraseñas seguras: la función de validación y su uso en registro, cambio de
contraseña y login (que NO la aplica)."""
import sqlite3

import pytest

from pulseup.core.errors import SolicitudInvalida
from pulseup.core.security import hashear_password
from pulseup.modules.auth import politica_contrasena as P
from tests.helpers import PASSWORD, PASSWORD_NUEVA, cabeceras, iniciar_sesion, registrar, usuario_con_token

FUERTE = "Abcdef1!"  # 8 caracteres, cumple todo


def fallas(password, email=None):
    return P.reglas_incumplidas(password, email)


# ---- Cada regla por separado ------------------------------------------------------------------

def test_clave_fuerte_no_incumple_nada():
    assert fallas(FUERTE) == []
    assert fallas(PASSWORD, "ana@test.com") == []
    P.validar_contrasena(FUERTE)  # no lanza


@pytest.mark.parametrize("password, regla", [
    ("abcdef1!", P.SIN_MAYUSCULA),
    ("ABCDEF1!", P.SIN_MINUSCULA),
    ("Abcdefg!", P.SIN_NUMERO),
    ("Abcdefg1", P.SIN_ESPECIAL),
    ("Abc def1!", P.CON_ESPACIOS),
    ("Abc1!", P.LARGO_CORTO),
])
def test_cada_regla_por_separado(password, regla):
    assert fallas(password) == [regla]


# ---- Límites de largo --------------------------------------------------------------------------

def _de_largo(n):
    return ("Aa1!" + "x" * n)[:n]


@pytest.mark.parametrize("largo, esperado", [
    (7, [P.LARGO_CORTO]),
    (8, []),
    (64, []),
    (65, [P.LARGO_EXCEDIDO]),
])
def test_limites_de_largo(largo, esperado):
    password = _de_largo(largo)
    assert len(password) == largo
    assert fallas(password) == esperado


def test_largo_se_cuenta_en_caracteres_no_en_bytes():
    password = "Ñandú1!" + "é" * 57  # 64 caracteres, más de 64 bytes en UTF-8
    assert len(password) == 64 and len(password.encode()) > 64
    assert fallas(password) == []


# ---- Espacios ----------------------------------------------------------------------------------

@pytest.mark.parametrize("espacio", [" ", "\t", "\n", " "])
def test_ningun_tipo_de_espacio(espacio):
    assert fallas(f"Abcd{espacio}ef1!") == [P.CON_ESPACIOS]


def test_espacio_no_cuenta_como_caracter_especial():
    assert fallas("Abcd ef12") == [P.SIN_ESPECIAL, P.CON_ESPACIOS]


def test_espacios_al_inicio_o_al_final():
    assert P.CON_ESPACIOS in fallas(" Abcdef1!")
    assert P.CON_ESPACIOS in fallas("Abcdef1! ")


# ---- Parte local del correo --------------------------------------------------------------------

def test_no_puede_contener_la_parte_local_del_correo():
    assert fallas("Juanito1!", "juanito@correo.com") == [P.CONTIENE_CORREO]


def test_correo_contenido_ignora_mayusculas():
    assert fallas("xxJUANITO1!", "Juanito@Correo.com") == [P.CONTIENE_CORREO]


def test_parte_local_de_4_caracteres_si_cuenta():
    assert fallas("Luis2024!", "luis@test.com") == [P.CONTIENE_CORREO]


def test_parte_local_de_3_caracteres_no_cuenta():
    assert fallas("Ana2024!x", "ana@test.com") == []


def test_parte_local_parcial_no_cuenta():
    assert fallas("Juan2024!", "juanito@correo.com") == []


@pytest.mark.parametrize("email", [None, "", "sin-arroba", 123])
def test_sin_correo_valido_no_se_revisa(email):
    assert fallas("Juanito1!", email) == []


# ---- Caracteres especiales variados ------------------------------------------------------------

@pytest.mark.parametrize("especial", list("!@#$%&*?.,-_/\\()[]{}<>=+~^'\";:|`") + ["€", "¿", "¡", "°", "😀"])
def test_caracteres_especiales_variados(especial):
    assert fallas(f"Abcdef1{especial}") == []


# ---- Unicode -------------------------------------------------------------------------------------

def test_letras_con_tilde_y_enie_cuentan_como_letras():
    assert fallas("ÑANDÚñandú1!") == []
    assert fallas("ñandúúú1!") == [P.SIN_MAYUSCULA]
    assert fallas("ÑANDÚÚÚ1!") == [P.SIN_MINUSCULA]


def test_letras_con_tilde_no_son_caracteres_especiales():
    assert fallas("Ábcdéfí1") == [P.SIN_ESPECIAL]


def test_correo_con_tilde():
    assert fallas("Xxmaría2024!", "maría@correo.com") == [P.CONTIENE_CORREO]


# ---- Mensaje y error -----------------------------------------------------------------------------

def test_mensaje_del_ejemplo():
    assert P.mensaje([P.LARGO_CORTO, P.SIN_MAYUSCULA, P.SIN_ESPECIAL]) == (
        "La contraseña debe tener al menos 8 caracteres, una mayúscula y un carácter especial"
    )


def test_mensaje_con_una_sola_regla():
    assert P.mensaje([P.SIN_NUMERO]) == "La contraseña debe tener un número"
    assert P.mensaje([P.CON_ESPACIOS]) == "La contraseña no debe contener espacios"


def test_mensaje_lista_todas_las_reglas():
    todas = fallas("juan pe", "juanpe@x.com")  # corta, sin mayúscula, número ni especial, con espacio
    assert todas == [P.LARGO_CORTO, P.SIN_MAYUSCULA, P.SIN_NUMERO, P.SIN_ESPECIAL, P.CON_ESPACIOS]
    assert P.mensaje(todas) == (
        "La contraseña debe tener al menos 8 caracteres, una mayúscula, un número y un carácter "
        "especial, y no debe contener espacios"
    )
    con_correo = [P.SIN_NUMERO, P.CON_ESPACIOS, P.CONTIENE_CORREO]
    assert P.mensaje(con_correo) == (
        "La contraseña debe tener un número y no debe contener espacios ni la parte de tu correo "
        "antes de la @"
    )


def test_validar_lanza_400_con_reglas_incumplidas():
    with pytest.raises(SolicitudInvalida) as exc:
        P.validar_contrasena("abc")
    assert exc.value.status == 400
    assert exc.value.extra == {"reglas_incumplidas": [P.LARGO_CORTO, P.SIN_MAYUSCULA, P.SIN_NUMERO, P.SIN_ESPECIAL]}


@pytest.mark.parametrize("valor", [12345678, ["Abcdef1!"], True])
def test_validar_rechaza_lo_que_no_es_texto(valor):
    with pytest.raises(SolicitudInvalida, match="texto"):
        P.validar_contrasena(valor)


# ---- Integración: registro ----------------------------------------------------------------------

def test_registro_con_clave_debil_se_rechaza(client):
    r = registrar(client, password="abc123")
    assert r.status_code == 400
    assert r.get_json() == {
        "error": "La contraseña debe tener al menos 8 caracteres, una mayúscula y un carácter especial",
        "reglas_incumplidas": ["largo_minimo", "mayuscula", "caracter_especial"],
    }
    assert iniciar_sesion(client, password="abc123").status_code == 401  # no se creó


def test_registro_con_clave_que_contiene_el_correo(client):
    r = registrar(client, email="carolina@test.com", password="Carolina.2024")
    assert r.status_code == 400
    assert r.get_json()["reglas_incumplidas"] == ["contiene_correo"]


def test_registro_con_clave_fuerte_se_acepta(client):
    assert registrar(client, password="Fuerte#2024").status_code == 201
    assert iniciar_sesion(client, password="Fuerte#2024").status_code == 200


def test_registro_con_clave_que_no_es_texto(client):
    r = client.post("/api/auth/register", json={"nombre": "Ana", "email": "ana@test.com", "password": 12345678})
    assert r.status_code == 400
    assert r.get_json()["error"] == "La contraseña debe ser un texto"


def test_registro_sin_campos_sigue_igual(client):
    r = client.post("/api/auth/register", json={"nombre": "Ana", "email": "ana@test.com"})
    assert r.get_json() == {"error": "Faltan campos requeridos"}


# ---- Integración: cambio de contraseña ----------------------------------------------------------

def _cambiar(client, token, actual, nueva):
    return client.put("/api/auth/change-password", headers=cabeceras(token),
                      json={"current_password": actual, "new_password": nueva})


def test_cambio_con_clave_nueva_debil_se_rechaza(client):
    _, token = usuario_con_token(client)
    r = _cambiar(client, token, PASSWORD, "debil")
    assert r.status_code == 400
    cuerpo = r.get_json()
    assert cuerpo["reglas_incumplidas"] == ["largo_minimo", "mayuscula", "numero", "caracter_especial"]
    assert cuerpo["error"].startswith("La contraseña debe tener al menos 8 caracteres")
    assert iniciar_sesion(client, password=PASSWORD).status_code == 200  # no cambió


def test_cambio_con_clave_nueva_que_contiene_el_correo(client):
    _, token = usuario_con_token(client, email="carolina@test.com")
    r = _cambiar(client, token, PASSWORD, "xCAROLINA.1")
    assert r.status_code == 400
    assert r.get_json()["reglas_incumplidas"] == ["contiene_correo"]


def test_cambio_con_clave_nueva_fuerte_se_acepta(client):
    _, token = usuario_con_token(client)
    assert _cambiar(client, token, PASSWORD, PASSWORD_NUEVA).status_code == 200
    assert iniciar_sesion(client, password=PASSWORD_NUEVA).status_code == 200


def test_cambio_con_actual_incorrecta_responde_eso_antes_que_la_politica(client):
    _, token = usuario_con_token(client)
    r = _cambiar(client, token, "mala", "debil")
    assert r.get_json() == {"error": "La contraseña actual es incorrecta"}


# ---- Usuarios con contraseñas anteriores a la política -------------------------------------------

def _usuario_con_clave_vieja(db_path, client, email="viejo@test.com", clave="clave123"):
    """Crea el usuario y luego le pone una contraseña débil directo en la base, como las que ya
    existían antes de la política."""
    id_usuario = registrar(client, "Viejo", email).get_json()["id_usuario"]
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE usuario SET password_hash = ? WHERE id_usuario = ?", (hashear_password(clave), id_usuario))
    conn.commit()
    conn.close()
    return id_usuario


def test_login_con_clave_vieja_debil_sigue_funcionando(client, db_path):
    _usuario_con_clave_vieja(db_path, client)
    r = iniciar_sesion(client, email="viejo@test.com", password="clave123")
    assert r.status_code == 200
    assert r.get_json()["token"]


def test_usuario_con_clave_vieja_puede_cambiarla_por_una_fuerte(client, db_path):
    _usuario_con_clave_vieja(db_path, client)
    token = iniciar_sesion(client, email="viejo@test.com", password="clave123").get_json()["token"]
    assert _cambiar(client, token, "clave123", "otra").status_code == 400  # la nueva sí se valida
    assert _cambiar(client, token, "clave123", PASSWORD_NUEVA).status_code == 200
    assert iniciar_sesion(client, email="viejo@test.com", password=PASSWORD_NUEVA).status_code == 200
