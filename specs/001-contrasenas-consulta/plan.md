# Plan 001 — Contraseñas de pago en ORBIT: consulta de solicitudes

**Spec:** [spec.md](spec.md) · **Estado:** Borrador

## Evidencia revisada

- **Prototipo** `AUTOMATIZACION_CONTRASEÑAS`, commit `6e6193b` más los cambios sin commit:
  - `app/views/panel_views.py`:
    - `dashboard` (816-870): conteos por correo, filtros, gerentes, orden y filtro guardado.
    - `_rango_panel` (748): hoy por defecto, intercambio de fechas, UTC contra hora de Guatemala.
    - `_gerentes_de_registros` (774): gerente vigente en STOD; nombre buscado si falta; aviso si STOD falla.
    - Filtros de plantilla `json_cargar`, `estado_propuesta` y `tipo_emision` (12-70).
  - `app/services/contrasena_service.py`: `_normal`, `_nivel`, `_estado`, `exigir_forma_de_pago`, `condiciones_manuales` y `tipo_emision`. Son funciones puras, con pruebas en `tests/unitarias/test_contrasena_propuesta.py`.
  - `app/services/stod_db_service.py`: `_consultar` (solo SELECT), `contrasenas_actuales` (425) y `autorizadores_stod` (418).
  - `app/templates/dashboard.html` (355-445): columnas, insignias de estado y emisión.
  - `contrasena.html`: secciones del detalle.
- **Base compartida AUTOMATE_CANELLA**, consultada solo para leer el 02/12/2026:
  - `CONTRASENAS_SOLICITUDES` tiene 18 columnas con nombres en inglés (`msg_id`, `sender`, `subject`, `date_received`…), la PK y `UQ_..._msg_id`.
  - Tiene 1,436 filas; el último registro es del 02/12 a las 09:00, cuando se apagó el prototipo.
- **ORBIT:**
  - `app/integraciones/stod.py` apunta a **STOD de producción** (`STOD_SERVER=128.1.200.180`). Las contraseñas del prototipo están en **STOD de pruebas** (128.1.200.70).
  - `app/core/migraciones.py`: Alembic ignora las tablas que no tienen modelo.
  - `app/core/logs.py`: cada evento lleva el usuario de la sesión, se consulta en Administración → Logs y se conserva según `LOG_RETENCION_DIAS` (90 a 180 días según el ambiente).
  - `app/core/paginacion.py`: `PaginaLista` y `POR_PAGINA=15`.
  - `corte_caja` sirve de modelo de módulo: `configuracion.py` lee las variables al usarse y `admite_supervision=True`.
  - `scripts/despliegue.psd1`: `Env` viaja con cada push, sin secretos.
  - `docs/AGREGAR_MODULO.md` §9 y §11.

## Módulos y archivos

| Archivo | Acción | RF |
|---|---|---|
| `app/modulos/contrasenas/__init__.py` | Nuevo: `MODULO` con id `contrasenas`, `admite_supervision=True` y sin tareas | RF-1, RF-2 |
| `app/modulos/contrasenas/models.py` | Nuevo: modelo `Solicitud` sobre `CONTRASENAS_SOLICITUDES`, con atributos en español y las columnas existentes, sin cambiar la tabla | RF-6, RF-13 a RF-16 |
| `app/modulos/contrasenas/reglas.py` | Nuevo. Copia fiel de las funciones puras del prototipo:<br>• `json_cargar`, `normal`, `nivel`, `estado`, `exigir_forma_de_pago`, `condiciones_manuales`, `tipo_emision`, `estado_propuesta` y `tipo_emision_de`.<br>• Además, nuevas: rango de fechas, orden, conteo de correos y gerente de cada solicitud | RF-4, RF-5, RF-7, RF-9 a RF-11, RF-20 |
| `app/modulos/contrasenas/stod.py` | Nuevo:<br>• Contrato `FuenteStod` (`Protocol`).<br>• Adaptador `StodPruebas` con pyodbc: solo SELECT, consultas por lotes y error claro.<br>• Las consultas `contrasenas_actuales` y `autorizadores` se copian del prototipo | RF-10, RF-19 |
| `app/modulos/contrasenas/configuracion.py` | Nuevo: lee `CONTRASENAS_STOD_*` al usarse; si falta una variable, el error dice cuál | RF-19 |
| `app/modulos/contrasenas/consulta.py` | Nuevo. Arma la pantalla: registros del rango, gerentes, conteos, filtros, orden y página | RF-4 a RF-12, RF-19 |
| `app/modulos/contrasenas/views.py` | Nuevo: `inicio` (lista) y `detalle/<id>`, ambos GET; registro de los eventos de consulta | RF-1 a RF-3, RF-12, RF-13, RF-17, RF-18 |
| `app/modulos/contrasenas/templates/contrasenas/inicio.html`, `detalle.html` | Nuevos: extienden la base del hub, con las macros de tabla, filtro y paginación; sin JavaScript | RF-6, RF-11, RF-13 a RF-16, RF-20 |
| `migrations/versions/<rev>_contrasenas_adopta_solicitudes.py` | Nuevo: crea la tabla solo si no existe; `downgrade` la borra **solo si está vacía** | NF Datos |
| `tests/test_contrasenas.py` | Nuevo: juego mínimo de AGREGAR_MODULO §9 más cada RF | todos |
| `.env.example` | Agregar `CONTRASENAS_STOD_SERVIDOR`, `_BASE`, `_USUARIO`, `_CONTRASENA` y `_TIMEOUT`, sin valores reales | RF-10 |
| `scripts/despliegue.psd1` | En `Env`, servidor y base de STOD de pruebas, que no son secretos | RF-10 |
| `docs/GLOSARIO.md` | Sección `contrasenas`: actores, niveles y términos | — |
| `docs/PLAN_INTEGRACION_CONTRASENAS.md`, `docs/overview.md`, `README.md` | Estado: fase 1 implementada | — |

