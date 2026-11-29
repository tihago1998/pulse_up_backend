"""Cabeceras de seguridad en las respuestas."""
import pytest

from tests.helpers import cabeceras, usuario_con_token


@pytest.mark.parametrize("metodo, ruta, codigo", [
    ("get", "/api/users/profile", 401), ("post", "/api/auth/login", 401), ("get", "/no/existe", 404),
])
def test_nosniff_y_referrer_en_todas_las_respuestas(client, metodo, ruta, codigo):
    r = getattr(client, metodo)(ruta, json={})
    assert r.status_code == codigo
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["Referrer-Policy"] == "no-referrer"


def test_no_store_en_rutas_api(client):
    _, token = usuario_con_token(client)
    r = client.get("/api/users/profile", headers=cabeceras(token))
    assert r.headers["Cache-Control"] == "no-store"
    assert client.post("/api/auth/login", json={}).headers["Cache-Control"] == "no-store"


def test_sin_no_store_fuera_de_api(client):
    assert "no-store" not in client.get("/no/existe").headers.get("Cache-Control", "")


def test_sin_hsts_por_http(client):
    assert "Strict-Transport-Security" not in client.post("/api/auth/login", json={}).headers


def test_hsts_si_llega_por_https(client):
    r = client.post("/api/auth/login", json={}, base_url="https://localhost")
    assert r.headers["Strict-Transport-Security"] == "max-age=31536000"


@pytest.mark.parametrize("valor", ["https", "HTTPS", "https, http"])
def test_hsts_detras_del_proxy_con_x_forwarded_proto(client, valor):
    r = client.post("/api/auth/login", json={}, headers={"X-Forwarded-Proto": valor})
    assert r.headers["Strict-Transport-Security"] == "max-age=31536000"


def test_sin_hsts_con_x_forwarded_proto_http(client):
    r = client.post("/api/auth/login", json={}, headers={"X-Forwarded-Proto": "http"})
    assert "Strict-Transport-Security" not in r.headers
