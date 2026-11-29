"""PUT /api/users/<id>/roles: lista vacía prohibida y nunca quedarse sin SuperAdministrador."""
from pulseup.core import roles as R
from tests.helpers import cabeceras, iniciar_sesion, registrar, usuario_con_rol

ULTIMO = {"error": "No se puede quitar el rol al último SuperAdministrador: asigna antes ese rol a otro usuario"}


def _roles(client, token, id_usuario, role_ids):
    return client.put(f"/api/users/{id_usuario}/roles", headers=cabeceras(token), json={"role_ids": role_ids})


def test_lista_vacia_no_se_permite(client, db_path):
    _, tok_admin = usuario_con_rol(client, db_path, [R.ID_ADMINISTRADOR], "Admin", "admin@test.com")
    id_luis = registrar(client, "Luis", "luis@test.com").get_json()["id_usuario"]
    r = _roles(client, tok_admin, id_luis, [])
    assert r.status_code == 400
    assert r.get_json() == {"error": "Debes asignar al menos un rol"}
    assert iniciar_sesion(client, "luis@test.com").get_json()["usuario"]["roles"] == ["Usuario"]


def test_sin_role_ids_tampoco_borra_los_roles(client, db_path):
    _, tok_admin = usuario_con_rol(client, db_path, [R.ID_ADMINISTRADOR], "Admin", "admin@test.com")
    id_luis = registrar(client, "Luis", "luis@test.com").get_json()["id_usuario"]
    r = client.put(f"/api/users/{id_luis}/roles", headers=cabeceras(tok_admin), json={})
    assert r.status_code == 400
    assert iniciar_sesion(client, "luis@test.com").get_json()["usuario"]["roles"] == ["Usuario"]


def test_ultimo_superadmin_no_puede_quitarse_el_rol(client, db_path):
    id_super, tok_super = usuario_con_rol(client, db_path, [R.ID_SUPERADMINISTRADOR], "Super", "super@test.com")
    r = _roles(client, tok_super, id_super, [R.ID_USUARIO])
    assert r.status_code == 400
    assert r.get_json() == ULTIMO
    assert client.get("/api/users/stats", headers=cabeceras(tok_super)).status_code == 200


def test_con_dos_superadmins_se_puede_quitar_uno_pero_no_el_ultimo(client, db_path):
    id_s1, tok_s1 = usuario_con_rol(client, db_path, [R.ID_SUPERADMINISTRADOR], "Super1", "super1@test.com")
    id_s2, tok_s2 = usuario_con_rol(client, db_path, [R.ID_SUPERADMINISTRADOR], "Super2", "super2@test.com")
    assert _roles(client, tok_s1, id_s2, [R.ID_ADMINISTRADOR]).status_code == 200
    # Ahora s1 es el único: no puede quitárselo a sí mismo
    assert _roles(client, tok_s1, id_s1, [R.ID_ADMINISTRADOR]).get_json() == ULTIMO
    # s2 ya no es SuperAdmin (roles desde la base): no puede tocar a s1
    assert _roles(client, tok_s2, id_s1, [R.ID_USUARIO]).status_code == 403


def test_superadmin_puede_conservar_su_rol_y_sumar_otro(client, db_path):
    id_super, tok_super = usuario_con_rol(client, db_path, [R.ID_SUPERADMINISTRADOR], "Super", "super@test.com")
    assert _roles(client, tok_super, id_super, [R.ID_SUPERADMINISTRADOR, R.ID_ADMINISTRADOR]).status_code == 200


def test_quitar_rol_a_usuario_comun_no_se_ve_afectado(client, db_path):
    _, tok_super = usuario_con_rol(client, db_path, [R.ID_SUPERADMINISTRADOR], "Super", "super@test.com")
    id_luis = registrar(client, "Luis", "luis@test.com").get_json()["id_usuario"]
    assert _roles(client, tok_super, id_luis, [R.ID_ADMINISTRADOR]).status_code == 200
    assert _roles(client, tok_super, id_luis, [R.ID_USUARIO]).status_code == 200