**No se tocan:**
- `app/core/` ni `app/integraciones/stod.py`. Este último es la identidad del hub y apunta a producción.
- Los otros módulos.
- Las otras 7 tablas `CONTRASENAS_*`, porque Alembic sigue ignorándolas.
- La estructura de `CONTRASENAS_SOLICITUDES`.
- El repositorio del prototipo.
- STOD, salvo lectura.

## Modelo de datos

La tabla no cambia: el modelo nombra en español las columnas existentes.

```python
class Solicitud(db.Model):
    __tablename__ = "CONTRASENAS_SOLICITUDES"
    id = db.Column(db.Integer, primary_key=True)
    msg_id = db.Column(db.Unicode(255), nullable=False, unique=True)   # "<id del correo>#OC-…" si hay varias
    remitente = db.Column("sender", db.Unicode(255), nullable=False)
    asunto = db.Column("subject", db.Unicode(500), nullable=False)
    recibido = db.Column("date_received", db.DateTime, nullable=False)   # UTC
    estado = db.Column("status", db.Unicode(50), nullable=False)         # Aceptada | Rechazada
    motivo = db.Column("missing_docs", db.Unicode(1000))
    notificacion = db.Column(db.Unicode(255))
    propuesta = db.Column("contrasena_propuesta", db.UnicodeText)        # JSON
    estado_contrasena = db.Column(db.Unicode(30))
    validacion = db.Column(db.UnicodeText)                               # JSON
    correo_movido = db.Column(db.Unicode(60))
    empresa = db.Column("extracted_empresa", db.Unicode(150))
    nit = db.Column("extracted_nit", db.Unicode(50))
    ordenes_compra = db.Column("extracted_oc", db.UnicodeText)
    facturas = db.Column("extracted_factura", db.UnicodeText)
    carpeta = db.Column("file_path", db.Unicode(500))
    creado_en = db.Column("created_at", db.DateTime)                     # hora de Guatemala (prototipo)
```

Estructura real, leída de una fila generada automáticamente el 02/12/2026 (solo las claves, sin datos):

| Campo | Claves |
|---|---|
| `validacion` | `emision` (`AUTOMATICA`), `equipo` (`robot`), `fecha`, `modo`, `motivo_emision`, `parametros`, `propuesta_validada`, `stod` y `usuario` |
| `validacion.stod` | `contrasena`, `serie`, `numero`, `facturas` y `total` |
| `contrasena_propuesta` | `encabezado`, `lineas`, `alertas`, `estado`, `total` y `generada` |
| `contrasena_propuesta.encabezado` | `autorizador_codigo`, `autorizador_nombre`, `codigo_proveedor`, `condiciones_ocs`, `condiciones_pago`, `correos_proveedor`, `empresa`, `fecha_cheque`, `forma_pago`, `id_empresa`, `moneda`, `proveedor_nit` y `proveedor_nombre` |
| Cada línea | `referencia`, `referencia_stod`, `serie`, `orden_compra`, `total`, `verificacion` y `de_entrega_previa` |

`msg_id` lleva `#…` solo cuando un correo generó varias solicitudes.

**Evento de consulta.** Va al log central (RF-17), sin tabla nueva.
- `evento="contrasenas.solicitud.consultada"`.
- `datos={"solicitud_id": 123}`.
- El usuario lo pone el núcleo.

