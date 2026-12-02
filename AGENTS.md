# AGENTS.md — ORBIT Canella

## Proyecto

Hub Flask de automatizaciones contables de Canella. Es un **monolito modular** con tres partes:
- `app/core/`: el núcleo.
- `app/integraciones/`: los sistemas externos compartidos.
- `app/modulos/<id>/`: una carpeta por automatización.

Mapa y documentación: [docs/overview.md](docs/overview.md).

**Las reglas del hub están en [CLAUDE.md](CLAUDE.md). Léelo completo antes de tocar código.** Esas
reglas son las dependencias, la convivencia entre módulos, el contrato del núcleo, las tablas, las
plantillas, las tareas, la configuración, lo que no se versiona y el trabajo en equipo con Git.
Este archivo no las repite; solo agrega el flujo SDD.

## Comandos

- **Ejecutar:**
  - `flask --app wsgi run --debug` usa la base del `.env`.
  - `python -m tests.e2e.servidor` levanta el sitio sin la base real, en el puerto 5057.
- **Tests:**
  - `python -m pytest` para todo, en segundos.
  - `python -m pytest --e2e tests/e2e` para el navegador.
- **Lint/format:** no aplica; el estilo de comentarios lo vigila `tests/test_comentarios.py`.
- **Despliegue:** ver [docs/DESPLIEGUE.md](docs/DESPLIEGUE.md). Un push a `dev` se despliega solo en el servidor de pruebas.

## Reglas

- Antes de tocar código, lee [docs/constitution.md](docs/constitution.md), [docs/overview.md](docs/overview.md) y la spec activa en `specs/`.
- **Flujo SDD:** Spec → Clarificación → Plan → Tareas → Implementación → Validación. Un cambio de requisito se escribe primero en la spec y después en el código.
- Implementa una tarea de `tasks.md` a la vez, con las pruebas primero, y detente al terminarla.
- No edites archivos de `specs/` salvo que se pida explícitamente.
- No agregues dependencias ni cambies modelos de datos o contratos sin actualizar antes la spec.
- **Fronteras críticas:** STOD, SAP, SQL Server (incluida AUTOMATE_CANELLA, que es compartida), buzones, carpetas de red y APIs externas son de solo lectura, salvo que el plan lo declare y esté aprobado.
- No tocar: `.env`, `instance/`, `contexto/`, `logs/` ni las migraciones ya aplicadas.
- Si tienes disponibles los skills `hns-` (por ejemplo `hns-sdd-canella`) o los del proyecto (`qa-orbit`, `caddy-deploy`), úsalos según la fase.

## Verificación obligatoria al terminar

1. Ejecuta `python -m pytest` y confirma que pasa.
2. Marca la tarea en `tasks.md` e indica qué RF cubre.
3. Confirma que no modificaste nada fuera de lo declarado en el plan.
