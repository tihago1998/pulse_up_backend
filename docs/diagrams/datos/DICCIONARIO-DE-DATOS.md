# Diccionario de datos — PulseUp

Base de datos **SQLite** (`pulseup.db`), 15 tablas. Fuente de verdad: `pulseup/core/esquema.py`.
Versión del documento: 2.1 — 29 de noviembre de 2026. Modelo gráfico: [`DAT-01-modelo-entidad-relacion.mmd`](DAT-01-modelo-entidad-relacion.mmd).

![Modelo entidad-relación](DAT-01-modelo-entidad-relacion.png)

**Cómo se crea:** al arrancar, `create_app()` llama a `inicializar_base_de_datos`, que crea el esquema (tablas, índices y columnas añadidas), siembra los roles y el catálogo. Es idempotente: se puede ejecutar muchas veces sin duplicar datos.

**Integridad:** las llaves foráneas están **declaradas**, pero SQLite las aplica solo con `PRAGMA foreign_keys = ON`, que esta aplicación no activa (limitación LIM-11 de DOC-03). El borrado en cascada de un usuario lo hace el código (`usuarios/service.py`, `eliminar_usuario`) en una transacción.

**Validaciones que viven en el código y no en la base:** niveles, objetivos, sexos, ambientes y unidades permitidos; rangos del perfil físico; series 1–10; descanso 0–600 s; duración de rutina 5–240 min; peso 0–500 kg; máximo 20 ejercicios por rutina y por día (`pulseup/core/dominio.py` y servicios).

## Resumen de tablas