## Algoritmos

```
pantalla(args):
  desde, hasta = fechas(args)        # inválida → hoy; desde > hasta → intercambiar (RF-4, RF-5)
  filas = Solicitud con recibido en [inicio_utc(desde), inicio_utc(hasta + 1 día))   # una consulta
  conteos = contar_correos(filas)    # por msg_id base: {Aceptada} → aceptado; sin Aceptada → rechazado; resto → mixto (RF-11)
  gerentes, aviso = gerentes_de(filas, stod)                                      # (RF-10, RF-19)
  lista = filtrar(filas, estado, gerente)                                         # (RF-8, RF-10)
  ordenar(lista, clave = (-día_local, estado_contrasena == GENERADA, -recibido))   # (RF-7)
  devolver PaginaLista(lista), conteos, opciones_gerente(gerentes), aviso         # (RF-9)

gerentes_de(filas, stod):
  generadas = {fila: validacion.stod.contrasena} de las GENERADA
  pendientes = aceptadas con propuesta: código = corrección o propuesta; nombre = el de la propuesta si el código coincide
  sin nombre → stod.autorizadores(id_empresa) por empresa; si falla → "AUTORIZADOR <código>"
  stod.contrasenas_actuales(ids, por lotes de 500)   # límite de 2,100 parámetros de SQL Server
     si falla → aviso «No se pudo leer de STOD el gerente de las contraseñas generadas.» y sin gerente
     vigente (Estado = 'P') → gerente de STOD y marca "generada"; anulada → sin gerente
```

`estado_propuesta`, `tipo_emision_de` y `exigir_forma_de_pago` se copian **sin cambiar ninguna regla** (RF-20). Sus pruebas se trasladan del prototipo.

## Contrato de la interfaz

| Ruta (todas GET, bajo `/m/contrasenas`) | Entradas | Salida | Errores |
|---|---|---|---|
| `/` | `desde`, `hasta` (AAAA-MM-DD), `estado` (Aceptada o Rechazada), `gerente` (código), `pagina` | Tarjetas, nota de mixtos, filtros, tabla paginada y aviso si STOD falla | Sin sesión → login; sin el módulo → 403; deshabilitado → 503 (núcleo) |
| `/solicitudes/<id>` | `volver` (la dirección de la lista con sus filtros) | Detalle de solo lectura | 404 si no existe |

**Conservar los filtros (RF-12).** Cada enlace al detalle lleva la dirección de la lista con sus filtros en `volver`. Solo se aceptan direcciones del propio módulo; cualquier otra vuelve al inicio.

**Ninguna ruta acepta POST (RF-3).**

## Decisiones técnicas

| Decisión | Alternativa descartada | Por qué |
|---|---|---|
| Conexión **propia** del módulo a STOD de pruebas (`CONTRASENAS_STOD_*`), solo SELECT | Reusar `app/integraciones/stod.py` | Ese módulo apunta a STOD de **producción**, y las contraseñas del prototipo están en pruebas: se leería el gerente en la base equivocada. Tampoco se toca la identidad del hub (constitución 3 y 5) |
| Adoptar la tabla existente, con atributos en español mapeados a sus columnas | Renombrar las columnas o crear una tabla nueva | Sin cambios en la base compartida ni copia de datos (clarificación 10) |
| Migración que crea la tabla solo si no existe, y `downgrade` que la borra **solo si está vacía** (decidido el 02/12/2026 en la T2) | `create_table` normal; `downgrade` que nunca la borra | En la base compartida la tabla ya existe y tiene datos que no se pueden perder; en SQLite de pruebas hay que crearla. `tests/test_migraciones.py` exige que deshacer todo deje la base vacía, y borrar solo una tabla vacía cumple las dos cosas |
| Registro de consultas en el **log central** | Tabla `CONTRASENAS_CONSULTAS` | Ya guarda usuario, fecha y datos y se consulta en Administración → Logs, sin esquema nuevo. Costo: se conserva 90 a 180 días según el ambiente |
| Filtrar y ordenar en memoria las filas del rango y paginar con `PaginaLista` | Paginar en SQL | El orden y el filtro por gerente dependen de STOD y de los JSON, como en el prototipo. Un día típico son unas 170 filas |
| Filtros que viajan en la URL (`volver`) | Guardarlos en la sesión, como el prototipo | Se pueden compartir y no se mezclan entre pestañas: es el patrón del hub |
| Copiar las reglas puras sin reescribirlas | Rediseñarlas | Criterio de la spec: misma funcionalidad y mismas validaciones |

## Fronteras críticas

