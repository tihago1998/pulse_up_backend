"""Login con correo inexistente: se verifica contra un hash ficticio para igualar el tiempo."""
import time

from werkzeug.security import check_password_hash, generate_password_hash

from pulseup.core import security
from tests.helpers import PASSWORD, iniciar_sesion, registrar


def test_hash_ficticio_usa_los_mismos_parametros_que_los_reales():
    real = generate_password_hash("cualquiera")
    assert security.HASH_FICTICIO.split("$")[0] == real.split("$")[0]  # scrypt:32768:8:1
    assert not check_password_hash(security.HASH_FICTICIO, PASSWORD)


def test_correo_inexistente_verifica_contra_el_hash_ficticio(client, monkeypatch):
    llamadas = []
    original = security.check_password_hash
    monkeypatch.setattr(security, "check_password_hash", lambda h, p: llamadas.append(h) or original(h, p))
    r = iniciar_sesion(client, email="nadie@test.com", password="Mala.123x")
    assert r.status_code == 401
    assert llamadas == [security.HASH_FICTICIO]


def test_correo_existente_no_usa_el_hash_ficticio(client, monkeypatch):
    registrar(client)
    llamadas = []
    original = security.check_password_hash
    monkeypatch.setattr(security, "check_password_hash", lambda h, p: llamadas.append(h) or original(h, p))
    iniciar_sesion(client, password="Mala.123x")
    assert len(llamadas) == 1 and llamadas[0] != security.HASH_FICTICIO


def _promedio(client, email, n=4):
    inicio = time.perf_counter()
    for _ in range(n):
        iniciar_sesion(client, email=email, password="Mala.123x")
    return (time.perf_counter() - inicio) / n


def test_tiempos_parecidos_con_correo_existente_e_inexistente(client):
    registrar(client)
    _promedio(client, "ana@test.com", 1)  # calentamiento
    existente = _promedio(client, "ana@test.com")
    inexistente = _promedio(client, "nadie@test.com")
    # Antes: ~150 ms frente a ~2 ms. Margen amplio para no depender de la carga de la máquina.
    assert inexistente > existente * 0.5
