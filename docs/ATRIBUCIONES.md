# Atribuciones

## Fotos del catálogo

Las fotos de posición inicial y final de los ejercicios provienen del repositorio
[free-exercise-db](https://github.com/yuhonas/free-exercise-db) de yuhonas.

- **Licencia del repositorio:** Unlicense.
- **Origen de las fotos:** el repositorio no documenta de dónde salen las imágenes. Por eso la fuente y la licencia se guardan por foto en la tabla `ejercicio_imagen`, para poder cambiar de proveedor sin tocar el resto del catálogo.
- **Dónde se publican los créditos:** `GET /api/ejercicios/creditos` y la pantalla «Créditos de las fotos» de la aplicación.

Las fotos no se guardan en este repositorio: se descargan con `python -m tools.importar_catalogo`.

## Dependencias principales

Dependencias de `requirements.txt`. Licencias comprobadas con `pip show` (campo License o License-Expression; si está vacío, el clasificador de licencia del paquete).

| Paquete | Versión | Licencia |
|---|---|---|
| Flask | 3.1.3 | BSD-3-Clause |
| Werkzeug | 3.1.9 | BSD-3-Clause |
| Jinja2 | 3.1.6 | BSD |
| MarkupSafe | 3.0.3 | BSD-3-Clause |
| itsdangerous | 2.2.0 | BSD |
| click | 8.5.0 | BSD-3-Clause |
| blinker | 1.9.0 | MIT |
| PyJWT | 2.15.1 | MIT |
| python-dotenv | 1.2.4 | BSD-3-Clause |
| gunicorn | 26.2.0 | MIT |
| tzdata | 2026.6 | Apache-2.0 |
