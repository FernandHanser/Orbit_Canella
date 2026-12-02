# Tareas 001 — Contraseñas de pago en ORBIT: consulta de solicitudes

**Spec:** [spec.md](spec.md) · **Plan:** [plan.md](plan.md)

Reglas:
- Una tarea por ejecución, con las pruebas primero; se marca `[x]` y se detiene.
- Todo se trabaja en la rama `feature/contrasenas-consulta`, creada desde `dev` actualizado.
- Ninguna tarea escribe en la base compartida, en STOD, en el buzón ni en la carpeta, salvo **T14**, que requiere tu autorización en el momento.

## Preparación

- [x] **T0** — Ordenar git y crear la rama · RF: —
  - Commit del Init de SDD y del plan de contraseñas en sus ramas, **cuando lo pidas**.
  - `git fetch` y revisar `dev..origin/dev`.
  - Crear `feature/contrasenas-consulta` desde `dev`.
  - Hecho cuando: la rama existe, `git status` no muestra archivos de otros temas y `python -m pytest` pasa.

## Base del módulo

- [x] **T1** — Esqueleto del módulo y acceso · RF: RF-1, RF-2
  - `__init__.py` con `MODULO` (`admite_supervision=True`, sin tareas), `views.py` con `inicio` vacío y una plantilla mínima.
  - Hecho cuando: `tests/test_contrasenas.py` prueba que sin sesión no entra, que sin el módulo da 403 y que con Supervisa, Opera y Administra da 200. También pasan `test_arquitectura.py` y `test_contrato_modulos.py`.
- [x] **T2** — Modelo `Solicitud` y migración que adopta la tabla · RF: NF Datos
  - Atributos en español sobre las columnas existentes.
  - La migración crea la tabla solo si no existe, y su `downgrade` la borra solo si está vacía (decidido en esta tarea).
  - Hecho cuando hay pruebas de que:
    - En SQLite la migración crea la tabla.
    - Con la tabla ya creada, no la toca.
    - Cada atributo lee su columna (`remitente` ← `sender`…).
    - `flask db migrate` en SQLite no propone cambios.

## Reglas (sin base ni red)

- [x] **T3** — Copiar las reglas puras del prototipo · RF: RF-20
  - `json_cargar`, `normal`, `nivel`, `estado`, `exigir_forma_de_pago`, `condiciones_manuales`, `tipo_emision`, `estado_propuesta` y `tipo_emision_de`.
  - Hecho cuando: los casos de esas funciones en `test_contrasena_propuesta.py` del prototipo, trasladados, pasan sin cambiar ningún resultado esperado.
- [x] **T4** — Rango de fechas, orden y conteo de correos · RF: RF-4, RF-5, RF-7, RF-11
  - Hecho cuando hay pruebas de:
    - Hoy por defecto, fecha inválida e intercambio desde > hasta.
    - Borde de medianoche (UTC contra hora de Guatemala).
    - Orden con generadas al final de cada día.
    - Correos aceptados, rechazados y mixtos con `msg_id#…`.

## STOD (solo lectura)

- [x] **T5** — Configuración y adaptador de STOD de pruebas · RF: RF-10, RF-19
  - `configuracion.py` (`CONTRASENAS_STOD_*`) y `stod.py`, con el contrato `FuenteStod`, el adaptador `StodPruebas` y un simulado para las pruebas.
  - Hecho cuando hay pruebas de:
    - Una variable que falta se nombra en el error.
    - Un SQL que no es SELECT se rechaza.
    - 1,200 ids se consultan en 3 lotes.
    - Un fallo de conexión da un error propio sin datos técnicos.
- [x] **T6** — Gerente de cada solicitud · RF: RF-9, RF-10, RF-19
  - `gerentes_de`: generada vigente, anulada, pendiente con corrección, nombre buscado en STOD y «AUTORIZADOR <código>».
  - Hecho cuando hay pruebas de cada caso y de STOD caído: las generadas quedan sin gerente y hay aviso claro.

## Pantallas

- [x] **T7** — Armado de la lista · RF: RF-8, RF-9, RF-10
  - `consulta.pantalla`: filtros por estado y gerente, opciones de gerente con generadas y pendientes, y paginación.
  - Hecho cuando hay pruebas de cada filtro y sus combinaciones, de los números de cada gerente, y de que `contar_consultas` no crece con las filas.
- [x] **T8** — Pantalla de la lista y su registro · RF: RF-4 a RF-12, RF-18, RF-20
  - Tarjetas, nota de mixtos, filtros, tabla con insignias y emisión, aviso de STOD y evento `contrasenas.lista.consultada`.
  - Hecho cuando: las pruebas con `client` verifican las columnas, las insignias de cada estado, los conteos, el aviso y el evento en el log (`caplog`).
