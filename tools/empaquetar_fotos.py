"""Empaqueta las fotos del catálogo (pulseup/static/ejercicios) en un .zip para subirlo a mano al
servidor (por ejemplo PythonAnywhere, donde descargarlas desde allí puede no estar permitido).

Uso (desde la raíz del proyecto):

    python -m tools.empaquetar_fotos                       # crea fotos_ejercicios.zip en la raíz
    python -m tools.empaquetar_fotos --salida otra/ruta.zip

Dentro del zip las rutas empiezan por "ejercicios/", así que en el servidor se descomprime con:

    unzip -o fotos_ejercicios.zip -d pulseup/static/

Solo entran las imágenes (no el log de errores ni descargas a medias). El zip está en .gitignore.
"""
import argparse
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ORIGEN = RAIZ / "pulseup" / "static" / "ejercicios"
SALIDA = RAIZ / "fotos_ejercicios.zip"
EXTENSIONES = (".jpg", ".jpeg", ".png", ".webp")


def empaquetar(origen=ORIGEN, salida=SALIDA):
    """Crea el zip y devuelve (número de fotos, bytes de las fotos, bytes del zip)."""
    origen, salida = Path(origen), Path(salida)
    if not origen.is_dir():
        raise FileNotFoundError(f"No existe {origen}: corre antes python -m tools.importar_catalogo")
    fotos = sorted(p for p in origen.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONES)
    if not fotos:
        raise FileNotFoundError(f"No hay fotos en {origen}")
    salida.parent.mkdir(parents=True, exist_ok=True)
    temporal = salida.with_name(salida.name + ".part")
    # Las JPG ya vienen comprimidas: se guardan sin recomprimir (más rápido y casi el mismo tamaño)
    with zipfile.ZipFile(temporal, "w", compression=zipfile.ZIP_STORED) as zf:
        for foto in fotos:
            zf.write(foto, (Path("ejercicios") / foto.relative_to(origen)).as_posix())
    temporal.replace(salida)
    return len(fotos), sum(p.stat().st_size for p in fotos), salida.stat().st_size


def main(argv=None):
    parser = argparse.ArgumentParser(description="Empaqueta las fotos del catálogo en un .zip.")
    parser.add_argument("--origen", default=str(ORIGEN))
    parser.add_argument("--salida", default=str(SALIDA))
    args = parser.parse_args(argv)
    try:
        cantidad, bytes_fotos, bytes_zip = empaquetar(args.origen, args.salida)
    except FileNotFoundError as exc:
        print(exc)
        return 1
    mib = 1024 * 1024
    print(f"{cantidad} fotos ({bytes_fotos / mib:.1f} MiB) -> {args.salida} ({bytes_zip / mib:.1f} MiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
