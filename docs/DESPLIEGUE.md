# Despliegue en PythonAnywhere (plan gratuito)

Guía para publicar la API de PulseUp en PythonAnywhere con Flask/WSGI y SQLite en disco persistente.

> Lo marcado como **(por verificar)** no se pudo comprobar desde este repositorio (depende de la
> cuenta o de cambios en PythonAnywhere). Revísalo en la ayuda o en el panel antes de darlo por hecho.

En los ejemplos, `<usuario>` es tu nombre de usuario de PythonAnywhere y la API queda en
`https://<usuario>.pythonanywhere.com`.

## 0. Antes de empezar (en tu computador)

1. Asegúrate de que la rama que vas a desplegar esté en GitHub (por ejemplo `main` o `dev`).
2. Genera el zip de fotos del catálogo (unos 17,4 MiB, 284 fotos). No va en git:

   ```bash
   python -m tools.empaquetar_fotos      # crea fotos_ejercicios.zip en la raíz del proyecto
   ```

   Si no tienes las fotos, descárgalas primero con `python -m tools.importar_catalogo`
   (necesita acceso a `raw.githubusercontent.com`).

3. Genera una clave secreta para producción (mínimo 32 caracteres) y guárdala:

   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

## 1. Crear la cuenta

1. Entra a <https://www.pythonanywhere.com> y crea una cuenta **Beginner** (gratuita).
2. Confirma el correo.

El plan gratuito permite una web app en `<usuario>.pythonanywhere.com`. El espacio en disco
(512 MB) y la lista de sitios externos permitidos son límites del plan **(por verificar en tu cuenta)**.

## 2. Subir el código (git clone)

En el panel, abre **Consoles → Bash** y ejecuta:

```bash
cd ~
git clone https://github.com/tihago1998/pulse_up_backend.git pulseup-backend
cd pulseup-backend
git checkout main        # la rama estable; main debe estar al día con dev (se actualiza por pull request)
```

Si el repositorio es privado, GitHub pedirá un token de acceso personal en lugar de la contraseña.

## 3. Crear el virtualenv e instalar las dependencias

Usa una versión de Python que PythonAnywhere ofrezca y que también tenga la web app (paso 6).
El proyecto se desarrolla con Python 3.14; en PythonAnywhere usa la más nueva disponible, por
ejemplo 3.13 **(por verificar qué versiones ofrece tu cuenta; las dependencias piden Python 3.10 o superior)**.

```bash
cd ~/pulseup-backend
python3.13 -m venv ~/.virtualenvs/pulseup
source ~/.virtualenvs/pulseup/bin/activate
pip install -r requirements.txt
```

`requirements.txt` incluye `gunicorn`, que PythonAnywhere no usa. Se instala sin problema y no estorba.

## 4. Variables de entorno (.env)

La app lee un archivo `.env` en la raíz del proyecto (`config.py` lo carga solo). Créalo en la consola:

```bash
cd ~/pulseup-backend
nano .env
```

Contenido:

```dotenv
PULSEUP_ENV=production
PULSEUP_SECRET_KEY=<la clave de 64 caracteres que generaste>
PULSEUP_DB_PATH=/home/<usuario>/pulseup-data/pulseup.db
PULSEUP_TZ=America/Bogota
# PULSEUP_DEBUG no se pone: en producción siempre queda apagado
# PULSEUP_CORS_ORIGINS vacío: la app Android no necesita CORS
```

- Con `PULSEUP_ENV=production` la app **no arranca** si falta la clave, si es corta o si es la del ejemplo.
- Pon la base **fuera** de la carpeta del código (`~/pulseup-data/`) para que un `git pull` o un
  nuevo clone no la toque. La carpeta se crea sola al arrancar.
- `.env` está en `.gitignore`: nunca lo subas a GitHub.

## 5. Subir y descomprimir las fotos

1. En **Files**, entra a `/home/<usuario>/pulseup-backend/` y usa **Upload a file** para subir
   `fotos_ejercicios.zip` (17,4 MiB; el límite de tamaño por archivo es **por verificar**).
2. En la consola Bash:

   ```bash
   cd ~/pulseup-backend
   unzip -o fotos_ejercicios.zip -d pulseup/static/
   ls pulseup/static/ejercicios | wc -l        # 142 carpetas de ejercicios
   rm fotos_ejercicios.zip                     # opcional, para ahorrar espacio
   ```