| Sistema | Acceso | Justificación |
|---|---|---|
| STOD de pruebas (128.1.200.70, `STOD_SAPBONE`) | Solo lectura: `CPRO_ContrasenasMaestro`, `CPRO_Autorizadores` y `CPRO_Unidades` | RF-10. El adaptador rechaza todo lo que no sea SELECT, igual que el prototipo |
| AUTOMATE_CANELLA, tabla `CONTRASENAS_SOLICITUDES` | Solo lectura | RF-3. La tabla no cambia |
| AUTOMATE_CANELLA, tabla `alembic_version` | Escritura, una vez | Lo único que escribe la migración en la base compartida. **La aplica el responsable**, con el equipo enterado (FORMA_DE_TRABAJO §1.4) |
| Buzón, carpeta de red, SAP | Ninguno | Fuera de alcance |

## Despliegue

- **Servidor de pruebas .70.** El push a `dev` despliega el código solo.
  - En `scripts/despliegue.psd1` → `Env` se agregan el servidor y la base de STOD de pruebas.
  - **El usuario y la contraseña de STOD se escriben una sola vez a mano** en el `.env` del 70 y de cada equipo. Son secretos y no se versionan.
- **Migración:** `flask --app wsgi db upgrade` en la base compartida, con autorización del responsable en ese momento y avisando a Fernand. Antes, `flask --app wsgi db current` confirma que la base está en `c2e8b5a41f07`.
- **Después:**
  - En el **Catálogo de módulos**, verificar que el módulo aparece habilitado.
  - En **Usuarios y permisos**, asignarlo a Tesorería.

## Estrategia de tests

- **Unitarias** (`tests/test_contrasenas.py`, SQLite y STOD simulado):
  - Reglas copiadas, con sus casos del prototipo: estado de la propuesta, tipo de emisión y forma de pago.
  - Rango y fechas inválidas.
  - Orden.
  - Conteo de correos, con un caso mixto.
  - Gerentes: vigente, anulada, corrección y sin nombre.
  - STOD caído.
  - Lotes de más de 500 contraseñas.
- **Pantallas:**
  - Acceso según AGREGAR_MODULO §9: sin sesión, sin el módulo, y los tres niveles.
  - Ningún POST.
  - Filtros conservados al volver; `volver` externo rechazado.
  - Detalle con JSON ilegible.
  - Evento de log al abrir el detalle.
  - Número de consultas constante (`contar_consultas`).
- **Migración:** en SQLite crea la tabla; si ya existe, no la toca.
- **e2e:** abrir la lista, filtrar y volver del detalle con los filtros.
- **Manual:** comparar un día real del historial contra el prototipo (criterio de completitud).
  - El responsable enciende **solo la página** del prototipo, sin el robot, en su equipo, con un comando que se le entrega. `run.py` no sirve, porque arranca el robot y este podría grabar en STOD de pruebas.
  - Claude abre el mismo día en las dos pantallas y compara filas, orden, conteos y gerentes.
  - Al terminar, se cierra la página.

## Cobertura de RF

| RF | Cubierto por |
|---|---|
| RF-1, RF-2 | `__init__.py` (`admite_supervision`) y el núcleo; pruebas de acceso |
| RF-3 | `views.py` solo GET; prueba de que ningún POST responde |
| RF-4, RF-5 | `reglas.rango`, `consulta.pantalla`; pruebas de rango |
| RF-6, RF-20 | `inicio.html`, `reglas.estado_propuesta` y `tipo_emision_de`; pruebas de insignias |
| RF-7 | `reglas.ordenar`; prueba de orden |
| RF-8 | `consulta.filtrar`; prueba |
| RF-9, RF-10 | `reglas.gerentes_de`, `stod.py`; pruebas con STOD simulado |
| RF-11 | `reglas.contar_correos`; prueba con mixtos |
| RF-12 | parámetro `volver`; prueba |
| RF-13 a RF-16 | `detalle.html` y `consulta.gerente_del_detalle` (mismo gerente que la lista, agregado tras el QA de la T13); pruebas de detalle, incluido el JSON ilegible |
| RF-17 | `views.detalle` emite el evento; prueba con `caplog` |
| RF-18 | `views.inicio` emite `contrasenas.lista.consultada` con el rango y los filtros; prueba con `caplog` |
| RF-19 | `stod.py` y `consulta`; prueba con STOD caído |
| RF-21, RF-22 | Tarjetas como enlaces en `inicio.html` y `static/contrasenas.js` (`data-enviar-al-cambiar`), agregados tras la T15; pruebas de enlaces y e2e |
| NF Rendimiento | `contar_consultas` y verificación manual con un día típico |
| NF Datos | migración que adopta la tabla; prueba |
