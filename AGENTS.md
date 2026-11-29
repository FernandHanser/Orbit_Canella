# AGENTS.md — ORBIT Canella

Contexto para cualquier agente de código (Claude Code, Codex, Cursor, opencode). Todo en español.

## El proyecto

Hub Flask de automatizaciones contables de Canella, monolito modular: `app/core/` (núcleo),
`app/integraciones/` (sistemas externos compartidos), `app/modulos/<id>/` (una carpeta por
automatización). Resumen: [docs/overview.md](docs/overview.md).

## Leer antes de cambiar algo

1. [docs/constitution.md](docs/constitution.md): los 6 principios innegociables.
2. [CLAUDE.md](CLAUDE.md): reglas operativas del repositorio (dependencias, convivencia, tablas,
   plantillas, tareas, configuración, Git). Valen para cualquier agente, no solo Claude.
3. [docs/MAPA.md](docs/MAPA.md) y [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md).
4. La spec del cambio en `specs/NNN-nombre/` y la guía del módulo (tabla «Guías» del README).

## Comandos

```bash
git fetch origin && git log dev..origin/dev   # primero de cada sesión
python -m pytest                              # todas las pruebas, en segundos
python -m pytest tests/test_arquitectura.py   # reglas de arquitectura
python -m pytest --e2e tests/e2e              # navegador (Playwright), a propósito
python -m tests.e2e.servidor                  # ver pantallas sin la base real (:5057)
flask --app wsgi db migrate -m "<id>: qué cambia"   # revisar siempre el archivo generado
python -m graphify update .                   # regenerar el grafo tras cambiar código
```

## Flujo de trabajo: Spec-Driven Development

Primero se acuerda **qué y por qué** (spec), luego **cómo** (plan), se divide en tareas y solo al
final se escribe código, validando contra la spec. La spec es la fuente de verdad.

| Fase | Resultado |
|---|---|
| Spec | `specs/NNN-nombre/spec.md`: RF-n en notación EARS, casos límite, fuera de alcance, [NECESITA ACLARACIÓN] |
| Clarificación | Sección «Clarificaciones» del mismo `spec.md` |
| Plan | `specs/NNN-nombre/plan.md`: archivos (incluidos los que no se tocan), datos, decisiones con alternativa descartada, qué RF cubre cada parte |
| Tareas | `specs/NNN-nombre/tasks.md`: T1..Tn de 20–30 min, RF que cubre y «Hecho cuando:» |
| Implementación | Una tarea a la vez, prueba primero; `pytest` en verde para marcar `[x]` |
| Validación | Sección «Validación» de `tasks.md`: RF por RF con su prueba, y diff contra lo declarado en el plan |

Reglas:

- No escribir código antes de tener spec, plan y tareas aprobados, ni pasar de fase sin aprobación.
- Si el código real contradice la spec o el plan: parar y preguntar.
- Un cambio de requisito actualiza primero `spec.md`; después el código.
- Carpetas con número correlativo de 3 dígitos y nombre corto en kebab-case; los fixes llevan
  prefijo `fix-` (`specs/004-fix-correo-duplicado/`) con una spec ligera.
- Triaje: un fix trivial de un archivo no lleva spec. Todo lo que toque SAP, STOD, Exchange, SMTP,
  carpetas de red o SQL Server nunca es trivial.
