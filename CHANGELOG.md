# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).
El proyecto sigue [SemVer](https://semver.org/lang/es/).

## [Unreleased]

### Added

- Registro e inicio de sesión con JWT.
- Roles: Administrador, Usuario y SuperAdministrador.
- Administración de usuarios: listar, cambiar rol, eliminar y estadísticas.
- Módulo de perfil: editar datos y cambiar contraseña.
- Catálogo de 48 ejercicios (filtros por músculo, equipo y nivel) y 7 rutinas plantilla.
- Rutinas propias: crear, ver y eliminar.
- Plan semanal (`/api/plan/`): asignar, reemplazar y quitar la rutina de cada día.
- Regla de descanso muscular de 48 h al armar el plan (semana circular, grupos exentos y
  solo grupos principales) y `POST /api/plan/validar` para comprobarla sin guardar.
- `POST /api/plan/completar`: marcar como cumplida la rutina de hoy, sin recuperar días perdidos.
- Calendario mensual (`/api/calendario/`) con estados cumplido, pendiente, incumplido y descanso, y racha.
- `GET /api/plan/incumplidos` con los días recientes sin cumplir (base de la notificación del Sprint 2).
- Variables `PULSEUP_TZ` (zona horaria, `America/Bogota`) y `PULSEUP_DESCANSO_MUSCULAR_HORAS` (`48`).
- Perfil físico (`/api/perfil-fisico/`): ver, guardar (crea o reemplaza) y borrar la fecha de
  nacimiento, sexo, peso, estatura y nivel, con la edad calculada en hora de Colombia y
  validación de rangos. Al eliminar un usuario se borra también su perfil físico.
- Catálogo ampliado a 150 ejercicios de gimnasio, casa y calistenia
  (`pulseup/seeds/catalogo_seleccion.json`), con pasos, respiración, errores comunes,
  variantes y descanso en español. Los 48 existentes se actualizan sin cambiar su id.
- Fotos de posición inicial y final de free-exercise-db: tabla `ejercicio_imagen` e importador
  idempotente `python -m tools.importar_catalogo`; Flask las sirve en `/static/ejercicios/`.
- `GET /api/ejercicios/`: filtro `ambiente`, `total` y paginación opcional (`limit`, `offset`,
  `items`) sin cambiar la respuesta de siempre. El detalle añade pasos, fotos,
  `recomendacion` y `recomendacion_motivo`.
- `GET /api/ejercicios/creditos` con fuentes, licencias y atribuciones de las fotos, y
  `ambientes` en `GET /api/ejercicios/filtros`.
- Recomendación personalizada por ejercicio según el nivel y el perfil físico: series,
  repeticiones (o segundos / minutos), descanso, RIR, días y RPE para cardio, y peso estimado
  (Epley con el punto medio del rango + 2 repeticiones en reserva, ajuste por edad, tope de
  113 kg, redondeo a 2.5 kg) en los 7 ejercicios con
  `referencia_fuerza`. Reglas y proporciones editables en
  `pulseup/seeds/recomendaciones_reglas.json` (tablas `recomendacion_regla` y
  `referencia_fuerza_ratio`). Nuevo `GET /api/ejercicios/<id>/recomendacion`.
- Ejercicios del catálogo directamente en un día del plan: `POST /api/plan/<dia>/ejercicios`,
  `PUT` y `DELETE /api/plan/<dia>/ejercicios/<item_id>`, con valores por defecto tomados de la
  recomendación personalizada, copia automática de rutinas compartidas (`rutina_copiada`) y
  limpieza de la rutina del plan cuando queda vacía. `GET /api/plan/` añade `ejercicios` a
  cada día.
- `GET /api/plan/previsualizar?ejercicio_id=N` o `?rutina_id=N`: avisos de 48 h para los 7
  días antes de elegir. `PUT /api/plan/<dia>` devuelve también `avisos`.
- Columnas opcionales `peso_kg` y `unidad` (`repeticiones | segundos | minutos`) en
  `rutina_ejercicio`, aceptadas y devueltas por `/api/rutinas/`, y `origen` en `rutina`
  (`plan` para las rutinas creadas por el plan). Migración aditiva.
- Documentación actualizada: acta, interesados, requisitos e historias de usuario, y diagramas de
  actividad, secuencia, casos de uso y BPMN alineados con la implementación.
- README en las carpetas de diagramas para ver las imágenes directamente en GitHub.
- Calorías aproximadas (kcal = MET × peso corporal real × horas, redondeadas a múltiplos de 5,
  mínimo 5; null sin perfil físico o sin MET). Columnas `ejercicio.met`, `ejercicio.codigo_compendio`
  y `sesion.calorias_aprox` (migración aditiva) y semilla idempotente
  `pulseup/seeds/met_ejercicios.json` con el MET y el código del Compendium of Physical Activities
  2024 de los 150 ejercicios (los que no tienen fila exacta quedan con `verificado: false`).
- `GET /api/ejercicios/` (con y sin paginación): `recomendacion_resumen` en cada ejercicio (nivel,
  series, repeticiones, unidad, peso, descanso, calorías y precaución) para el perfil del usuario, y
  `recomendacion_motivo` y `calorias_nota` arriba. El filtro `?nivel=` se mantiene.
- Bloque `recomendacion` del detalle (y `GET /api/ejercicios/<id>/recomendacion`): `calorias_aprox`,
  `calorias_nota` y `precaucion` (ejercicio avanzado para un usuario principiante).
- `GET /api/plan/`: `calorias_aprox` en cada ejercicio con sus valores reales y `calorias_dia_aprox`
  en cada día. `POST /api/plan/completar` guarda y devuelve las calorías del día, y
  `GET /api/calendario/` las muestra en los días cumplidos.
- Preparación para producción (PythonAnywhere): `PULSEUP_ENV` (`development` | `production`). En
  producción `PULSEUP_SECRET_KEY` es obligatoria (mínimo 32 caracteres, sin claves de ejemplo) y
  debug siempre apagado; en desarrollo, sin clave, se usa una de desarrollo con advertencia. Debug
  solo con `PULSEUP_DEBUG=1`. Ruta de la base con `PULSEUP_DB_PATH` (`PULSEUP_DB_NAME` sigue
  funcionando). CORS opcional con `PULSEUP_CORS_ORIGINS` (vacío = sin cabeceras CORS).
- `wsgi.py` con `application` para servidores WSGI, `tools/empaquetar_fotos.py` (zip de las fotos
  para subirlas a mano, ignorado por git) y guía `docs/DESPLIEGUE.md`.

### Changed

- Reorganización por capas (routes → service → repository) sin cambiar los endpoints.
- `app.py` expone `app = create_app()`; la base de datos se inicializa al arrancar.
- Al eliminar un usuario también se eliminan su plan semanal y sus sesiones.
- `DELETE /api/rutinas/<id>` responde 409 si la rutina está en el plan semanal.
- La regla de descanso de 48 h ya no bloquea: `PUT /api/plan/<dia>` guarda siempre y
  devuelve los choques en `avisos` en lugar de responder 409. `POST /api/plan/validar` no cambia.
- Nueva dependencia `tzdata` para que las zonas horarias funcionen en Windows.
- Política de contraseñas seguras en `POST /api/auth/register` y en la contraseña nueva de
  `PUT /api/auth/change-password`: 8 a 64 caracteres, mayúscula, minúscula, número y carácter
  especial, sin espacios y sin la parte del correo antes de la @ (si tiene 4 o más caracteres).
  Si no se cumple responde 400 con `error` (todas las reglas incumplidas en una frase) y
  `reglas_incumplidas` (códigos). El login no cambia: las contraseñas existentes siguen sirviendo.

### Removed

- Módulo de hábitos (TK001): ya no existen `/api/habitos/` (listar y registrar),
  `/api/habitos/<id>/completado` ni `/api/habitos/resumen`; ahora responden 404. La app
  Android dejó de usarlos. La tabla `habito` se conserva sin uso, con sus datos, y podrá
  eliminarse en una migración futura. Al eliminar un usuario se siguen borrando sus filas.

### Fixed

- Historial del plan semanal (`plan_historial`): el calendario, la racha y los incumplidos
  usan la rutina vigente en cada fecha. Quitar o cambiar un día ya no convierte en
  descanso los incumplidos anteriores. Los planes existentes se migran solos al arrancar.

### Security

- La clave de los tokens JWT ya no está escrita en el código: se lee de la variable de entorno `PULSEUP_SECRET_KEY`.
- Límite de intentos guardado en la base (tabla `intento_acceso`, se crea sola al arrancar):
  5 logins fallidos en 10 minutos bloquean ese correo 5 minutos (429 `Demasiados intentos...`),
  también si el correo no existe; un login correcto reinicia el contador. Registro: 10 intentos
  por hora por correo.
- Cada petición con token comprueba en la base que el usuario exista (si no, 401 `Sesión no
  válida`) y usa sus roles actuales, no los del token: quitar un rol o eliminar una cuenta
  aplica al instante. El token exige `exp`, `id_usuario` y `roles`.
- El correo se guarda en minúsculas y se compara sin distinguir mayúsculas en registro, perfil y
  login (409 si ya existe con otras mayúsculas). Las cuentas antiguas con mayúsculas siguen
  entrando y no se modifican.
- Nombre (1 a 80 caracteres, no solo números) y correo (5 a 254, `algo@algo.algo`) se validan
  en registro y edición de perfil (400).
- Cuerpo máximo de 64 KB (413 en JSON). Un cuerpo JSON que no es objeto responde 400 `El cuerpo
  debe ser un objeto JSON`, y un login con correo o contraseña que no son texto, 401; antes
  ambos daban 500.
- El login con correo inexistente tarda lo mismo que con uno registrado (hash ficticio).
- `PUT /api/users/<id>/roles` no acepta una lista vacía ni quitar el rol al último
  SuperAdministrador (400).
- Cabeceras `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`,
  `Cache-Control: no-store` en `/api` y `Strict-Transport-Security` cuando la petición llega por
  https.
- `.gitignore` cubre `.env.*` (salvo `.env.example`), `*.sqlite`, `*.db-journal`, `*.db-wal` y
  `*.db-shm`.

## [1.1.0] - 2026-12-08

### Added

- Integración continua con GitHub Actions (`.github/workflows/ci.yml`): en cada pull request y en
  cada push a `dev` o `main` ejecuta ruff, pip-audit y pytest con Python 3.12 (#25).
- Documentos DOC-05 (Plan de calidad y pruebas), DOC-08 (Matriz de trazabilidad), DOC-09
  (Informe de cierre) y DOC-10 (Declaración de uso de IA) en `docs/` (#26).

### Changed

- `docs/README.md`: el índice de documentos enlaza DOC-05, DOC-08, DOC-09 y DOC-10 (#26).

### Security

- Actualización de dependencias por vulnerabilidades conocidas: PyJWT 2.13.0 → 2.15.1 y
  Werkzeug 3.1.8 → 3.1.9 (#24).
