"""Conexión a SQLite. El archivo se toma de la configuración (`DB_NAME`)."""
import sqlite3
from contextlib import contextmanager

from flask import current_app


def _normalizar_texto(valor):
    """Para SQL: `normalizar(email)` = sin espacios a los lados y minúsculas con reglas Unicode
    (el lower() de SQLite solo convierte letras ASCII: no pasaría "É" a "é")."""
    return valor.strip().lower() if isinstance(valor, str) else valor


@contextmanager
def conexion():
    """Abre una conexión, confirma los cambios al salir bien y revierte si algo falla."""
    conn = sqlite3.connect(current_app.config["DB_NAME"])
    # Permite leer las columnas por nombre (fila["nombre"]) en vez de por posición
    conn.row_factory = sqlite3.Row
    conn.create_function("normalizar", 1, _normalizar_texto, deterministic=True)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