3. Registra las fotos en la base (crea la base con su esquema y semillas si aún no existe). Como
   las fotos ya están en disco, **no descarga nada**:

   ```bash
   source ~/.virtualenvs/pulseup/bin/activate
   python -m tools.importar_catalogo
   ```

   Debe terminar con `descargadas: 0 | ya estaban: 284 | registradas: 284 | fallos: 0`. Usa la
   base de `PULSEUP_DB_PATH` del `.env`.

## 6. Configurar la web app

1. Abre **Web → Add a new web app**, acepta el dominio `<usuario>.pythonanywhere.com`, elige
   **Manual configuration** (no "Flask") y la misma versión de Python del virtualenv.
2. En la sección **Virtualenv** escribe: `/home/<usuario>/.virtualenvs/pulseup`
3. En **Code**, abre el enlace **WSGI configuration file**
   (`/var/www/<usuario>_pythonanywhere_com_wsgi.py`), borra todo su contenido y deja solo:

   ```python
   import sys

   sys.path.insert(0, "/home/<usuario>/pulseup-backend")

   from wsgi import application  # noqa: E402,F401
   ```

   `wsgi.py` (en el repositorio) pone `PULSEUP_ENV=production` si no viene definido, carga el
   `.env`, crea la app, aplica el esquema y las semillas (idempotente, incluida la de MET) y
   **no** ejecuta `app.run()`.
4. En **Static files** agrega una entrada para que las fotos las sirva PythonAnywhere directamente:

   | URL        | Directory                                        |
   |------------|--------------------------------------------------|
   | `/static/` | `/home/<usuario>/pulseup-backend/pulseup/static` |

   Sin esta entrada Flask también las sirve, pero más lento.
5. En **Security**, activa **Force HTTPS** **(por verificar que esté disponible en el plan gratuito)**.

## 7. Recargar

Pulsa el botón verde **Reload <usuario>.pythonanywhere.com**. Repite este paso cada vez que
cambies el código, el `.env` o el archivo WSGI.

Si algo falla, revisa **Web → Log files → Error log**. Si la clave falta o no es válida, ahí
aparece el mensaje `Falta la variable PULSEUP_SECRET_KEY...` o `...no sirve para producción`.

## 8. Probar con curl

Desde tu computador (o la consola de PythonAnywhere):

```bash
API=https://<usuario>.pythonanywhere.com

# Sin token: debe responder 401 (la API está viva y protege el recurso)
curl -i $API/api/ejercicios/

# Registrar e iniciar sesión
curl -s -X POST $API/api/auth/register -H "Content-Type: application/json" \
     -d '{"nombre":"Prueba","email":"prueba@ejemplo.com","password":"Segura.Clave2024"}'
TOKEN=$(curl -s -X POST $API/api/auth/login -H "Content-Type: application/json" \
     -d '{"email":"prueba@ejemplo.com","password":"Segura.Clave2024"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['token'])")

# Catálogo: total 150 (con paginación, 2 elementos)
curl -s "$API/api/ejercicios/?limit=2" -H "Authorization: Bearer $TOKEN"

# Una foto (debe responder 200 y Content-Type image/jpeg)
curl -sI $API/static/ejercicios/Air_Bike/0.jpg
```

Luego cambia la URL base de la app Android a `https://<usuario>.pythonanywhere.com/`.

## 9. Renovar la web app

En el plan gratuito la web app se desactiva si no se renueva. En la pestaña **Web** aparece un
botón para extenderla (del tipo **Run until 1 month from today**). Púlsalo antes de la fecha que
muestra el panel; conviene poner un recordatorio mensual. El plazo exacto y si llega un correo de
aviso son **por verificar** (PythonAnywhere lo ha cambiado con el tiempo). Mientras la cuenta
exista, la base y los archivos se conservan aunque la web app esté desactivada **(por verificar)**.

## 10. Actualizar a una versión nueva

```bash
cd ~/pulseup-backend
git pull
source ~/.virtualenvs/pulseup/bin/activate
pip install -r requirements.txt
```

