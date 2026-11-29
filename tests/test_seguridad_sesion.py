"""requiere_token comprueba en la base que el usuario exista y toma de ahí sus roles actuales."""
import sqlite3
from datetime import datetime, timedelta, timezone

import jwt

from pulseup.core import roles as R
from tests.helpers import cabeceras, usuario_con_rol, usuario_con_token

CLAVE = "clave-de-pruebas-de-al-menos-32-bytes!!"


def _token(id_usuario, roles):
    payload = {"id_usuario": id_usuario, "roles": roles, "exp": datetime.now(timezone.utc) + timedelta(hours=1)}
    return jwt.encode(payload, CLAVE, algorithm="HS256")


def _poner_roles(db_path, id_usuario, role_ids):
    conn = sqlite3.connect(db_path)
    conn.execute("DELETE FROM usuario_rol WHERE id_usuario = ?", (id_usuario,))
    conn.executemany("INSERT INTO usuario_rol (id_usuario, id_rol) VALUES (?, ?)", [(id_usuario, r) for r in role_ids])
    conn.commit()
    conn.close()


def test_admin_degradado_pierde_el_acceso_al_instante(client, db_path):
    id_admin, token = usuario_con_rol(client, db_path, [R.ID_ADMINISTRADOR], "Admin", "admin@test.com")
    assert client.get("/api/users/", headers=cabeceras(token)).status_code == 200
    _poner_roles(db_path, id_admin, [R.ID_USUARIO])
    r = client.get("/api/users/", headers=cabeceras(token))  # mismo token, que aún dice Administrador
    assert r.status_code == 403


def test_admin_degradado_por_el_superadmin_via_api(client, db_path):
    id_admin, tok_admin = usuario_con_rol(client, db_path, [R.ID_ADMINISTRADOR], "Admin", "admin@test.com")
    _, tok_super = usuario_con_rol(client, db_path, [R.ID_SUPERADMINISTRADOR], "Super", "super@test.com")
    r = client.put(f"/api/users/{id_admin}/roles", headers=cabeceras(tok_super), json={"role_ids": [R.ID_USUARIO]})
    assert r.status_code == 200
    assert client.get("/api/users/stats", headers=cabeceras(tok_admin)).status_code == 403


def test_usuario_promovido_obtiene_el_rol_sin_volver_a_entrar(client, db_path):
    id_usuario, token = usuario_con_token(client)
    assert client.get("/api/users/", headers=cabeceras(token)).status_code == 403
    _poner_roles(db_path, id_usuario, [R.ID_ADMINISTRADOR])
    assert client.get("/api/users/", headers=cabeceras(token)).status_code == 200


def test_usuario_eliminado_recibe_401(client, db_path):
    id_luis, tok_luis = usuario_con_token(client, "Luis", "luis@test.com")
    _, tok_super = usuario_con_rol(client, db_path, [R.ID_SUPERADMINISTRADOR], "Super", "super@test.com")
    assert client.delete(f"/api/users/{id_luis}", headers=cabeceras(tok_super)).status_code == 200
    for metodo, ruta in [("get", "/api/ejercicios/filtros"), ("get", "/api/users/profile"), ("post", "/api/rutinas/")]:
        r = getattr(client, metodo)(ruta, headers=cabeceras(tok_luis), json={})
        assert r.status_code == 401
        assert r.get_json() == {"error": "Sesión no válida"}


def test_usuario_eliminado_no_puede_crear_datos_huerfanos(client, db_path):
    id_luis, tok_luis = usuario_con_token(client, "Luis", "luis@test.com")
    _, tok_super = usuario_con_rol(client, db_path, [R.ID_SUPERADMINISTRADOR], "Super", "super@test.com")
    client.delete(f"/api/users/{id_luis}", headers=cabeceras(tok_super))
    r = client.post("/api/rutinas/", headers=cabeceras(tok_luis), json={
        "nombre": "Fantasma", "ejercicios": [{"id_ejercicio": 1, "series": 3, "repeticiones": "10"}]})
    assert r.status_code == 401
    conn = sqlite3.connect(db_path)
    assert conn.execute("SELECT COUNT(*) FROM rutina WHERE id_usuario = ?", (id_luis,)).fetchone()[0] == 0
    conn.close()


def test_token_de_un_id_que_nunca_existio(client):
    r = client.get("/api/users/profile", headers=cabeceras(_token(9999, ["Usuario"])))
    assert r.status_code == 401
    assert r.get_json() == {"error": "Sesión no válida"}


def test_token_con_roles_falsos_no_los_obtiene(client):
    id_usuario, _ = usuario_con_token(client)
    # Firmado con la clave real pero con roles que el usuario NO tiene en la base
    falso = _token(id_usuario, [R.SUPERADMINISTRADOR, R.ADMINISTRADOR])
    assert client.get("/api/users/", headers=cabeceras(falso)).status_code == 403
    assert client.delete("/api/users/1", headers=cabeceras(falso)).status_code == 403
    assert client.get("/api/users/profile", headers=cabeceras(falso)).get_json()["usuario"]["roles"] == ["Usuario"]


def test_usuario_sin_roles_en_la_base_queda_sin_permisos_de_admin(client, db_path):
    id_usuario, _ = usuario_con_token(client)
    _poner_roles(db_path, id_usuario, [])
    token = _token(id_usuario, [R.ADMINISTRADOR])
    assert client.get("/api/users/", headers=cabeceras(token)).status_code == 403
    assert client.get("/api/ejercicios/filtros", headers=cabeceras(token)).status_code == 200


def test_varios_roles_desde_la_base(client, db_path):
    id_usuario, token = usuario_con_token(client)
    _poner_roles(db_path, id_usuario, [R.ID_USUARIO, R.ID_SUPERADMINISTRADOR])
    assert client.get("/api/users/stats", headers=cabeceras(token)).status_code == 200
