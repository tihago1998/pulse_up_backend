"""Límite de intentos de login (5 fallos en 10 min -> 429 durante 5 min) y de registro
(10 por hora por correo). Se guarda en la base y usa un reloj inyectado."""
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from pulseup import create_app
from pulseup.core import tiempo
from pulseup.modules.auth import limite_intentos as L
from tests.helpers import PASSWORD, iniciar_sesion, registrar

BLOQUEO = {"error": "Demasiados intentos. Espera unos minutos e inténtalo de nuevo."}
MALA = "Mala.Clave1"


class Reloj:
    def __init__(self):
        self.momento = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)

    def avanzar(self, **delta):
        self.momento += timedelta(**delta)

    def __call__(self):
        return self.momento


@pytest.fixture
def reloj(monkeypatch):
    r = Reloj()
    monkeypatch.setattr(tiempo, "ahora", r)
    return r


def _fallar(client, n, email="ana@test.com"):
    return [iniciar_sesion(client, email=email, password=MALA).status_code for _ in range(n)]


# ---- Login -------------------------------------------------------------------------------------

def test_cinco_fallos_bloquean_el_correo(client, reloj):
    registrar(client)
    assert _fallar(client, 5) == [401] * 5
    r = iniciar_sesion(client)  # incluso con la contraseña correcta
    assert r.status_code == 429
    assert r.get_json() == BLOQUEO
    assert _fallar(client, 1) == [429]


def test_cuatro_fallos_aun_no_bloquean(client, reloj):
    registrar(client)
    _fallar(client, 4)
    assert iniciar_sesion(client).status_code == 200


def test_desbloqueo_por_tiempo(client, reloj):
    registrar(client)
    _fallar(client, 5)
    reloj.avanzar(minutes=4, seconds=59)
    assert iniciar_sesion(client).status_code == 429
    reloj.avanzar(seconds=2)  # 5 min después del último fallo
    assert iniciar_sesion(client).status_code == 200


def test_los_intentos_durante_el_bloqueo_no_lo_alargan(client, reloj):
    registrar(client)
    _fallar(client, 5)
    for _ in range(3):
        reloj.avanzar(minutes=1)
        assert _fallar(client, 1) == [429]
    reloj.avanzar(minutes=2, seconds=1)
    assert iniciar_sesion(client).status_code == 200


def test_tras_el_bloqueo_un_fallo_dentro_de_la_ventana_vuelve_a_bloquear(client, reloj):
    registrar(client)
    _fallar(client, 5)
    reloj.avanzar(minutes=5, seconds=1)
    assert _fallar(client, 1) == [401]  # los 5 anteriores siguen en la ventana de 10 min
    assert iniciar_sesion(client).status_code == 429


def test_fallos_fuera_de_la_ventana_de_10_minutos_no_cuentan(client, reloj):
    registrar(client)
    _fallar(client, 4)
    reloj.avanzar(minutes=10, seconds=1)
    _fallar(client, 4)
    assert iniciar_sesion(client).status_code == 200


def test_login_correcto_reinicia_el_contador(client, reloj):
    registrar(client)
    _fallar(client, 4)
    assert iniciar_sesion(client).status_code == 200
    assert _fallar(client, 4) == [401] * 4
    assert iniciar_sesion(client).status_code == 200


def test_otro_correo_no_se_ve_afectado(client, reloj):
    registrar(client)
    registrar(client, "Luis", "luis@test.com")
    _fallar(client, 5)
    assert iniciar_sesion(client).status_code == 429
    assert iniciar_sesion(client, email="luis@test.com").status_code == 200
    assert _fallar(client, 1, "luis@test.com") == [401]


def test_correo_inexistente_tambien_se_bloquea(client, reloj):
    assert _fallar(client, 6, "nadie@test.com") == [401] * 5 + [429]


