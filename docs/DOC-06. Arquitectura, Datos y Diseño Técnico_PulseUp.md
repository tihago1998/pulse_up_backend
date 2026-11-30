# DOC-06. Arquitectura, datos y diseño técnico — PulseUp

**PulseUp: aplicación móvil de entrenamiento con plan semanal**

**Elaborado por:** Santiago Varela Peña  
**Instructor:** Richard Betancur  
**Programa:** Tecnología en Análisis y Desarrollo de Software — Ficha 3223873  
**Institución:** Servicio Nacional de Aprendizaje (SENA)  
**Versión:** 1.0 — 29 de noviembre de 2026 (corresponde a la aplicación 1.1.0 y al backend en `dev`)

---

## Contenido

1. [Propósito y alcance](#1-propósito-y-alcance)
2. [Atributos de calidad y restricciones](#2-atributos-de-calidad-y-restricciones)
3. [Contexto del sistema](#3-contexto-del-sistema)
4. [Patrón arquitectónico y tecnologías](#4-patrón-arquitectónico-y-tecnologías)
5. [Vistas de arquitectura](#5-vistas-de-arquitectura)
6. [Componentes y responsabilidades](#6-componentes-y-responsabilidades)
7. [Datos y persistencia](#7-datos-y-persistencia)
8. [API](#8-api)
9. [Seguridad y privacidad](#9-seguridad-y-privacidad)
10. [Errores, registros y verificación](#10-errores-registros-y-verificación)
11. [Ambientes, despliegue y operación](#11-ambientes-despliegue-y-operación)
12. [Calidad técnica y mantenibilidad](#12-calidad-técnica-y-mantenibilidad)
13. [Decisiones arquitectónicas](#13-decisiones-arquitectónicas)
14. [Riesgos técnicos y deuda declarada](#14-riesgos-técnicos-y-deuda-declarada)
15. [Trazabilidad](#15-trazabilidad)

---

## 1. Propósito y alcance

Este documento describe cómo está construido PulseUp **hoy**: componentes, datos, API, seguridad y despliegue. Todo lo que aparece aquí se puede comprobar en el código; lo que no existe se declara como limitación (sección 14). Los requisitos están en DOC-03, las historias en DOC-03 (sección 6) y las pruebas en el plan de calidad.

Los diagramas están en el repositorio del backend, en `docs/diagrams/arquitectura/` y `docs/diagrams/datos/`, como código fuente Mermaid (`.mmd`) y como imagen (`.png`).

## 2. Atributos de calidad y restricciones

| Atributo | Meta | Cómo se logra | Evidencia |
|---|---|---|---|
| Seguridad | Sin fallas críticas conocidas en acceso y datos | Hash scrypt, JWT, roles desde la base, bloqueo por intentos, cabeceras, límite de tamaño, HTTPS | Auditorías de noviembre; pruebas `test_seguridad_*` |
| Mantenibilidad | Cambios sin romper lo existente | Capas rutas, servicio y repositorio; esquema aditivo; semillas idempotentes | 648 pruebas del backend |
| Usabilidad | Mensajes claros en español | Mensajes del servidor en español; estados de carga, vacío, error y sin conexión en la app | 284 pruebas de la app y pruebas en teléfono real |
| Portabilidad | Funcionar en Android 7.0 o superior | minSdk 24, targetSdk 37 | Compilación 1.1.0 |
| Costo | Cero costo de operación | SQLite y plan gratuito de PythonAnywhere | `docs/DESPLIEGUE.md` |

**Restricciones:** una sola persona desarrolla (el segundo integrante se retiró en noviembre de 2026); plazo hasta el 1 de diciembre de 2026; alojamiento gratuito de un solo proceso; sin tienda de aplicaciones.

## 3. Contexto del sistema

![ARQ-01 · Contexto del sistema](diagrams/arquitectura/ARQ-01-contexto.png)

| Actor o sistema | Tipo | Relación con PulseUp |
|---|---|---|
| Usuario | Persona | Entrena, arma su plan y marca cada día en la app |
| Administrador y SuperAdministrador | Persona | Administran usuarios y roles desde la app |
| App Android | Sistema propio | Cliente móvil nativo |
| API REST | Sistema propio | Reglas de negocio y datos |
| PythonAnywhere | Externo | Aloja la API con HTTPS |
| GitHub | Externo | Código, pull requests y Releases del APK |
| free-exercise-db | Externo | Origen de las fotos del catálogo (importadas una vez) |
| YouTube | Externo | Destino de los enlaces de la sección Bienestar |

**Límites:** la app no calcula reglas críticas (el servidor valida y decide); la API no conoce la interfaz; los videos y enlaces se abren fuera de PulseUp.

## 4. Patrón arquitectónico y tecnologías

**Patrón:** cliente–servidor. La app Android (capas `presentation`, `domain`, `data`) consume una API REST en capas (`routes`, `service`, `repository`) sobre una base SQLite. Alternativas evaluadas: servidor sin estado con base en la nube (descartado por costo y complejidad) y aplicación solo local (descartada porque el plan, el catálogo y los roles viven en el servidor).

| Capa | Tecnología y versión |
|---|---|
| App | Kotlin, Jetpack Compose, ViewModel y StateFlow, Retrofit y converter-gson 2.11.0 (Gson 2.10.1), OkHttp, Coil (fotos con caché) |
| API | Python (3.14 en desarrollo), Flask 3.1.3, Werkzeug 3.1.8, PyJWT 2.13.0, python-dotenv 1.2.4, gunicorn 26.2.0 en `requirements.txt` |
| Base de datos | SQLite (módulo `sqlite3` de la biblioteca estándar) |
| Pruebas | pytest 9.1.1 (backend); pruebas unitarias de Android (app) |
| Control de versiones | Git y GitHub, ramas `dev` y `main`, pull requests |

## 5. Vistas de arquitectura

### 5.1 Contenedores

![ARQ-02 · Contenedores](diagrams/arquitectura/ARQ-02-contenedores.png)

La app se organiza en cuatro paquetes: `presentation` (pantallas Compose con ViewModel), `domain` (modelos y reglas de la app, por ejemplo la semana y el progreso), `data` (Retrofit, repositorios, mapeadores y sesión en memoria) y `di` (fábrica de dependencias). La sección Bienestar guarda solo la última hora de sueño en SharedPreferences del teléfono.

### 5.2 Componentes del backend

![ARQ-03 · Componentes del backend](diagrams/arquitectura/ARQ-03-componentes-backend.png)

### 5.3 Secuencias principales

Diagramas de secuencia vigentes (carpeta `docs/diagrams/secuencia/`): SEQ-01 registro, SEQ-02 inicio de sesión (con bloqueo por intentos), SEQ-03 administrar usuarios, SEQ-04 explorar el catálogo, SEQ-05 recomendación personalizada, SEQ-06 agregar un ejercicio al plan, SEQ-07 editar el plan del día, SEQ-08 crear una rutina y asignarla, SEQ-09 marcar el día cumplido y la racha. También hay 8 diagramas de actividad, 2 BPMN y el diagrama de casos de uso general.

### 5.4 Reglas de calidad de los diagramas

Cada diagrama tiene su fuente versionada junto a la imagen, usa nombres del dominio y se revisó contra el código en la versión 2.1. Los diagramas del primer módulo de hábitos están en `docs/diagrams/historico/` y se declaran como no vigentes.

## 6. Componentes y responsabilidades

| Componente | Responsabilidad | Depende de |
|---|---|---|
| `auth` | Registro, inicio de sesión, límite de intentos, política de contraseñas | `core.security`, base |
| `usuarios` | Perfil, cambio de contraseña, administración de usuarios y roles | `core.auth`, base |
| `ejercicios` | Catálogo con filtros, paginación opcional, detalle, créditos de fotos | `recomendaciones`, `calorias`, base |
| `rutinas` | Plantillas del sistema y rutinas propias | base |
| `plan` | Plan semanal, aviso de descanso de 48 h, calendario, cumplimiento, racha, historial | `rutinas`, `calorias`, base |
| `perfil_fisico` | Datos físicos con validación de rangos | base |
| `recomendaciones` | Series, repeticiones, descanso y peso sugerido (Epley) | `perfil_fisico`, base |
| `calorias` | Calorías aproximadas (solo servicio) | — |
| `core` | Hash y JWT, decoradores de acceso, errores, cabeceras, CORS, esquema y semillas | — |

**Reglas de separación:** las rutas no contienen SQL; el SQL vive solo en los repositorios y siempre con parámetros; las reglas de negocio viven en los servicios; las respuestas de error salen de un único manejador.

## 7. Datos y persistencia

![DAT-01 · Modelo entidad-relación](diagrams/datos/DAT-01-modelo-entidad-relacion.png)

- **Motor:** SQLite, un archivo (`pulseup.db`). 15 tablas, de las cuales 14 están en uso y `habito` se conserva sin uso desde TK001.
- **Diccionario de datos completo:** `docs/diagrams/datos/DICCIONARIO-DE-DATOS.md` (tipos, claves, restricciones, índices y validaciones).
- **Creación desde cero:** al arrancar, la aplicación crea el esquema, siembra los roles y el catálogo (150 ejercicios, 7 rutinas plantilla, 21 reglas de recomendación, 39 proporciones de fuerza y MET de los 150 ejercicios). Es idempotente. Las fotos se registran aparte con `python -m tools.importar_catalogo`.
- **Migraciones:** aditivas en `pulseup/core/esquema.py` (`CREATE ... IF NOT EXISTS` y `ALTER TABLE ADD COLUMN`), sin herramienta externa (ADR-001).
- **Integridad:** llaves foráneas declaradas; **SQLite no las aplica porque `PRAGMA foreign_keys` está apagado** (LIM-11). El borrado en cascada de un usuario lo hace el servicio en una transacción. Restricciones activas: claves primarias, `UNIQUE` (correo, nombre de ejercicio, un plan por usuario y día, una sesión por usuario y fecha) y `CHECK` del día de la semana (1 a 7).
- **Datos semilla:** archivos JSON en `pulseup/seeds/`, sin datos personales.
- **Retención y borrado:** ver el final del diccionario de datos.
- **Respaldo y recuperación:** copia manual del archivo `.db` antes de cada actualización y restauración por copia (`docs/DESPLIEGUE.md`, secciones 11 y 12).

## 8. API

La API es REST con JSON. Hay 32 endpoints propios más la ruta de archivos estáticos (`/static`, fotos del catálogo). Excepto registro, inicio de sesión y `/static`, todos exigen `Authorization: Bearer <token>`.

| Grupo | Endpoints | Acceso |
|---|---|---|
| Autenticación | `POST /api/auth/register`, `POST /api/auth/login`, `PUT /api/auth/change-password` | Registro y login públicos; cambio de contraseña con token |
| Usuarios | `GET /api/users/`, `GET /api/users/stats`, `PUT /api/users/<id>/roles` | Administrador o SuperAdministrador |
| | `DELETE /api/users/<id>` | SuperAdministrador |
| | `GET` y `PUT /api/users/profile` | Cualquier usuario autenticado |
| Catálogo | `GET /api/ejercicios/`, `/filtros`, `/creditos`, `/<id>`, `/<id>/recomendacion` | Autenticado |
| Rutinas | `GET` y `POST /api/rutinas/`; `GET` y `DELETE /api/rutinas/<id>` | Autenticado; solo plantillas y rutinas propias |
| Plan | `GET /api/plan/`, `PUT` y `DELETE /api/plan/<dia>`, `GET /api/plan/previsualizar`, `POST`, `PUT` y `DELETE` de `/api/plan/<dia>/ejercicios[/<item_id>]`, `POST /api/plan/validar`, `POST /api/plan/completar`, `GET /api/plan/incumplidos` | Autenticado |
| Calendario | `GET /api/calendario/` | Autenticado |
| Perfil físico | `GET`, `PUT` y `DELETE /api/perfil-fisico/` | Autenticado |

**Contrato de error:** `{"error": "<mensaje en español>"}`, con campos adicionales cuando aplica (`reglas_incumplidas`, `conflictos`). Códigos usados: 200, 201, 400, 401, 403, 404, 405, 409, 413, 429 y 500. **Validación de entradas** en servicios y `core/validacion.py`; los cuerpos que no son un objeto JSON se rechazan con 400. Inconsistencia conocida: un día fuera de 1 a 7 responde 400 en unos endpoints y 404 en otro (LIM-07). La API no tiene paginación obligatoria: el catálogo se pagina solo si se pide (`limit`, `offset` o `formato=paginado`).

**Documentación de la API:** tablas en el `README.md` del backend y la lista anterior. No existe un archivo OpenAPI (LIM-13).

**Integraciones:** no hay eventos ni mensajería. Las únicas integraciones externas son las fotos de free-exercise-db (importadas una vez) y los enlaces de YouTube abiertos desde la app.

## 9. Seguridad y privacidad

| Control | Implementación |
|---|---|
| Contraseñas | Hash scrypt (Werkzeug); nunca se devuelven. Política: 8 a 64 caracteres, mayúscula, minúscula, número, carácter especial, sin espacios y sin la parte local del correo |
| Sesión | JWT HS256 de 24 horas con `exp`, `id_usuario` y `roles`; clave obligatoria en producción (mínimo 32 caracteres, rechaza la de ejemplo) |
| Autorización | Decoradores en el servidor; el usuario y sus roles se leen de la base en cada petición; un Administrador no modifica a otros administradores ni asigna SuperAdministrador; no se deja sin roles a un usuario ni sin SuperAdministrador al sistema; nadie elimina su propia cuenta |
| Fuerza bruta | 5 fallos en 10 minutos bloquean el correo 5 minutos (429), aunque la contraseña sea correcta; registro limitado a 10 intentos por hora por correo; tiempo constante en login con correo inexistente |
| Entradas | SQL con parámetros; límite de cuerpo de 64 KB (413); validación de nombre y correo; correo normalizado |
| Transporte y cabeceras | HTTPS forzado en el servidor; `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` en `/api` y `Strict-Transport-Security` bajo HTTPS; CORS apagado por defecto |
| Secretos | Variables de entorno (`.env` fuera de Git, `.env.example` con marcadores); `.gitignore` excluye `.env`, bases de datos y fotos |
| App | `allowBackup` desactivado con reglas de exclusión; sin R8 activado (deuda declarada) |
| Datos personales | La encuesta del proyecto es anónima; el servidor guarda nombre, correo, hash y perfil físico del usuario; Bienestar no envía datos al servidor |

**No implementado (se declara):** cierre de sesión y revocación de tokens en el servidor (LIM-02), límite por IP, refresh token, `PRAGMA foreign_keys` (LIM-11) y comprobación automática de vulnerabilidades de dependencias.

## 10. Errores, registros y verificación

- **Errores:** las excepciones de la aplicación (`ErrorApp`: 400, 401, 403, 404, 409, 429) se convierten en JSON en un manejador central; los errores 404, 405, 413 y 500 también devuelven JSON y no exponen trazas.
- **Registros (logs):** no hay configuración propia de logging; en producción se consultan el Error log y el Server log de PythonAnywhere (`docs/DESPLIEGUE.md`, sección 14).
- **Verificación de vida:** no existe `/health` (LIM-13). La prueba de vida documentada es `GET /api/ejercicios/` sin token, que debe responder 401.
- **Auditoría:** no hay bitácora de acciones; los intentos de acceso quedan en `intento_acceso`.

## 11. Ambientes, despliegue y operación

![ARQ-04 · Despliegue](diagrams/arquitectura/ARQ-04-despliegue.png)

| Ambiente | Descripción |
|---|---|
| Desarrollo | Computador del desarrollador; `python app.py`; base local; URL de la API configurable en la app (debug) |
| Producción | PythonAnywhere (plan gratuito), `wsgi.py`, `PULSEUP_ENV=production`, HTTPS forzado, base en `~/pulseup-data/pulseup.db` |

No existe un ambiente de pruebas separado: las pruebas automáticas usan una base temporal por prueba. **Configuración por ambiente:** variables `PULSEUP_ENV`, `PULSEUP_SECRET_KEY`, `PULSEUP_DB_PATH`, `PULSEUP_HOST`, `PULSEUP_PORT`, `PULSEUP_DEBUG`, `PULSEUP_CORS_ORIGINS`, `PULSEUP_TZ` y `PULSEUP_DESCANSO_MUSCULAR_HORAS`.

**Despliegue y actualización:** `git pull`, instalar dependencias y pulsar *Reload* (guía en `docs/DESPLIEGUE.md`). **Rollback:** `git checkout` del commit anterior y *Reload* (sección 12 de la guía; no hay etiquetas de versión en el backend). **Continuidad:** copia manual de la base, guardada además fuera del servidor. **Distribución de la app:** APK firmado en GitHub Releases (v1.1.0), con un código QR al enlace de la última versión.

## 12. Calidad técnica y mantenibilidad

- **Repositorios:** `pulse_up_backend` (API y documentación) y `pulseup_adroid_studio` (app). Ramas `dev` (integración) y `main` (estable); trabajo en ramas `feature/`, `fix/`, `docs/` con pull request hacia `dev` (CONTRIBUTING.md). El historial muestra 20 pull requests fusionados en el backend y 30 en la app, entre septiembre y noviembre de 2026.
- **Pruebas:** 648 en el backend (pytest) y 284 en la app; no se mide cobertura (limitación).
- **Automatización:** no hay integración continua ni configuración de lint (LIM-13).
- **Deuda técnica declarada:** ver sección 14.

## 13. Decisiones arquitectónicas

El registro completo está en `docs/adr/registro-de-decisiones.md` (ADR-001 a ADR-012). Resumen: SQLite con esquema aditivo; backend en capas; JWT sin revocación; roles leídos de la base; límite de intentos en la base; zona horaria única; calorías con MET; recomendación con Epley; fotos fuera de Git; retiro de hábitos; Bienestar sin servidor; distribución por GitHub Releases.

## 14. Riesgos técnicos y deuda declarada

| ID | Riesgo o deuda | Efecto | Estado y contingencia |
|---|---|---|---|
| RT-01 | Llaves foráneas no aplicadas por SQLite | Datos huérfanos si se borra fuera del servicio | Borrado en cascada en código; mejora: activar el PRAGMA y probar |
| RT-02 | Sin revocación de tokens | Un token sigue valiendo 24 h tras cambiar la contraseña | Aceptado; mejora: versión de token por usuario |
| RT-03 | Sin integración continua ni lint | Posibles regresiones sin aviso | 648 y 284 pruebas locales; mejora: GitHub Actions |
| RT-04 | Sin health check ni logging propio | Diagnóstico lento | Prueba de vida por 401 y logs de PythonAnywhere |
| RT-05 | Primer SuperAdministrador por SQL | Operación manual | Procedimiento en `docs/DESPLIEGUE.md`, sección 13 |
| RT-06 | Plan gratuito de PythonAnywhere (un proceso, renovación mensual) | Caída si se olvida renovar | Renovar con «Run until 1 month from today»; respaldo manual |
| RT-07 | Tabla `habito` sin uso | Código residual | TK004 |
| RT-08 | R8/minify desactivado en la app | APK más grande y sin ofuscación | Aceptado para esta entrega |
| RT-09 | Clave JWT de una versión inicial en el historial de Git | Falsificación si un servidor la usó | No sirve en producción con la configuración actual; rotar la clave si hubiera dudas |
| RT-10 | Una versión anterior de un documento con datos de encuestados en el historial | Datos personales visibles en el historial público | Versión actual anonimizada; limpieza del historial planeada después de la sustentación |

## 15. Trazabilidad

| Requisito | Componente | Evidencia de prueba |
|---|---|---|
| RF-001 Registro e inicio de sesión | `auth`, `usuarios` | `test_contrato_auth.py`, `test_politica_contrasena.py`, `test_seguridad_limite_intentos.py` |
| RF-002 Roles y administración | `usuarios`, `core.auth` | `test_contrato_usuarios.py`, `test_seguridad_roles.py`, `test_seguridad_sesion.py` |
| RF-003 Catálogo | `ejercicios` | `test_ejercicios.py`, `test_catalogo_ampliado.py` |
| RF-004 y RF-005 Perfil físico y recomendación | `perfil_fisico`, `recomendaciones` | `test_perfil_fisico.py`, `test_recomendaciones.py` |
| RF-006 Rutinas | `rutinas` | `test_rutinas.py` |
| RF-007 a RF-009 Plan, descanso, calendario y racha | `plan` | `test_plan.py`, `test_plan_ejercicios.py`, `test_historial_plan.py`, `test_calendario.py` |
| RF-017 Calorías | `calorias` | `test_calorias.py` |
| RF-016 Bienestar | App (sin API) | Pruebas unitarias de la app y prueba en teléfono real |
| RNF-001 Seguridad | `core`, `auth` | `test_seguridad_*.py` (cabeceras, cuerpo, entrada, correo, validación, tiempo de login) |
| RNF-006 Zona horaria | `core.tiempo` | `test_zona_horaria.py` |

**Criterios de aprobación técnica:** los diagramas coinciden con el código (revisados en la versión 1.0 de este documento contra el esquema, las rutas y las pruebas del backend en `dev`); las limitaciones están declaradas; las pruebas pasan (648 de 648 el 29 de noviembre de 2026 en el backend).

| Versión | Fecha | Descripción | Responsable |
|---|---|---|---|
| 1.0 | 29 de noviembre de 2026 | Creación del documento a partir del código real, con diagramas de contexto, contenedores, componentes, despliegue y modelo de datos | Santiago Varela Peña |
