# Overview — ORBIT Canella

> Índice técnico del sistema tal como está hoy. Resume y enlaza; no duplica. El detalle vive en
> las guías enlazadas.

## Qué hace

ORBIT es el hub web de las automatizaciones contables de Canella:
- **Quién entra:** el personal inicia sesión con su usuario de STOD.
- **Qué ve:** solo los módulos que tiene asignados, con un nivel en cada uno (Supervisa, Opera o Administra).
- **Qué hacen los módulos:** cada automatización es un módulo que corre tareas programadas y deja registro de sus ejecuciones y sus logs.

## Documentación existente

| Recurso | Ubicación |
|---|---|
| README (ambientes, instalación, comandos, configuración) | [README.md](../README.md) |
| Mapa del código, con diagramas Mermaid | [MAPA.md](MAPA.md) |
| Principios, reglas de dependencias y atomicidad | [ARQUITECTURA.md](ARQUITECTURA.md) |
| Grafo de código (Graphify, solo AST local) | `graphify-out/` (`GRAPH_REPORT.md`, `graph.html`); se regenera con `python -m graphify update .` |
| Vocabulario, actores y niveles | [GLOSARIO.md](GLOSARIO.md) |
| Forma de trabajo del equipo (ramas, base compartida, push) | [FORMA_DE_TRABAJO.md](FORMA_DE_TRABAJO.md) |
| Fases y decisiones del proyecto | [PLAN_DE_TRABAJO.md](PLAN_DE_TRABAJO.md) |
| Resto de guías | Tabla «Guías» del [README](../README.md#guías) |

## Módulos

| Carpeta | Responsabilidad | Guía |
|---|---|---|
| `app/core/` | **Núcleo:**<br>• Sesión, roles y niveles<br>• Catálogo de módulos<br>• Ejecuciones y logs<br>• Seguridad y CSP<br>• Paginación<br>• Avisos por correo | [MAPA.md §1–4](MAPA.md) |
| `app/integraciones/` | Sistemas externos compartidos:<br>• `stod.py`: la identidad de las personas en STOD<br>• `smtp.py`: el envío de correo | [ARQUITECTURA.md §2](ARQUITECTURA.md) |
| `app/modulos/corte_caja/` | Recibe por correo los cortes de caja, los archiva en la carpeta de red y arma el cuadre mensual | [PLAN_INTEGRACION_CORTE_DE_CAJA.md](PLAN_INTEGRACION_CORTE_DE_CAJA.md) |
| `app/modulos/expedientes_seguros/` | Expedientes de seguros del Taller: datos de SAP, visor, paquete y envío por correo | [PLAN_EXPEDIENTES_SEGUROS.md](PLAN_EXPEDIENTES_SEGUROS.md) |
| `app/modulos/ejemplo/` | Módulo de referencia para crear módulos nuevos | [AGREGAR_MODULO.md](AGREGAR_MODULO.md) |
| `app/modulos/contrasenas/` | Contraseñas de pago: consulta de las solicitudes del prototipo, con el gerente vigente de STOD de pruebas (solo lectura). El procesamiento sigue pendiente | [PLAN_INTEGRACION_CONTRASENAS.md](PLAN_INTEGRACION_CONTRASENAS.md) |

## Flujo principal

1. La persona inicia sesión con su usuario de STOD. El núcleo revisa su rol y los módulos y niveles que tiene asignados.
2. Cada módulo se monta en `/m/<id>` y solo responde a quien lo tiene asignado.
3. El trabajo de fondo corre como tarea programada de Windows: `flask --app wsgi tareas ejecutar <modulo> <tarea>`.
   - La tarea corre como ejecución exclusiva por módulo.
   - Deja registro en el tablero de ejecuciones y en los logs centrales.
4. Ver el recorrido completo de una petición en [MAPA.md §3](MAPA.md).

## Integraciones y fronteras críticas

| Sistema | Tipo | Dónde se usa |
|---|---|---|
| STOD (SQL Server) | Lectura | • `app/integraciones/stod.py`: inicio de sesión y validación de usuarios (producción)<br>• `contrasenas/stod.py`: gerente vigente de las contraseñas (pruebas) |
| SAP (SQL Server) | Lectura | `expedientes_seguros` |
| AUTOMATE_CANELLA (SQL Server, 128.1.200.70) | Lectura y escritura | Base propia del hub. La **comparten** los equipos de desarrollo y el servidor de pruebas, y las migraciones solo las aplica el responsable |
| Exchange (EWS) | Lectura y escritura | `corte_caja`: lee el buzón, mueve correos y responde los rechazos |
| Carpetas de red | Escritura | `corte_caja` (cortes de caja) |
| SMTP | Envío | • `app/integraciones/smtp.py`: avisos del núcleo<br>• `expedientes_seguros/envio.py`: envíos del módulo |

## Ejecución y despliegue

- **Local:**
  - `flask --app wsgi run --debug` usa la base del `.env`.
  - `python -m tests.e2e.servidor` levanta el sitio sin la base real, en el puerto 5057.
- **Pruebas:** servidor 128.1.200.70 con Caddy y HTTPS. Cada `git push origin dev` se despliega solo, con GitHub Actions y su runner. Ver [DESPLIEGUE.md](DESPLIEGUE.md).
- **Producción:** todavía no existe; está planeada con IIS. Ver [DESPLIEGUE.md](DESPLIEGUE.md).

## Historial de specs

Ver [specs/](../specs/). Última: [`001-contrasenas-consulta`](../specs/001-contrasenas-consulta/spec.md). SDD se adopta el 02/12/2026. Lo anterior a esa
fecha está documentado en las guías de cada módulo.
