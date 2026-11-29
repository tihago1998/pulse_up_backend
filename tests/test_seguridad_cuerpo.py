"""Límite de tamaño del cuerpo de las peticiones (MAX_CONTENT_LENGTH = 64 KB)."""
import config
from tests.helpers import cabeceras, usuario_con_token


def test_limite_configurado_en_64_kb(app):
    assert config.MAX_CUERPO_BYTES == 64 * 1024
    assert app.config["MAX_CONTENT_LENGTH"] == 64 * 1024


def test_login_con_cuerpo_mayor_a_64_kb_responde_413_en_json(client):
    cuerpo = '{"email": "' + "a" * (65 * 1024) + '", "password": "x"}'
    r = client.post("/api/auth/login", data=cuerpo, content_type="application/json")
    assert r.status_code == 413
    assert r.get_json() == {"error": "La petición es demasiado grande (máximo 64 KB)"}


def test_registro_con_cuerpo_enorme_responde_413(client):
    r = client.post("/api/auth/register", json={"nombre": "N" * (70 * 1024), "email": "a@b.co", "password": "x"})
    assert r.status_code == 413


def test_ruta_con_token_y_cuerpo_enorme_responde_413(client):
    _, token = usuario_con_token(client)
    r = client.post("/api/rutinas/", headers=cabeceras(token), json={"nombre": "R", "descripcion": "d" * (70 * 1024)})
    assert r.status_code == 413


def test_cuerpo_normal_sigue_funcionando(client):
    _, token = usuario_con_token(client)
    r = client.post("/api/rutinas/", headers=cabeceras(token), json={
        "nombre": "R", "descripcion": "d" * 1000,
        "ejercicios": [{"id_ejercicio": 1, "series": 3, "repeticiones": "10"}],
    })
    assert r.status_code == 201