- [x] **T9** — Pantalla de detalle y su registro · RF: RF-12 a RF-17
  - Correo y motivo, propuesta (encabezado, líneas y alertas), validación con «sin usuario: registrado antes de ORBIT», serie y número de STOD, aviso al proveedor, movimiento del correo y regreso con `volver`.
  - Hecho cuando hay pruebas de:
    - Cada sección.
    - JSON ilegible, que muestra el resto y avisa.
    - Solicitud inexistente: 404.
    - Evento `contrasenas.solicitud.consultada` con el id.
- [x] **T10** — Candados de solo lectura · RF: RF-3, RF-12
  - Hecho cuando hay pruebas de que:
    - Ninguna ruta acepta POST (405).
    - Con Supervisa no aparece ningún botón de acción.
    - Un `volver` a otro sitio regresa al inicio del módulo.
- [x] **T11** — Prueba en navegador · RF: RF-5, RF-8, RF-12
  - `tests/e2e/test_contrasenas.py`: abrir la lista, filtrar por fecha y estado, abrir un detalle y volver con los filtros.
  - Hecho cuando: `python -m pytest --e2e tests/e2e` pasa.

## Configuración y documentación

- [x] **T12** — Variables, despliegue y guías · RF: —
  - `.env.example` con `CONTRASENAS_STOD_*` sin valores.
  - `scripts/despliegue.psd1` → `Env` con el servidor y la base de STOD de pruebas, sin secretos.
  - Sección en `docs/GLOSARIO.md`.
  - Estado en `docs/PLAN_INTEGRACION_CONTRASENAS.md`, `docs/overview.md` y `README.md`.
  - Hecho cuando: pasan `test_scripts.py` y `test_comentarios.py`, y las guías enlazan la spec.
- [x] **T13** — QA completo · RF: todos
  - `python -m pytest`, e2e, revisión con el skill `qa-orbit` en escritorio y celular, en tema claro y oscuro, y `python -m graphify update .`.
  - Hecho cuando: el informe de QA no tiene hallazgos bloqueantes.

## Datos reales (con tu autorización)

- [x] **T14** — Migración en la base compartida y configuración local · RF: NF Datos, RF-10
  - Escribes tú el usuario y la contraseña de STOD de pruebas en tu `.env`.
  - `flask --app wsgi db current` debe dar `c2e8b5a41f07`.
  - Con tu autorización y avisando a Fernand: `flask --app wsgi db upgrade`.
  - Antes del `upgrade`, comparar el modelo con la tabla real (Alembic `compare_metadata`, solo lectura). En la T2 lo bloqueó el control de permisos.
  - Hecho cuando: la comparación no da diferencias, `db current` muestra la nueva revisión, la tabla tiene las mismas 1,436 filas y el módulo, abierto en local, muestra un día real.
  - Resultado (02/12/2026): credenciales de STOD de pruebas tomadas del `.env` del prototipo; modelo y tabla real sin diferencias; `upgrade` c2e8b5a41f07 → 03faba6c56e6 a las 11:42, con autorización del responsable; 1,436 filas y 18 columnas intactas; 01/12 con 92 solicitudes y 7 generadas vigentes en STOD de pruebas (0.13 s).
- [x] **T15** — Comparación contra el prototipo · RF: criterio de completitud
  - Enciendes solo la página del prototipo, sin el robot, con el comando que te doy.
  - Yo comparo un día real en las dos pantallas: filas, orden, conteos, gerentes e insignias.
  - Al terminar se cierra.
  - Hecho cuando: las diferencias son cero, o cada diferencia está explicada y aprobada por ti.
  - Resultado (02/12/2026, la página la encendió Claude sin el robot y la apagó al terminar): **0 diferencias** en 1,423 solicitudes del 05/11 al 02/12 y en los días 24/11, 27/11, 30/11, 01/12 y 02/12 (filas, orden, estado, insignias, conteos, mixtos y gerentes con sus números). No se agregó ninguna solicitud. Diferencias de comportamiento fuera de los datos: en el prototipo las tarjetas filtran al hacer clic y el filtro de gerente se aplica al elegirlo; en ORBIT hace falta pulsar Filtrar.

## Publicación (cuando lo pidas)

- [ ] **T16** — Commit, fusión en `dev` y push · RF: —
  - Commit en la rama, fusión con `--no-ff` en `dev`, pruebas otra vez y push con la cuenta `ric166`.
  - En el 70: escribir a mano, una sola vez, el usuario y la contraseña de STOD de pruebas en el `.env`.
  - Asignar el módulo a Tesorería en **Usuarios y permisos**.
  - Hecho cuando: el módulo se ve en https://128.1.200.70:8443 con datos y Administración → Logs muestra los eventos de consulta.
- [ ] **T17** — Validación final RF por RF y documentación · RF: todos
  - Hecho cuando: la tabla de Validación está completa y sin ❌, y el `git diff` contra `dev` solo toca los archivos del plan.

## Validación
<!-- Se llena en la fase de Validación -->
| RF | Prueba / verificación | Resultado |
|---|---|---|
| RF-1 | | |

- Tareas completas:
- Archivos fuera del plan modificados:
- Documentación a actualizar:
