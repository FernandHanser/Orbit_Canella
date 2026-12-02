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

- [x] **T16** — Commit, fusión en `dev` y push · RF: —
  - Commit en la rama, fusión con `--no-ff` en `dev`, pruebas otra vez y push con la cuenta `ric166`.
  - En el 70: escribir a mano, una sola vez, el usuario y la contraseña de STOD de pruebas en el `.env`.
  - Asignar el módulo a Tesorería en **Usuarios y permisos**.
  - Hecho cuando: el módulo se ve en https://128.1.200.70:8443 con datos y Administración → Logs muestra los eventos de consulta.
  - Resultado (02/12/2026): fusión `b93a927` en `dev` (516 pruebas y 20 e2e en verde), push con `ric166` y despliegue en el 70: `/m/contrasenas/` responde. **Pendiente del responsable:** escribir en `C:\ORBIT\.env` el usuario y la contraseña de STOD de pruebas y asignarse el módulo.
- [x] **T17** — Validación final RF por RF y documentación · RF: todos
  - Hecho cuando: la tabla de Validación está completa y sin ❌, y el `git diff` contra `dev` solo toca los archivos del plan.

## Validación

Validación del 02/12/2026 sobre `dev` (`b93a927`): `python -m pytest` 516 pasan, `--e2e` 20 pasan.

| RF | Prueba / verificación | Resultado |
|---|---|---|
| RF-1 | `test_sin_sesion_no_entra`, `test_sin_el_modulo_da_403`, contrato de módulos | ✅ |
| RF-2 | `test_con_el_modulo_entra_con_cualquier_nivel` (Supervisa, Opera y Administra) | ✅ |
| RF-3 | `test_ninguna_ruta_acepta_cambios`, `test_quien_supervisa_no_ve_ningun_boton_de_accion` | ✅ |
| RF-4, RF-5 | `test_rango_de_fechas`, `test_el_rango_cubre_los_dias_completos_de_guatemala_en_utc`, `test_borde_de_medianoche` | ✅ |
| RF-6 | `test_la_lista_muestra_las_columnas_del_prototipo`, `test_rechazada_muestra_su_motivo_en_ubicacion` | ✅ |
| RF-7 | `test_orden_por_dia_y_las_generadas_al_final_de_cada_dia`; T15 con el prototipo | ✅ |
| RF-8 | `test_filtro_por_estado`; e2e `test_filtrar_abrir_un_detalle_y_volver_con_los_filtros` | ✅ |
| RF-9, RF-10 | `test_opciones_de_gerente_con_generadas_y_pendientes`, `test_filtro_por_gerente_y_combinado_con_estado`, pruebas de `gerentes_de`; T15 (23 gerentes iguales) | ✅ |
| RF-11 | `test_cuenta_correos_y_no_solicitudes`, `test_la_lista_muestra_conteos_nota_de_mixtos...`; T15 (527 / 807 / 5 iguales) | ✅ |
| RF-12 | `test_volver_a_la_lista_conserva_los_filtros`, `test_volver_a_otro_sitio_regresa_al_inicio_del_modulo`; e2e | ✅ |
| RF-13 a RF-16 | `test_el_detalle_muestra_el_correo_la_propuesta_y_la_validacion`, `..._rechazada...`, `test_si_lo_guardado_no_se_puede_leer...`, `test_el_detalle_muestra_el_mismo_gerente_que_la_lista`, `test_el_cambio_de_gerente_se_ve_con_su_nombre` | ✅ |
| RF-17 | `test_abrir_una_solicitud_queda_en_el_log` | ✅ |
| RF-18 | `test_consultar_la_lista_queda_en_el_log` | ✅ |
| RF-19 | `test_si_stod_no_responde_las_generadas_quedan_sin_gerente_y_se_avisa`, `test_la_lista_avisa_si_stod_no_responde`, `test_si_stod_no_responde_el_detalle...` | ✅ |
| RF-20 | Pruebas trasladadas del prototipo (estado, emisión, forma de pago) e insignias | ✅ |
| RF-21 | `test_las_tarjetas_filtran...`, `test_la_tarjeta_activa_se_distingue...`; e2e `test_pulsar_una_tarjeta...` | ✅ |
| RF-22 | `test_el_filtro_de_gerente_se_aplica_al_elegirlo...`; e2e `test_elegir_un_gerente_filtra_sin_pulsar_filtrar` | ✅ |
| NF Datos | Pruebas de la migración (adopta, no borra con datos); T14 (1,436 filas intactas) | ✅ |
| NF Rendimiento | `test_las_consultas_a_la_base_no_crecen_con_las_filas`; T14: un día típico en 0.13 s | ✅ |
| Criterio de completitud | T15: 0 diferencias contra el prototipo en 1,423 solicitudes | ✅ |

- Tareas completas: sí (T0 a T17). Queda del responsable, en el 70, escribir las credenciales de STOD de pruebas y asignarse el módulo.
- Archivos fuera del plan modificados: ninguno de esta spec. `AGENTS.md`, `CLAUDE.md`, `docs/constitution.md`, `docs/overview.md` y `docs/PLAN_INTEGRACION_CONTRASENAS.md` vienen de `feature/sdd-init` y `feature/plan-contrasenas`.
- Documentación a actualizar: ninguna; el grafo de código está regenerado.
