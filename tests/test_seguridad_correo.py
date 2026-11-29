"""El correo no distingue mayúsculas: se guarda normalizado y se compara en minúsculas, también
con cuentas antiguas guardadas con mayúsculas."""
import sqlite3

import pytest

from pulseup.core.security import hashear_password
from tests.helpers import PASSWORD, cabeceras, iniciar_sesion, registrar, usuario_con_token

CLAVE_VIEJA = "clave123"


def _cuenta_antigua(db_path, email, clave=CLAVE_VIEJA, nombre="Antigua"):
    """Como las que se crearon antes de normalizar: el correo se guarda tal cual."""
    conn = sqlite3.connect(db_path)
    cur = conn.execute("INSERT INTO usuario (nombre, email, password_hash) VALUES (?, ?, ?)",
                       (nombre, email, hashear_password(clave)))
    conn.execute("INSERT INTO usuario_rol (id_usuario, id_rol) VALUES (?, 2)", (cur.lastrowid,))
    conn.commit()
    conn.close()
    return cur.lastrowid


def _correo_guardado(db_path, id_usuario):
    conn = sqlite3.connect(db_path)
    email = conn.execute("SELECT email FROM usuario WHERE id_usuario = ?", (id_usuario,)).fetchone()[0]
    conn.close()
    return email


def test_registro_guarda_el_correo_en_minusculas(client, db_path):
    id_usuario = registrar(client, email="  Ana.Maria@Test.COM ").get_json()["id_usuario"]
    assert _correo_guardado(db_path, id_usuario) == "ana.maria@test.com"


@pytest.mark.parametrize("variante", ["ANA@TEST.COM", "Ana@Test.Com", "  ana@test.com  "])
def test_login_con_cualquier_mayuscula(client, variante):
    registrar(client)
    r = iniciar_sesion(client, email=variante)
    assert r.status_code == 200
    assert r.get_json()["usuario"]["email"] == "ana@test.com"


def test_registro_duplicado_con_otras_mayusculas_responde_409(client):
    registrar(client)
    r = registrar(client, nombre="Otra", email="ANA@test.com")
    assert r.status_code == 409
    assert r.get_json() == {"error": "El correo ya está registrado"}


def test_editar_perfil_con_correo_de_otro_en_mayusculas_responde_409(client):
    registrar(client)
    _, token = usuario_con_token(client, "Luis", "luis@test.com")
    r = client.put("/api/users/profile", headers=cabeceras(token), json={"nombre": "Luis", "email": "ANA@TEST.COM"})
    assert r.status_code == 409
    assert r.get_json() == {"error": "Ese correo ya está en uso"}


def test_editar_perfil_guarda_en_minusculas_y_permite_su_propio_correo(client, db_path):
    id_usuario, token = usuario_con_token(client)
    r = client.put("/api/users/profile", headers=cabeceras(token), json={"nombre": "Ana", "email": "ANA@TEST.COM"})
    assert r.status_code == 200
    assert _correo_guardado(db_path, id_usuario) == "ana@test.com"


# ---- Cuentas antiguas guardadas con mayúsculas ----------------------------------------------------

@pytest.mark.parametrize("como_escribe", ["Pedro@Test.com", "pedro@test.com", "PEDRO@TEST.COM"])
def test_cuenta_antigua_con_mayusculas_sigue_entrando(client, db_path, como_escribe):
    _cuenta_antigua(db_path, "Pedro@Test.com")
    r = iniciar_sesion(client, email=como_escribe, password=CLAVE_VIEJA)
    assert r.status_code == 200
    assert r.get_json()["usuario"]["email"] == "Pedro@Test.com"  # no se modifica lo guardado


def test_cuenta_antigua_con_tilde_mayuscula(client, db_path):
    # lower() de SQLite no convierte "É"; la comparación usa las reglas de Python
    _cuenta_antigua(db_path, "JOSÉ@TEST.COM")
    assert iniciar_sesion(client, email="josé@test.com", password=CLAVE_VIEJA).status_code == 200
    assert iniciar_sesion(client, email="JOSÉ@TEST.COM", password=CLAVE_VIEJA).status_code == 200
    assert registrar(client, nombre="Otro", email="José@Test.com").status_code == 409


def test_cuenta_antigua_bloquea_registro_con_otras_mayusculas(client, db_path):
    _cuenta_antigua(db_path, "Pedro@Test.com")
    assert registrar(client, nombre="Otro", email="pedro@test.com").status_code == 409


def test_duplicados_antiguos_ambos_siguen_entrando_con_su_clave(client, db_path):
    id_1 = _cuenta_antigua(db_path, "Rosa@Test.com", "clave-de-la-1", "Rosa 1")
    id_2 = _cuenta_antigua(db_path, "rosa@test.com", "clave-de-la-2", "Rosa 2")
    r1 = iniciar_sesion(client, email="rosa@test.com", password="clave-de-la-1")
    r2 = iniciar_sesion(client, email="ROSA@TEST.COM", password="clave-de-la-2")
    assert r1.get_json()["usuario"]["id_usuario"] == id_1
    assert r2.get_json()["usuario"]["id_usuario"] == id_2
    assert iniciar_sesion(client, email="rosa@test.com", password="otra").status_code == 401


def test_login_con_clave_correcta_y_correo_inexistente(client):
    registrar(client)
    assert iniciar_sesion(client, email="nadie@test.com", password=PASSWORD).status_code == 401