def test_el_bloqueo_no_distingue_mayusculas(client, reloj):
    registrar(client)
    for variante in ["ANA@test.com", "Ana@Test.com", " ana@test.com", "ana@TEST.com", "ANA@TEST.COM"]:
        assert iniciar_sesion(client, email=variante, password=MALA).status_code == 401
    assert iniciar_sesion(client, email="ana@test.com").status_code == 429


def test_datos_que_no_son_texto_no_cuentan(client, reloj):
    registrar(client)
    for _ in range(6):
        client.post("/api/auth/login", json={"email": "ana@test.com", "password": 123})
    assert iniciar_sesion(client).status_code == 200


def test_el_bloqueo_se_comparte_entre_procesos(client, reloj, db_path):
    """Otra instancia de la app sobre la misma base (como otro worker) ve el mismo bloqueo."""
    registrar(client)
    _fallar(client, 5)
    otro = create_app({"SECRET_KEY": "clave-de-pruebas-de-al-menos-32-bytes!!", "DB_NAME": db_path, "TESTING": True})
    r = otro.test_client().post("/api/auth/login", json={"email": "ana@test.com", "password": PASSWORD})
    assert r.status_code == 429


def test_tabla_creada_al_arrancar_y_fallos_guardados(client, reloj, db_path):
    _fallar(client, 2, "nadie@test.com")
    conn = sqlite3.connect(db_path)
    filas = conn.execute("SELECT tipo, clave FROM intento_acceso").fetchall()
    conn.close()
    assert filas == [("login", "nadie@test.com")] * 2


def test_las_filas_de_mas_de_un_dia_se_purgan(client, reloj, db_path):
    _fallar(client, 3, "viejo@test.com")
    reloj.avanzar(days=1, seconds=1)
    _fallar(client, 1, "nuevo@test.com")
    conn = sqlite3.connect(db_path)
    claves = [f[0] for f in conn.execute("SELECT clave FROM intento_acceso").fetchall()]
    conn.close()
    assert claves == ["nuevo@test.com"]


# ---- Registro ----------------------------------------------------------------------------------

def _registro(client, email, password=PASSWORD):
    return client.post("/api/auth/register", json={"nombre": "Ana", "email": email, "password": password})


def test_registro_limita_10_intentos_por_hora_por_correo(client, reloj):
    codigos = [_registro(client, "ana@test.com", "debil").status_code for _ in range(10)]
    assert codigos == [400] * 10
    r = _registro(client, "ana@test.com")
    assert r.status_code == 429
    assert r.get_json() == BLOQUEO


def test_registro_cuenta_tambien_los_duplicados(client, reloj):
    assert _registro(client, "ana@test.com").status_code == 201
    assert [_registro(client, "ANA@test.com").status_code for _ in range(9)] == [409] * 9
    assert _registro(client, "ana@test.com").status_code == 429


def test_registro_se_libera_tras_una_hora(client, reloj):
    for _ in range(10):
        _registro(client, "ana@test.com", "debil")
    reloj.avanzar(minutes=59)
    assert _registro(client, "ana@test.com").status_code == 429
    reloj.avanzar(minutes=1, seconds=1)
    assert _registro(client, "ana@test.com").status_code == 201


def test_registro_de_otro_correo_no_se_ve_afectado(client, reloj):
    for _ in range(10):
        _registro(client, "ana@test.com", "debil")
    assert _registro(client, "luis@test.com").status_code == 201


def test_registro_con_datos_invalidos_no_cuenta(client, reloj):
    for _ in range(12):
        client.post("/api/auth/register", json={"nombre": "Ana", "email": "no-es-correo", "password": PASSWORD})
    assert _registro(client, "ana@test.com").status_code == 201


def test_constantes():
    assert (L.MAX_FALLOS_LOGIN, L.VENTANA_LOGIN_SEG, L.BLOQUEO_LOGIN_SEG) == (5, 600, 300)
    assert (L.MAX_REGISTROS, L.VENTANA_REGISTRO_SEG) == (10, 3600)
