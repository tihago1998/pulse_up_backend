"""Política de contraseñas seguras (capa service).

Se aplica al CREAR o CAMBIAR una contraseña (registro y contraseña nueva en el cambio). NO se
aplica al iniciar sesión: los usuarios con contraseñas anteriores a esta política siguen entrando
igual y no se migra ni invalida nada guardado.

Reglas:
- Entre LARGO_MINIMO y LARGO_MAXIMO caracteres (se cuentan caracteres, no bytes).
- Al menos una mayúscula, una minúscula, un número y un carácter especial. Las letras con tilde
  o la ñ cuentan como letras; "especial" es cualquier símbolo que no sea letra, número ni espacio.
- Sin espacios (ningún tipo: espacio, tabulación, salto de línea...).
- No puede contener la parte del correo antes de la @ (sin distinguir mayúsculas) si esa parte
  tiene LARGO_MINIMO_PARTE_CORREO o más caracteres.

Si falla, responde 400 con {"error": "<mensaje con TODAS las reglas incumplidas>",
"reglas_incumplidas": ["<código>", ...]} para que el front pueda marcar cada regla.
"""
from pulseup.core.errors import SolicitudInvalida

LARGO_MINIMO = 8
LARGO_MAXIMO = 64
LARGO_MINIMO_PARTE_CORREO = 4

# Códigos estables (el front puede usarlos) en el orden en que se informan
LARGO_CORTO = "largo_minimo"
LARGO_EXCEDIDO = "largo_maximo"
SIN_MAYUSCULA = "mayuscula"
SIN_MINUSCULA = "minuscula"
SIN_NUMERO = "numero"
SIN_ESPECIAL = "caracter_especial"
CON_ESPACIOS = "sin_espacios"
CONTIENE_CORREO = "contiene_correo"

# Lo que "debe tener" y lo que "no debe contener", para armar una sola frase
_DEBE_TENER = {
    LARGO_CORTO: f"al menos {LARGO_MINIMO} caracteres",
    LARGO_EXCEDIDO: f"como máximo {LARGO_MAXIMO} caracteres",
    SIN_MAYUSCULA: "una mayúscula",
    SIN_MINUSCULA: "una minúscula",
    SIN_NUMERO: "un número",
    SIN_ESPECIAL: "un carácter especial",
}
_NO_DEBE_CONTENER = {
    CON_ESPACIOS: "espacios",
    CONTIENE_CORREO: "la parte de tu correo antes de la @",
}


def _parte_local(email):
    if not isinstance(email, str) or "@" not in email:
        return ""
    return email.split("@", 1)[0].strip().casefold()


def reglas_incumplidas(password, email=None):
    """Lista de códigos de las reglas que `password` no cumple (vacía si es segura)."""
    fallas = []
    largo = len(password)
    if largo < LARGO_MINIMO:
        fallas.append(LARGO_CORTO)
    elif largo > LARGO_MAXIMO:
        fallas.append(LARGO_EXCEDIDO)
    if not any(c.isupper() for c in password):
        fallas.append(SIN_MAYUSCULA)
    if not any(c.islower() for c in password):
        fallas.append(SIN_MINUSCULA)
    if not any(c.isdecimal() for c in password):
        fallas.append(SIN_NUMERO)
    if not any(not c.isalnum() and not c.isspace() for c in password):
        fallas.append(SIN_ESPECIAL)
    if any(c.isspace() for c in password):
        fallas.append(CON_ESPACIOS)
    parte = _parte_local(email)
    if len(parte) >= LARGO_MINIMO_PARTE_CORREO and parte in password.casefold():
        fallas.append(CONTIENE_CORREO)
    return fallas


def _unir(partes, conector):
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + f" {conector} " + partes[-1]


def mensaje(fallas):
    """Una frase en español con todas las reglas incumplidas."""
    debe = [_DEBE_TENER[f] for f in fallas if f in _DEBE_TENER]
    no_debe = [_NO_DEBE_CONTENER[f] for f in fallas if f in _NO_DEBE_CONTENER]
    frases = []
    if debe:
        frases.append("debe tener " + _unir(debe, "y"))
    if no_debe:
        frases.append("no debe contener " + _unir(no_debe, "ni"))
    return "La contraseña " + (", y " if len(debe) > 1 else " y ").join(frases)


def validar_contrasena(password, email=None):
    """Lanza SolicitudInvalida (400) si `password` no cumple la política."""
    if not isinstance(password, str):
        raise SolicitudInvalida("La contraseña debe ser un texto")
    fallas = reglas_incumplidas(password, email)
    if fallas:
        raise SolicitudInvalida(mensaje(fallas), extra={"reglas_incumplidas": fallas})
