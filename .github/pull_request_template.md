## Resumen

<!-- Qué cambia y por qué, en dos o tres líneas. -->

## Requisito relacionado

<!-- RF, RNF, HU o tarea (por ejemplo: RF-001, RNF-007, HU017, TK001). -->

## Tipo de cambio

- [ ] Funcional
- [ ] Corrección
- [ ] Técnico
- [ ] Documental

## Pruebas

<!-- Comandos ejecutados y su resultado. -->

```
ruff check . --select E9,F63,F7,F82,F401,F811,F841
pip-audit -r requirements.txt --no-deps
python -m pytest -q tests
```

Resultado:

## Capturas o evidencia

<!-- Capturas, respuestas de la API o enlaces a la evidencia. Escribe «No aplica» si no hay. -->

## Riesgos y compatibilidad

<!-- Efectos en la app Android, en los endpoints existentes o en los datos. -->

## Migraciones

- [ ] Sí (describe la migración y si es aditiva)
- [ ] No

## Checklist

- [ ] Lint sin errores (ruff)
- [ ] Pruebas automáticas aprobadas (pytest)
- [ ] Seguridad revisada (pip-audit sin vulnerabilidades; sin secretos en el código)
- [ ] Documentación actualizada (README, CHANGELOG o docs/)