Después pulsa **Reload** en la pestaña Web. El esquema es aditivo y las semillas son idempotentes:
al arrancar se agregan las tablas y columnas nuevas sin borrar datos. Haz una copia de la base
antes de actualizar:

```bash
cp ~/pulseup-data/pulseup.db ~/pulseup-data/pulseup-$(date +%F).db
```

Si cambian las fotos, vuelve a subir el zip (paso 5) y corre `python -m tools.importar_catalogo`.

## 11. Respaldo y restauración

La base es un único archivo (`~/pulseup-data/pulseup.db`). Haz una copia **antes de cada actualización** y,
mientras el servidor esté en uso, cada semana. Guarda además una copia fuera del servidor (descárgala
desde la pestaña Files de PythonAnywhere).

```bash
cp ~/pulseup-data/pulseup.db ~/pulseup-data/respaldo-$(date +%F).db
```

Para restaurar, copia el respaldo sobre el archivo `pulseup.db` y pulsa **Reload** en la pestaña Web:

```bash
cp ~/pulseup-data/respaldo-AAAA-MM-DD.db ~/pulseup-data/pulseup.db
```

## 12. Volver a una versión anterior (rollback)

Si una actualización falla, vuelve al commit anterior y recarga:

```bash
cd ~/pulseup-backend
git log --oneline -5          # elige el commit anterior
git checkout <hash-del-commit>
```

Después pulsa **Reload** en la pestaña Web. El esquema de la base es aditivo: las tablas o columnas
nuevas que haya creado la versión más reciente quedan sin usarse y no estorban. Si hiciste una copia
antes de actualizar, solo hace falta restaurarla si se dañaron datos. Para volver a la rama normal:
`git checkout main` (o `dev`) y `git pull`.

## 13. Crear el primer SuperAdministrador

Todo usuario nuevo nace con el rol Usuario y no hay un comando para crear administradores. Primero
registra la cuenta desde la app o con curl. Después, en una consola Bash del servidor, asígnale el
rol 3 (SuperAdministrador) sobre la base real:

```bash
cd ~/pulseup-backend
source ~/.virtualenvs/pulseup/bin/activate
python3 - <<'EOF'
import sqlite3, os
db = os.path.expanduser("~/pulseup-data/pulseup.db")
correo = "tu-correo@ejemplo.com"      # el correo con el que te registraste
con = sqlite3.connect(db)
con.execute("INSERT OR IGNORE INTO usuario_rol (id_usuario, id_rol) "
            "SELECT id_usuario, 3 FROM usuario WHERE email = ?", (correo.lower(),))
con.commit()
print(con.execute("SELECT u.email, r.nombre_rol FROM usuario u JOIN usuario_rol ur "
                  "ON ur.id_usuario = u.id_usuario JOIN rol r ON r.id_rol = ur.id_rol "
                  "WHERE u.email = ?", (correo.lower(),)).fetchall())
con.close()
EOF
```

Los roles son 1 Administrador, 2 Usuario y 3 SuperAdministrador. El cambio se aplica de inmediato:
el servidor lee los roles de la base en cada petición. Las cuentas siguientes se administran desde la app.

## 14. Dónde ver los registros (logs)

En PythonAnywhere, en la pestaña Web: **Error log** (excepciones) y **Server log** (accesos). La aplicación
no define un sistema de logs propio; solo emite dos advertencias de configuración y el importador de fotos
escribe `pulseup/static/ejercicios/errores_importacion.log`.

## Referencia de variables

| Variable | En producción | Para qué |
|---|---|---|
| `PULSEUP_ENV` | `production` (wsgi.py la pone si falta) | Activa las reglas de producción |
| `PULSEUP_SECRET_KEY` | Obligatoria, ≥ 32 caracteres | Firma de los tokens JWT |
| `PULSEUP_DB_PATH` | Ruta absoluta recomendada | Archivo SQLite (una relativa se toma desde la raíz del proyecto) |
| `PULSEUP_DEBUG` | Se ignora (siempre apagado) | Debug solo en desarrollo con `1` |
| `PULSEUP_CORS_ORIGINS` | Vacía | Solo si hubiera un cliente web |
| `PULSEUP_TZ` | `America/Bogota` | Qué día es "hoy" |
| `PULSEUP_DESCANSO_MUSCULAR_HORAS` | `48` | Regla de descanso |
