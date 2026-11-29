"""Cuerpo JSON que no es objeto, login con datos que no son texto y claims obligatorios del JWT."""
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from tests.helpers import PASSWORD, cabeceras, registrar, usuario_con_token

CLAVE = "clave-de-pruebas-de-al-menos-32-bytes!!"
MENSAJE_LOGIN = {"error": "Correo o contraseña incorrectos"}


# ---- Cuerpo JSON que no es un objeto -> 400 -----------------------------------------------------

@pytest.mark.parametrize("cuerpo", ['["a"]', '"hola"', "123", "true", "[]"])
@pytest.mark.parametrize("ruta", ["/api/auth/register", "/api/auth/login"])
def test_cuerpo_que_no_es_objeto_en_rutas_publicas(client, ruta, cuerpo):
    r = client.post(ruta, data=cuerpo, content_type="application/json")
    assert r.status_code == 400
    assert r.get_json() == {"error": "El cuerpo debe ser un objeto JSON"}


@pytest.mark.parametrize("metodo, ruta", [
    ("post", "/api/rutinas/"), ("put", "/api/plan/1"), ("put", "/api/auth/change-password"),
    ("put", "/api/users/profile"), ("put", "/api/perfil-fisico/"), ("post", "/api/plan/completar"),
])
def test_cuerpo_que_no_es_objeto_en_rutas_con_token(client, metodo, ruta):
    _, token = usuario_con_token(client)
    r = getattr(client, metodo)(ruta, headers=cabeceras(token), json=[1, 2])
    assert r.status_code == 400
    assert r.get_json() == {"error": "El cuerpo debe ser un objeto JSON"}


def test_json_mal_formado_o_null_se_trata_como_vacio(client):
    r = client.post("/api/auth/register", data="{no json", content_type="application/json")
    assert r.get_json() == {"error": "Faltan campos requeridos"}
    r = client.post("/api/auth/register", data="null", content_type="application/json")
    assert r.get_json() == {"error": "Faltan campos requeridos"}


# ---- Login con email o password que no son texto -> 401 -----------------------------------------

@pytest.mark.parametrize("email, password", [
    (5, PASSWORD), ("ana@test.com", 5), (["ana@test.com"], PASSWORD), ("ana@test.com", {"a": 1}),
    (True, PASSWORD), ("ana@test.com", None), (None, None),
])
def test_login_con_datos_que_no_son_texto(client, email, password):
    registrar(client)
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 401
    assert r.get_json() == MENSAJE_LOGIN


# ---- Claims obligatorios del JWT ------------------------------------------------------------------

def _token(**payload):
    return jwt.encode(payload, CLAVE, algorithm="HS256")


def _exp():
    return datetime.now(timezone.utc) + timedelta(hours=1)


@pytest.mark.parametrize("payload", [
    {"id_usuario": 1, "roles": ["Usuario"]},  # sin exp
    {"roles": ["Usuario"], "exp": None},  # sin id_usuario
    {"id_usuario": 1, "exp": None},  # sin roles
])
def test_token_sin_claims_obligatorios_es_invalido(client, payload):
    registrar(client)
    payload = {k: (_exp() if k == "exp" else v) for k, v in payload.items()}
    r = client.get("/api/users/profile", headers=cabeceras(_token(**payload)))
    assert r.status_code == 401
    assert r.get_json() == {"error": "Token inválido"}


def test_token_completo_sigue_funcionando(client):
    _, token = usuario_con_token(client)
    assert set(jwt.decode(token, CLAVE, algorithms=["HS256"])) == {"exp", "id_usuario", "roles"}
    assert client.get("/api/users/profile", headers=cabeceras(token)).status_code == 200