| Tabla | Propósito | Clave primaria | Estado |
|---|---|---|---|
| `usuario` | Cuentas | `id_usuario` | En uso |
| `rol` | Roles del sistema | `id_rol` | En uso (semilla: 1 Administrador, 2 Usuario, 3 SuperAdministrador) |
| `usuario_rol` | Roles de cada usuario | (`id_usuario`, `id_rol`) | En uso |
| `perfil_fisico` | Datos físicos del usuario | `id_usuario` | En uso |
| `ejercicio` | Catálogo de 150 ejercicios | `id` | En uso |
| `ejercicio_imagen` | Fotos de cada ejercicio | `id` | En uso |
| `rutina` | Rutinas (plantillas y propias) | `id` | En uso |
| `rutina_ejercicio` | Ejercicios de cada rutina | `id` | En uso |
| `plan_dia` | Rutina asignada a cada día de la semana | `id` | En uso |
| `plan_historial` | Historial del plan (protege el pasado) | `id` | En uso |
| `sesion` | Día marcado como cumplido | `id` | En uso |
| `recomendacion_regla` | Reglas de series, repeticiones y descanso | `id` | En uso (semilla) |
| `referencia_fuerza_ratio` | Razones de fuerza por nivel y sexo | `id` | En uso (semilla) |
| `intento_acceso` | Intentos de inicio de sesión y registro | `id` | En uso (desde PR #22) |
| `habito` | Módulo de hábitos retirado | `id` | **Sin uso** desde TK001; se conserva con sus datos |

## Detalle por tabla

### usuario
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_usuario` | INTEGER | PK, AUTOINCREMENT | Identificador |
| `nombre` | TEXT | NOT NULL | Nombre (1–80 caracteres, validado en código) |
| `email` | TEXT | UNIQUE, NOT NULL | Correo normalizado en minúsculas |
| `password_hash` | TEXT | NOT NULL | Hash scrypt de la contraseña (nunca se devuelve) |

### rol
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_rol` | INTEGER | PK | Identificador |
| `nombre_rol` | TEXT | NOT NULL | Administrador, Usuario o SuperAdministrador |

### usuario_rol
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_usuario` | INTEGER | NOT NULL, FK → usuario, PK compuesta | Usuario |
| `id_rol` | INTEGER | NOT NULL, FK → rol, PK compuesta | Rol |

### perfil_fisico
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id_usuario` | INTEGER | PK, FK → usuario | Un perfil por usuario |
| `fecha_nacimiento` | TEXT | NOT NULL | Edad válida de 14 a 100 años |
| `sexo` | TEXT | NOT NULL, DEFAULT `'no_indica'` | Opcional |
| `peso_kg` | REAL | NOT NULL | 30 a 300 kg |
| `estatura_cm` | REAL | NOT NULL | 100 a 250 cm |
| `nivel` | TEXT | NOT NULL | Nivel de entrenamiento |
| `actualizado_en` | TEXT | NOT NULL | Última actualización |

### ejercicio
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador |
| `nombre` | TEXT | NOT NULL, UNIQUE | Nombre del ejercicio |
| `grupo_muscular` | TEXT | NOT NULL, índice `ix_ejercicio_grupo` | Músculo principal (12 grupos) |
| `musculos_secundarios` | TEXT | NOT NULL, DEFAULT `'[]'` | Lista JSON |
| `equipo` | TEXT | NOT NULL, índice `ix_ejercicio_equipo` | Tipo de equipo (7 tipos) |
| `nivel` | TEXT | NOT NULL | Nivel recomendado |
| `instrucciones` | TEXT | NOT NULL, DEFAULT `'[]'` | Lista JSON |
| Columnas añadidas por migración (opcionales) | | | `musculo_principal`, `mecanica`, `ambientes`, `pasos`, `respiracion`, `errores_comunes`, `variante_facil`, `variante_dificil`, `descanso_seg`, `tipo_recomendacion`, `id_externo` (UNIQUE parcial), `fuente`, `referencia_fuerza`, `recomendacion_override`, `met` (REAL), `codigo_compendio` |

### ejercicio_imagen
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador |
| `ejercicio_id` | INTEGER | NOT NULL, FK → ejercicio | Ejercicio |
| `orden` | INTEGER | NOT NULL, UNIQUE con `ejercicio_id` | Posición de la foto (inicial y final) |
| `url`, `fuente`, `licencia` | TEXT | NOT NULL | Origen y licencia de la foto |
| `autor`, `atribucion` | TEXT | — | Créditos |

### rutina
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador |
| `id_usuario` | INTEGER | FK → usuario (NULL = plantilla del sistema) | Dueño |
| `nombre` | TEXT | NOT NULL; UNIQUE parcial para plantillas (`ux_rutina_plantilla`) | Nombre |
| `descripcion` | TEXT | NOT NULL, DEFAULT `''` | Descripción |
| `objetivo`, `nivel` | TEXT | NOT NULL | Valores permitidos validados en código |
| `duracion_min` | INTEGER | NOT NULL, DEFAULT 45 | Valor guardado (5 a 240) |
| `origen` | TEXT | opcional | `'plan'` si la creó el plan del día |

### rutina_ejercicio
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador |
| `id_rutina`, `id_ejercicio` | INTEGER | NOT NULL, FK | Relación |
| `orden` | INTEGER | NOT NULL, UNIQUE con `id_rutina` | Posición |
| `series` | INTEGER | NOT NULL | 1 a 10 |
| `repeticiones` | TEXT | NOT NULL | Número o rango |
| `descanso_seg` | INTEGER | NOT NULL, DEFAULT 60 | 0 a 600 |
| `peso_kg` | REAL | opcional | 0 a 500 |
| `unidad` | TEXT | NOT NULL, DEFAULT `'repeticiones'` | Repeticiones o tiempo |

### plan_dia
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador |
| `id_usuario` | INTEGER | NOT NULL, FK → usuario | Usuario |
| `dia_semana` | INTEGER | NOT NULL, CHECK entre 1 y 7 | Lunes = 1 |
| `id_rutina` | INTEGER | NOT NULL, FK → rutina, índice | Rutina del día |
| `creado_en` | TEXT | NOT NULL | Informativo |
| | | UNIQUE (`id_usuario`, `dia_semana`) | Un solo plan por día |

### plan_historial
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador |
| `id_usuario` | INTEGER | NOT NULL, FK → usuario | Usuario |
| `dia_semana` | INTEGER | NOT NULL, CHECK entre 1 y 7 | Día |
| `id_rutina` | INTEGER | NOT NULL (sin FK a propósito) | Rutina vigente en ese periodo |
| `nombre_rutina` | TEXT | NOT NULL | Copia del nombre para conservar el pasado |
| `vigente_desde`, `vigente_hasta` | TEXT | `vigente_hasta` NULL = vigente | Periodo |

### sesion
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador |
| `id_usuario` | INTEGER | NOT NULL, FK → usuario | Usuario |
| `fecha` | TEXT | NOT NULL, UNIQUE con `id_usuario` | Día cumplido |
| `id_rutina` | INTEGER | NOT NULL (sin FK a propósito) | Rutina cumplida |
| `completada_en` | TEXT | NOT NULL | Momento del marcado |
| `calorias_aprox` | INTEGER | opcional | Estimación (MET × peso × horas) |

### recomendacion_regla
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador |
| `tipo`, `nivel`, `unidad` | TEXT | NOT NULL; UNIQUE (`tipo`, `nivel`) | Regla por tipo y nivel |
| `reps_min`, `reps_max`, `series_min`, `series_max` | INTEGER | NOT NULL | Rangos recomendados |
| `descanso_seg` | INTEGER | opcional | Descanso |
| `rir`, `dias_semana`, `rpe`, `nota` | TEXT | opcional | Guía complementaria |

### referencia_fuerza_ratio
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador |
| `clave`, `sexo`, `nivel` | TEXT | NOT NULL; UNIQUE (`clave`, `sexo`, `nivel`) | Referencia |
| `ratio` | REAL | NOT NULL | Razón de fuerza sobre el peso corporal |

### intento_acceso
| Columna | Tipo | Restricciones | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador |
| `tipo` | TEXT | NOT NULL | `'login'` o `'registro'` |
| `clave` | TEXT | NOT NULL | Correo normalizado |
| `momento` | REAL | NOT NULL | Segundos UTC |
| | | índice `idx_intento_acceso` (`tipo`, `clave`, `momento`) | Consulta del límite de intentos |

### habito (sin uso)
Columnas: `id`, `id_usuario` (FK), `descripcion`, `categoria`, `fecha`, `completado`. Pertenecía al primer módulo de hábitos, retirado en TK001. Se conserva con sus datos; los endpoints responden 404 (prueba `test_habitos_retirados.py`).

## Política de borrado y retención

- Al eliminar un usuario (solo SuperAdministrador) se borran en una transacción su perfil, plan, historial, sesiones, rutinas propias, roles y el usuario. Nadie puede eliminar su propia cuenta.
- Los intentos de acceso (`intento_acceso`) no se purgan automáticamente; solo cuentan los de la ventana de tiempo vigente.
- Respaldo: copia manual del archivo (ver `docs/DESPLIEGUE.md`, sección 11).
