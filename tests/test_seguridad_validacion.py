"""Validación de nombre y correo en registro y edición de perfil."""
import pytest

from pulseup.core import validacion as V
from pulseup.core.errors import SolicitudInvalida
from tests.helpers import PASSWORD, cabeceras, iniciar_sesion, usuario_con_token


# ---- Helper ------------------------------------------------------------------------------------

@pytest.mark.parametrize("valor, esperado", [
    ("Ana", "Ana"), ("  Ana María  ", "Ana María"), ("A", "A"), ("N" * 80, "N" * 80),
    ("Ana 2", "Ana 2"), ("R2D2", "R2D2"), ("Ñandú", "Ñandú"),
])
def test_nombres_validos(valor, esperado):
    assert V.validar_nombre(valor) == esperado


@pytest.mark.parametrize("valor, mensaje", [
    (123, "El nombre debe ser un texto"), (None, "El nombre debe ser un texto"), (["Ana"], "El nombre debe ser un texto"),
    ("", "entre 1 y 80"), ("   ", "entre 1 y 80"), ("N" * 81, "entre 1 y 80"),
    ("12345", "solo números"), ("12 34", "solo números"),
])
def test_nombres_invalidos(valor, mensaje):
    with pytest.raises(SolicitudInvalida, match=mensaje):
        V.validar_nombre(valor)


@pytest.mark.parametrize("valor, esperado", [
    ("ana@test.com", "ana@test.com"), ("  ana@test.com ", "ana@test.com"), ("a@b.co", "a@b.co"),
    ("ana.maria+gym@correo.com.co", "ana.maria+gym@correo.com.co"),
    ("x" * 240 + "@correo.com", "x" * 240 + "@correo.com"),  # 251 caracteres
])
def test_correos_validos(valor, esperado):
    assert V.validar_email(valor) == esperado


@pytest.mark.parametrize("valor, mensaje", [
    (12345, "El correo debe ser un texto"), (None, "El correo debe ser un texto"),
    ("a@b.", "entre 5 y 254"), ("x" * 250 + "@correo.com", "entre 5 y 254"),
    ("no-es-correo", "no es válido"), ("ana@test", "no es válido"), ("ana @test.com", "no es válido"),
    ("ana@@test.com", "no es válido"), ("@test.com", "no es válido"), ("ana@.com", "no es válido"),
])
def test_correos_invalidos(valor, mensaje):
    with pytest.raises(SolicitudInvalida, match=mensaje):
        V.validar_email(valor)


# ---- Registro ----------------------------------------------------------------------------------

def _registro(client, nombre, email, password=PASSWORD):
    return client.post("/api/auth/register", json={"nombre": nombre, "email": email, "password": password})


@pytest.mark.parametrize("nombre, email, error", [
    (123, "num@test.com", "El nombre debe ser un texto"),
    ("Ana", 12345, "El correo debe ser un texto"),
    ("Ana", "no-es-correo", "El correo no es válido (ejemplo: nombre@correo.com)"),
    ("   ", "esp@test.com", "El nombre debe tener entre 1 y 80 caracteres"),
    ("N" * 81, "largo@test.com", "El nombre debe tener entre 1 y 80 caracteres"),
    ("2024", "num@test.com", "El nombre no puede ser solo números"),
])
def test_registro_rechaza_nombre_o_correo_invalidos(client, nombre, email, error):
    r = _registro(client, nombre, email)
    assert r.status_code == 400
    assert r.get_json() == {"error": error}


def test_registro_guarda_nombre_y_correo_sin_espacios(client):
    assert _registro(client, "  Ana  ", "  ana@test.com  ").status_code == 201
    usuario = iniciar_sesion(client, "ana@test.com").get_json()["usuario"]
    assert (usuario["nombre"], usuario["email"]) == ("Ana", "ana@test.com")


def test_registro_sin_campos_mantiene_su_mensaje(client):
    assert _registro(client, "", "ana@test.com").get_json() == {"error": "Faltan campos requeridos"}


# ---- Editar perfil -------------------------------------------------------------------------------

def _editar(client, token, nombre, email):
    return client.put("/api/users/profile", headers=cabeceras(token), json={"nombre": nombre, "email": email})


@pytest.mark.parametrize("nombre, email, error", [
    ("Ana", "x", "El correo debe tener entre 5 y 254 caracteres"),
    ("Ana", "ana@test", "El correo no es válido (ejemplo: nombre@correo.com)"),
    ("B" * 81, "ana@test.com", "El nombre debe tener entre 1 y 80 caracteres"),
    (5, "ana@test.com", "El nombre debe ser un texto"),
    ("999", "ana@test.com", "El nombre no puede ser solo números"),
])
def test_editar_perfil_rechaza_nombre_o_correo_invalidos(client, nombre, email, error):
    _, token = usuario_con_token(client)
    r = _editar(client, token, nombre, email)
    assert r.status_code == 400
    assert r.get_json() == {"error": error}


def test_editar_perfil_guarda_sin_espacios(client):
    _, token = usuario_con_token(client)
    r = _editar(client, token, "  Ana María ", " ana.maria@test.com ")
    assert r.status_code == 200
    assert r.get_json()["usuario"]["nombre"] == "Ana María"
    assert r.get_json()["usuario"]["email"] == "ana.maria@test.com"


def test_editar_perfil_sin_campos_mantiene_su_mensaje(client):
    _, token = usuario_con_token(client)
    assert _editar(client, token, "", "").get_json() == {"error": "Nombre y correo son obligatorios"}
