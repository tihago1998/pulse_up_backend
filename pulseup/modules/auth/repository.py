"""SQL del límite de intentos (tabla intento_acceso)."""


def anotar(conn, tipo, clave, momento):
    conn.execute("INSERT INTO intento_acceso (tipo, clave, momento) VALUES (?, ?, ?)", (tipo, clave, momento))


def contar_desde(conn, tipo, clave, desde):
    return conn.execute(
        "SELECT COUNT(*) FROM intento_acceso WHERE tipo = ? AND clave = ? AND momento > ?", (tipo, clave, desde)
    ).fetchone()[0]


def ultimo(conn, tipo, clave):
    return conn.execute(
        "SELECT MAX(momento) FROM intento_acceso WHERE tipo = ? AND clave = ?", (tipo, clave)
    ).fetchone()[0]


def borrar(conn, tipo, clave):
    conn.execute("DELETE FROM intento_acceso WHERE tipo = ? AND clave = ?", (tipo, clave))


def purgar_antes(conn, momento):
    conn.execute("DELETE FROM intento_acceso WHERE momento < ?", (momento,))
