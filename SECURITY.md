# Política de seguridad

## Versiones con soporte

| Versión | Soporte |
|---|---|
| 1.1.x | Sí |
| Anteriores a 1.1 | No |

## Cómo reportar una vulnerabilidad

No abras un issue público. Usa el reporte privado de GitHub:

1. Entra a la pestaña **Security** de este repositorio.
2. Pulsa **Report a vulnerability**.
3. Describe el problema, los pasos para reproducirlo, el endpoint afectado y el impacto que esperas.

No incluyas tokens, contraseñas ni datos reales de usuarios en el reporte.

## Limitación conocida

**LIM-02 (DOC-03):** el token JWT dura 24 horas fijas y sigue siendo válido tras cambiar la contraseña. No hay cierre de sesión ni revocación de tokens en el servidor. Si el usuario se elimina, su token deja de servir (401), y los roles se leen de la base de datos en cada petición.

Las medidas de seguridad vigentes se describen en la sección «Seguridad de la API» del [README](README.md).
