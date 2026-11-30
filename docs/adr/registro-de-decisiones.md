# Registro de decisiones arquitectónicas (ADR) — PulseUp

Cada decisión indica el contexto, lo decidido y sus consecuencias. Estado de todas: **Aceptada**. Versión 2.1 — 29 de noviembre de 2026.

## ADR-001 · SQLite con esquema aditivo, sin herramienta de migraciones
- **Contexto:** proyecto académico con un solo servidor gratuito y un solo desarrollador.
- **Decisión:** usar SQLite y un esquema que se crea y se amplía solo al arrancar (`CREATE ... IF NOT EXISTS` y `ALTER TABLE ADD COLUMN`), con semillas idempotentes.
- **Consecuencias:** instalación sin pasos extra y sin pérdida de datos al actualizar; no hay historial formal de migraciones ni forma de deshacerlas. Revertir el código deja columnas nuevas sin usar, que no estorban.

## ADR-002 · Backend en capas (rutas, servicio, repositorio)
- **Contexto:** se necesitaba probar la lógica sin depender de HTTP ni de SQL.
- **Decisión:** cada módulo separa `routes` (HTTP), `service` (reglas) y `repository` (SQL con parámetros).
- **Consecuencias:** 648 pruebas automáticas sobre el contrato y las reglas; más archivos por módulo.

## ADR-003 · JWT sin refresh ni revocación
- **Contexto:** app móvil con una sola API y sesiones cortas.
- **Decisión:** token JWT HS256 de 24 horas, sin refresh token ni cierre de sesión en el servidor.
- **Consecuencias:** simple y sin estado; un token sigue válido hasta vencer aunque se cambie la contraseña (LIM-02). Mejora futura: lista de revocación o versión de token por usuario.

## ADR-004 · Usuario y roles leídos de la base en cada petición
- **Contexto:** la auditoría de seguridad mostró que confiar en el rol que viaja en el token permitía usar privilegios retirados.
- **Decisión:** `requiere_token` valida el token y consulta en la base si el usuario existe y cuáles son sus roles actuales.
- **Consecuencias:** los cambios de rol y las eliminaciones se aplican de inmediato; una consulta adicional por petición.

## ADR-005 · Límite de intentos guardado en la base
- **Contexto:** se necesitaba frenar la adivinanza de contraseñas sin infraestructura adicional.
- **Decisión:** tabla `intento_acceso`: 5 fallos en 10 minutos bloquean el correo 5 minutos (429); el registro permite 10 intentos por hora por correo.
- **Consecuencias:** funciona con varios procesos y sobrevive reinicios; no limita por IP y la tabla crece sin purga.

## ADR-006 · Una sola zona horaria: America/Bogota
- **Contexto:** «hoy» define cumplimiento, racha y calendario.
- **Decisión:** el servidor decide el día con `PULSEUP_TZ` (por defecto America/Bogota).
- **Consecuencias:** resultados consistentes entre usuarios; la app usa la fecha del teléfono para mostrar (LIM-08).

## ADR-007 · Calorías aproximadas con MET
- **Contexto:** los encuestados pidieron un contador de calorías, y no había un módulo de alimentación.
- **Decisión:** calorías = MET × peso × horas, con el MET de cada ejercicio (Compendio de Actividades Físicas), mostradas como estimación.
- **Consecuencias:** referencia simple y explicable; no sustituye una medición.

## ADR-008 · Recomendación de peso con la fórmula de Epley
- **Contexto:** se quería sugerir cargas según nivel y cuerpo sin pedir datos que el usuario no conoce.
- **Decisión:** 1RM estimado = razón por nivel y sexo × peso corporal (tope 113 kg); peso sugerido con Epley; ajustes por edad; redondeo a 2,5 kg.
- **Consecuencias:** sugerencias prudentes y reproducibles; es una guía, no una prescripción.

## ADR-009 · Fotos del catálogo fuera de Git
- **Contexto:** 284 fotos (≈ 17 MiB) de free-exercise-db (Unlicense).
- **Decisión:** no versionarlas; se importan con `tools/importar_catalogo.py` y se suben empaquetadas al servidor.
- **Consecuencias:** repositorio liviano; la instalación requiere un paso extra (ver DESPLIEGUE.md).

## ADR-010 · Retiro del módulo de hábitos
- **Contexto:** la primera versión mezclaba ejercicio, alimentación y sueño; los encuestados señalaron el ejercicio como el hábito más difícil.
- **Decisión:** retirar los hábitos (TK001) y concentrar el producto en el entrenamiento con plan semanal; conservar la tabla `habito` por trazabilidad.
- **Consecuencias:** producto más claro y verificable; la tabla sin uso queda como deuda (TK004).

## ADR-011 · Sección Bienestar sin servidor
- **Contexto:** se quería aportar sueño y enlaces sin registrar datos de salud.
- **Decisión:** calculadora de sueño, consejos y videos funcionan solo en la app; solo se guarda la última hora elegida en el dispositivo.
- **Consecuencias:** no hay datos personales de salud en el servidor; no hay seguimiento de horas dormidas.

## ADR-012 · Distribución del APK por GitHub Releases
- **Contexto:** no se publica en Google Play.
- **Decisión:** APK firmado en Releases (v1.1.0) con un código QR al enlace «latest»; la misma llave que la versión 1.0.1.
- **Consecuencias:** instalación directa; el teléfono pide permitir fuentes desconocidas y no hay actualización automática.
