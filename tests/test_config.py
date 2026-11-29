"""Configuración por entorno (clave obligatoria en producción, ruta de la base, debug y CORS),
entrada WSGI y empaquetado de las fotos."""
import importlib
import logging
import os
import sqlite3
import sys
import zipfile
from pathlib import Path

import pytest

import config
from pulseup import create_app
from tools import empaquetar_fotos

CLAVE_BUENA = "k" * 40


@pytest.fixture
def entorno(monkeypatch):
    """Quita todas las PULSEUP_* para que cada prueba ponga solo las que necesita."""
    for nombre in [n for n in os.environ if n.startswith("PULSEUP_")]:
        monkeypatch.delenv(nombre)
    return monkeypatch


# ---- Clave secreta ---------------------------------------------------------------------------

def test_produccion_sin_clave_no_arranca(entorno):
    entorno.setenv("PULSEUP_ENV", "production")
    with pytest.raises(RuntimeError, match="PULSEUP_SECRET_KEY"):
        config.cargar_config()


@pytest.mark.parametrize("clave", ["corta", config.CLAVE_DE_DESARROLLO, "cambia-esto-por-una-clave-larga-y-aleatoria"])
def test_produccion_rechaza_claves_cortas_o_de_ejemplo(entorno, clave):
    entorno.setenv("PULSEUP_ENV", "production")
    entorno.setenv("PULSEUP_SECRET_KEY", clave)
    with pytest.raises(RuntimeError, match="no sirve para producción"):
        config.cargar_config()


def test_produccion_con_clave_valida(entorno):
    entorno.setenv("PULSEUP_ENV", "production")
    entorno.setenv("PULSEUP_SECRET_KEY", CLAVE_BUENA)
    assert config.cargar_config()["SECRET_KEY"] == CLAVE_BUENA


def test_desarrollo_sin_clave_usa_la_de_desarrollo_con_advertencia(entorno, caplog):
    with caplog.at_level(logging.WARNING, logger="pulseup.config"):
        cfg = config.cargar_config()
    assert cfg["ENV"] == "development"
    assert cfg["SECRET_KEY"] == config.CLAVE_DE_DESARROLLO
    assert "DESARROLLO" in caplog.text


def test_desarrollo_con_clave_la_usa_sin_advertencia(entorno, caplog):
    entorno.setenv("PULSEUP_SECRET_KEY", "mi-clave")
    with caplog.at_level(logging.WARNING, logger="pulseup.config"):
        assert config.cargar_config()["SECRET_KEY"] == "mi-clave"
    assert caplog.text == ""


def test_entorno_invalido(entorno):
    entorno.setenv("PULSEUP_ENV", "staging")
    with pytest.raises(RuntimeError, match="PULSEUP_ENV"):
        config.cargar_config()


# ---- Ruta de la base ---------------------------------------------------------------------------

def test_ruta_bd_por_defecto(entorno):
    assert config.cargar_config()["DB_NAME"] == "pulseup.db"


def test_ruta_bd_desde_pulseup_db_path(entorno, tmp_path):
    ruta = str(tmp_path / "datos" / "pulseup.db")
    entorno.setenv("PULSEUP_DB_PATH", ruta)
    entorno.setenv("PULSEUP_DB_NAME", "vieja.db")  # DB_PATH manda
    assert config.cargar_config()["DB_NAME"] == ruta


def test_ruta_bd_acepta_el_nombre_anterior(entorno):
    entorno.setenv("PULSEUP_DB_NAME", "vieja.db")
    assert config.cargar_config()["DB_NAME"] == "vieja.db"


def test_ruta_relativa_en_produccion_se_toma_desde_la_raiz(entorno):
    entorno.setenv("PULSEUP_ENV", "production")
    entorno.setenv("PULSEUP_SECRET_KEY", CLAVE_BUENA)
    assert config.cargar_config()["DB_NAME"] == str(config.RAIZ / "pulseup.db")
    entorno.setenv("PULSEUP_DB_PATH", "datos/x.db")
    assert config.cargar_config()["DB_NAME"] == str(config.RAIZ / "datos" / "x.db")


def test_la_app_crea_la_base_en_la_ruta_configurada(entorno, tmp_path):
    ruta = tmp_path / "carpeta" / "nueva" / "pulseup.db"  # la carpeta todavía no existe
    entorno.setenv("PULSEUP_SECRET_KEY", "mi-clave")
    entorno.setenv("PULSEUP_DB_PATH", str(ruta))
    create_app({"TESTING": True})
    conn = sqlite3.connect(ruta)
    # Esquema y semillas aplicados al arrancar, incluida la de MET
    assert conn.execute("SELECT COUNT(*) FROM ejercicio WHERE met IS NOT NULL").fetchone()[0] == 150
    conn.close()


# ---- Debug -------------------------------------------------------------------------------------

@pytest.mark.parametrize("valor, esperado", [(None, False), ("0", False), ("false", False), ("", False),
                                             ("1", True), ("true", True), ("TRUE", True), ("si", True)])
def test_debug_apagado_salvo_que_se_active(entorno, valor, esperado):
    if valor is not None:
        entorno.setenv("PULSEUP_DEBUG", valor)
    assert config.cargar_config()["DEBUG"] is esperado


