# Visión general de ORBIT Canella

Resumen para ubicarse antes de escribir una spec. **No reemplaza** a los documentos que enlaza:
si algo aquí contradice al README o a `docs/`, mandan ellos y este resumen se corrige.

## Qué es

Hub web interno de **automatizaciones contables** de Canella. Centraliza inicio de sesión (contra
STOD), permisos por módulo, catálogo de módulos, registro de ejecuciones y logs. Cada
automatización es un **módulo** dentro de un monolito modular Flask.
Detalle: [README](../README.md) · [Arquitectura](ARQUITECTURA.md) · [Glosario y actores](GLOSARIO.md).

## Capas

| Capa | Carpeta | Responsabilidad |
|---|---|---|
| Composición | `app/__init__.py` (`create_app`) | Conecta núcleo, integraciones y módulos |
| Núcleo | `app/core/` | Login, sesión, autorización, roles y niveles, catálogo, ejecuciones, logs, avisos por correo, paginación |
| Integraciones | `app/integraciones/` | Implementaciones compartidas de sistemas externos: STOD (`stod.py`), SMTP (`smtp.py`) |
| Módulos | `app/modulos/<id>/` | Una carpeta por automatización; se descubre sola y se monta en `/m/<id>` |

Dirección de dependencias: `modulos ──► core ◄── integraciones`. Diagramas de capas, arranque y
recorrido de una petición en [MAPA.md](MAPA.md) (Mermaid, no se redibujan aquí).

## Módulos

| Módulo | Qué hace | Estado | Guía |
|---|---|---|---|
| `expedientes_seguros` | Arma el paquete para Cobros con las páginas del expediente en SAP y envía el correo | Implementado (correo en modo prueba fuera de producción) | [PLAN_EXPEDIENTES_SEGUROS.md](PLAN_EXPEDIENTES_SEGUROS.md) |
| `corte_caja` | Archiva los cortes que llegan por correo y rechaza los que no cumplen | Implementado; falta el corte con el prototipo | [PLAN_INTEGRACION_CORTE_DE_CAJA.md](PLAN_INTEGRACION_CORTE_DE_CAJA.md) |
| `ejemplo` | Plantilla técnica para crear módulos | Referencia | [AGREGAR_MODULO.md](AGREGAR_MODULO.md) |
| `contrasenas` | Contraseñas de pago | Diseñado, sin implementar | [PLAN_INTEGRACION_CONTRASENAS.md](PLAN_INTEGRACION_CONTRASENAS.md) |

## Flujo principal

1. La persona entra con su usuario de STOD; el núcleo valida sesión, estado y permiso del módulo
   en cada petición ([MAPA.md §3](MAPA.md)).
2. Desde la pantalla del módulo, o por consola/tarea programada (`flask tareas …`), se lanza una
   **tarea** con `ejecutar_tarea`; el núcleo registra la ejecución (`en_curso` → estado final),
   impide dos corridas simultáneas del mismo módulo y confirma o revierte lo escrito
   ([EJECUCIONES.md](EJECUCIONES.md), [ARQUITECTURA.md#atomicidad](ARQUITECTURA.md#atomicidad)).
3. Todo queda en logs JSONL por módulo, consultables desde el hub ([LOGS.md](LOGS.md)).

## Integraciones (fronteras críticas)

| Sistema | Quién lo usa | Acceso | Contrato |
|---|---|---|---|
| SQL Server `AUTOMATE_CANELLA` (128.1.200.70) | Todo el hub | Lectura/escritura (base propia, **compartida por desarrollo y pruebas**) | SQLAlchemy + Alembic |
| STOD (SQL Server) | Núcleo: identidad | Solo lectura | `ProveedorIdentidad` (`core/identidad.py`) |
| SAP (SQL Server) | `expedientes_seguros` | Solo lectura | `RepositorioSap` (`sap.py`) |
| SMTP | Núcleo (avisos) y `expedientes_seguros` | Envío de correo | `Enviador` (`core/correo.py`; el módulo tiene el suyo en `envio.py`) |
| Exchange (EWS) | `corte_caja` | Lee, responde y mueve correos | `Buzon` (`corte_caja/buzon.py`) |
| Carpetas de red | `corte_caja` (archivo), `expedientes_seguros` (paquetes) | Escritura de archivos | Dentro de cada módulo |

## Ambientes, pruebas y equipo

- Desarrollo en `:5000`; pruebas en https://128.1.200.70:8443 (cada push a `dev` se despliega
  solo con GitHub Actions + Caddy) → [DESPLIEGUE.md](DESPLIEGUE.md).
- Pruebas: `python -m pytest` (SQLite en memoria, STOD simulado); navegador con
  `python -m pytest --e2e tests/e2e` → [PRUEBAS.md](PRUEBAS.md).
- Varias personas trabajan a la vez: ramas `feature/<tema>` desde `dev` →
  [FORMA_DE_TRABAJO.md](FORMA_DE_TRABAJO.md).

## Grafo del código

`graphify-out/` (Graphify, AST local): [GRAPH_REPORT.md](../graphify-out/GRAPH_REPORT.md) y
`graph.html`. Consultar con `python -m graphify query|explain|path|affected`; regenerar con
`python -m graphify update .` tras cambiar código.

## Pendientes conocidos

Ver «Decisiones pendientes» del [README](../README.md#decisiones-pendientes) y
[PLAN_DE_TRABAJO.md](PLAN_DE_TRABAJO.md).