def test_debug_siempre_apagado_en_produccion(entorno, caplog):
    entorno.setenv("PULSEUP_ENV", "production")
    entorno.setenv("PULSEUP_SECRET_KEY", CLAVE_BUENA)
    entorno.setenv("PULSEUP_DEBUG", "1")
    with caplog.at_level(logging.WARNING, logger="pulseup.config"):
        assert config.cargar_config()["DEBUG"] is False
    assert "debug" in caplog.text


# ---- CORS ----------------------------------------------------------------------------------------

def _app(tmp_path, **extra):
    return create_app({"SECRET_KEY": "mi-clave", "DB_NAME": str(tmp_path / "c.db"), "TESTING": True, **extra})


def test_sin_cors_por_defecto(entorno, tmp_path):
    entorno.setenv("PULSEUP_SECRET_KEY", "mi-clave")
    r = _app(tmp_path).test_client().get("/api/ejercicios/", headers={"Origin": "https://otro.com"})
    assert "Access-Control-Allow-Origin" not in r.headers


def test_cors_solo_para_los_origenes_listados(entorno, tmp_path):
    entorno.setenv("PULSEUP_CORS_ORIGINS", "https://panel.ejemplo.com, https://otro.ejemplo.com/")
    assert config.cargar_config()["CORS_ORIGINS"] == ("https://panel.ejemplo.com", "https://otro.ejemplo.com")
    cliente = _app(tmp_path, CORS_ORIGINS=("https://panel.ejemplo.com",)).test_client()
    permitido = cliente.options("/api/ejercicios/", headers={"Origin": "https://panel.ejemplo.com"})
    assert permitido.headers["Access-Control-Allow-Origin"] == "https://panel.ejemplo.com"
    assert "Authorization" in permitido.headers["Access-Control-Allow-Headers"]
    ajeno = cliente.get("/api/ejercicios/", headers={"Origin": "https://malo.com"})
    assert "Access-Control-Allow-Origin" not in ajeno.headers


# ---- WSGI --------------------------------------------------------------------------------------

def _importar_wsgi():
    sys.modules.pop("wsgi", None)
    return importlib.import_module("wsgi")


def test_wsgi_expone_application_en_produccion(entorno, tmp_path):
    entorno.setenv("PULSEUP_ENV", "production")  # así monkeypatch lo restaura al terminar
    entorno.setenv("PULSEUP_SECRET_KEY", CLAVE_BUENA)
    entorno.setenv("PULSEUP_DB_PATH", str(tmp_path / "w.db"))
    modulo = _importar_wsgi()
    assert modulo.application.config["ENV"] == "production"
    assert modulo.application.debug is False
    r = modulo.application.test_client().get("/api/ejercicios/")
    assert r.status_code == 401  # responde (pide token) sin haber llamado a app.run()


def test_wsgi_no_arranca_sin_clave(entorno, tmp_path):
    entorno.setenv("PULSEUP_ENV", "production")
    entorno.setenv("PULSEUP_DB_PATH", str(tmp_path / "w.db"))
    with pytest.raises(RuntimeError, match="PULSEUP_SECRET_KEY"):
        _importar_wsgi()


def test_wsgi_no_llama_a_app_run():
    import ast

    arbol = ast.parse((Path(config.RAIZ) / "wsgi.py").read_text(encoding="utf-8"))
    llamadas = [n.func.attr for n in ast.walk(arbol) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
    assert "run" not in llamadas


# ---- Empaquetar fotos ----------------------------------------------------------------------------

def test_empaquetar_fotos(tmp_path):
    origen = tmp_path / "ejercicios"
    (origen / "Push_Up").mkdir(parents=True)
    (origen / "Push_Up" / "0.jpg").write_bytes(b"\xff\xd8\xff" + b"a" * 10)
    (origen / "Push_Up" / "1.jpg").write_bytes(b"\xff\xd8\xff" + b"b" * 10)
    (origen / "errores_importacion.log").write_text("")
    (origen / "Push_Up" / "2.part").write_bytes(b"x")
    salida = tmp_path / "out" / "fotos.zip"
    cantidad, bytes_fotos, _ = empaquetar_fotos.empaquetar(origen, salida)
    assert (cantidad, bytes_fotos) == (2, 26)
    with zipfile.ZipFile(salida) as zf:
        assert sorted(zf.namelist()) == ["ejercicios/Push_Up/0.jpg", "ejercicios/Push_Up/1.jpg"]


def test_empaquetar_sin_fotos_avisa(tmp_path):
    assert empaquetar_fotos.main(["--origen", str(tmp_path / "no_existe"), "--salida", str(tmp_path / "x.zip")]) == 1


def test_el_zip_esta_ignorado_por_git():
    assert "fotos_ejercicios.zip" in (Path(config.RAIZ) / ".gitignore").read_text(encoding="utf-8")


def test_gitignore_cubre_bases_y_archivos_de_entorno():
    lineas = (Path(config.RAIZ) / ".gitignore").read_text(encoding="utf-8").splitlines()
    for patron in (".env", ".env.*", "!.env.example", "*.db", "*.sqlite", "*.sqlite3", "*.db-journal", "*.db-wal"):
        assert patron in lineas
