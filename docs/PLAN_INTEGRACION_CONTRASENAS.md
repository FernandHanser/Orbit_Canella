# Plan de integración: Contraseñas de pago

Estado: **fase 1 implementada (consulta de solicitudes, [spec 001](../specs/001-contrasenas-consulta/spec.md)), sin publicar.** Auditado el 02/12/2026. Reemplaza la versión del 24/09/2026, que se
basaba en un prototipo mucho más chico (hoy graba en STOD, emite solo y genera el PDF oficial).
Fuente: prototipo `AUTOMATIZACION_CONTRASEÑAS`, commit `6e6193b` (01/12/2026) más cambios sin
commit en `ocr_service.py`, `contrasena_service.py` y sus pruebas. Lo común a los módulos está en
[PLAN_DE_TRABAJO.md](PLAN_DE_TRABAJO.md).

---

## 1. Qué hace hoy

Los proveedores envían factura y orden de compra (OC) por correo para tramitar su **contraseña de
pago** (el compromiso de pago con fecha de cheque que registra STOD). El prototipo:

1. **Lee el buzón de Tesorería por OWA** (Exchange Web Services, `exchangelib`) cada 60 s, en un
   hilo dentro del mismo proceso del panel web. No lee nada anterior a `CORREO_DESDE`.
2. **Extrae los datos de los PDF:** texto directo con PyPDF2 y, si no hay texto, OCR con EasyOCR
   y Poppler. Obtiene NIT, empresa, OC, autorizador, facturas, totales, moneda y el número FEL.
3. **Consulta STOD y SAP** (servidores vinculados), solo con `SELECT`. Valida el proveedor, la
   condición de pago, los anticipos y si las facturas ya tienen contraseña.
4. **Concilia cada OC** contra sus facturas (completa, parcial, sobremonto o duplicada) y arma
   una **contraseña propuesta** por gerente, moneda y proveedor, con sus alertas.
5. **Archiva** los documentos en la carpeta de red, en el árbol de empresa, fecha, NIT,
   autorizador y OC.
6. **Panel** (sin inicio de sesión) con estas funciones:
   - Validar y **Aceptar**: graba P1 y P2 en STOD.
   - Imprimir el paquete de Tesorería y el paquete del gerente.
   - Ver el reporte por gerente.
   - Mantener la tabla de autorizadores y la de proveedores de terceros.
   - Anular y cambiar autorizador, con los SP oficiales.
   - Revisar el control de correos.
7. **Emisión automática:** graba sola, sin Aceptar, la contraseña nueva que no tiene alertas y
   cuya condición de pago no es CONTADO ni 8 días. Tiene un tope diario.
8. **PDF oficial** con los formatos Crystal de STOD (`.rpt`), mediante dos ejecutables .NET
   propios (`bin/crystal_pdf`).
9. **Correos al proveedor:** avisos de rechazo y el correo de la contraseña. Están construidos y
   **apagados**.

**Estado operativo** (según `docs/FUNCIONES_DESHABILITADAS.md` del prototipo):

| Función | Estado |
|---|---|
| Grabación en STOD | Encendida, **solo contra STOD de pruebas (.70)** |
| Emisión automática | Encendida desde el 01/12/2026, solo en pruebas |
| Correos hacia afuera | Todos apagados |
| Carpeta de producción | Apagada |
| STOD de producción (.180) | Sin acceso: el login del robot no existe allí |

**Tamaño:**
- Unas 5,900 líneas de Python en `app/` y 17 plantillas.
- **594 pruebas unitarias, que pasan** (corridas el 02/12/2026).
- 26 pruebas de integración de solo lectura contra el .70, no corridas en esta auditoría.

**Tablas:** ya viven en `AUTOMATE_CANELLA` (128.1.200.70) con el prefijo `CONTRASENAS_*`.
- `SOLICITUDES`, `CORREOS_PROCESADOS` y `FACTURAS_BACKLOG`.
- `MAPEO_AUTORIZADOR`, `CAMBIOS_AUTORIZADOR` y `ANULACIONES`.
- `PROVEEDORES_CONFIG` y `PROVEEDORES_TERCEROS`.

---

## 2. Auditoría

### Lo que está bien y se conserva

- **El candado de STOD.**
  - `_consultar()` solo acepta `SELECT` y rechaza palabras de escritura.
  - La única escritura son los SP oficiales (`CPRO_InsertarContrasenasP1/P2`, `CPRO_CambiarAutorizador` y la anulación), dentro de una transacción.
  - Después de grabar, verifica la serie, el número, la cantidad de líneas y el total.
  - Además comprueba que la conexión real sea `SRV-DESAIT5/STOD_SAPBONE`.
- **Contra la doble grabación:**
  - El estado `GRABANDO` queda guardado antes de escribir en STOD.
  - Revalida en STOD justo antes de grabar.
  - Tiene un tope diario de emisión automática.
- **Todo lo que sale hacia afuera está apagado por defecto,** y un interruptor general (`NOTIFICACIONES_MODO=log`) lo bloquea.
- **Idempotencia del buzón:** por `msg_id` y por `internet_message_id`, en una tabla aparte de las solicitudes.
- **Pruebas que no salen del equipo:** las unitarias bloquean STOD, SAP, el buzón y HTTP, y usan SQLite temporal.
- **Reglas de negocio documentadas:** fases, funciones apagadas y casos de correo.
- **Sin secretos en el historial de git** (verificado). El `.gitignore` excluye `.env*`, el token, las bases y los respaldos.

### Hallazgos

**Críticos: bloquean el paso a producción.**

| # | Hallazgo | Evidencia | Qué lo resuelve |
|---|---|---|---|
| C1 | **El panel no tiene inicio de sesión ni CSRF, y escribe en STOD.** Cualquiera que llegue al puerto puede Aceptar (compromiso de pago), Anular o Cambiar autorizador. El "equipo" que queda en la auditoría es `X-Forwarded-For`, que se puede falsificar. | `app/views/panel_views.py`: 21 rutas sin control de acceso, POST en las líneas 90, 1172, 1382, 1491, 1589 y 1613 | El hub: sesión con usuario de STOD, niveles por módulo, CSRF y el usuario real en la auditoría |
| C2 | **El nombre del adjunto se usa tal cual para escribir en disco.** Con `..\`, o con una ruta absoluta, el proveedor escribe fuera de la carpeta temporal. Dos adjuntos con el mismo nombre se pisan y uno se pierde sin aviso. | `app/services/email_service.py:725` `os.path.join(temp_dir, att["name"])`; `owa_service.adjuntos()` no lo sanea | Nombre saneado y único por adjunto, con una prueba de nombres maliciosos |
| C3 | **Puede grabar dos veces la misma contraseña.** Aceptar y la emisión automática revisan `PENDIENTE` y después escriben `GRABANDO`, en dos pasos separados. Si los dos coinciden en el mismo registro, o si se arrancan dos procesos `run.py`, ambos pueden grabar en STOD. | `panel_views.py:111` → `:163`; `emision_automatica_service.py:63` → `:106` | `UPDATE … WHERE estado_contrasena = 'PENDIENTE'` que confirma una sola fila, y la ejecución exclusiva del hub |

**Altos.**

| # | Hallazgo | Evidencia |
|---|---|---|
| A1 | **El robot vive dentro del proceso web.** Un hilo que se reinicia con el panel, sin registro de ejecuciones ni exclusión entre instancias. Si alguien arranca `run.py` dos veces, hay dos lectores del buzón. | `run.py:41` |
| A2 | **La configuración se lee al importar** (`env_config = config['default']`, o sea `DevelopmentConfig` con `DEBUG=True`) en 7 servicios. `SECRET_KEY` tiene un valor por defecto. | `email_service.py:40` y los otros 6; `config.py` |
| A3 | **Las tablas `CONTRASENAS_*` ya existen** en la misma base que ORBIT y con el prefijo que el hub le daría al módulo `contrasenas`. Una migración del hub que las cree va a fallar. Mientras convivan el prototipo y el módulo, habrá dos escritores sobre las mismas filas. | `tools/migracion_automate/01_crear_tablas.sql` del prototipo |
| A4 | **Dependencias pesadas.** `torch` 2.14 con EasyOCR (el venv pesa 1.2 GB). El modelo de OCR se carga **al importar** `ocr_service`, aunque el correo no lo necesite. | `ocr_service.py:13` |
| A5 | **Binarios en git:** Poppler (~49 MB) y los dos `.exe` de Crystal, que se compilan desde `tools/crystal_pdf`. El servidor necesita además el runtime de Crystal Reports. | `git ls-files bin/` |
| A6 | **El arranque hace cuatro cosas en silencio:** ejecuta `net use` con credenciales, crea tablas con `db.create_all()`, escribe en la base (`_recordar_correos_del_panel`) y, si la carpeta de red no responde, **guarda en una carpeta local**. | `app/__init__.py:56-100` |
| A7 | **Funciones muy grandes:** `extract_metadata_from_documents` (702 líneas), la vista `contrasena_propuesta` (215) y `_procesar_un_correo` (192). Un cambio de forma ahí es la mayor fuente de regresiones del traslado. | `ocr_service.py`, `panel_views.py` y `email_service.py` |

**Medios.**

| # | Hallazgo | Evidencia |
|---|---|---|
| M1 | **Horas mezcladas:** columnas sin zona horaria que se llenan con hora de Guatemala con zona, y `+6 h` fijo para pasar a UTC. ORBIT guarda en UTC. | `models.py:get_guatemala_time`; `email_service.py:634` |
| M2 | **Código sin uso:** `graph_auth_service.py` (Microsoft Graph). Ya nada lo importa desde que el buzón se lee por OWA. | `grep` sin resultados fuera del archivo |
| M3 | **Muchos commits:** el proceso confirma en la base en varios puntos (4 en el correo, 4 en la emisión, 23 en el panel). En la emisión es a propósito (`GRABANDO` antes de STOD). En el resto, el hub pide que una tarea no confirme por su cuenta. | `grep db.session.commit` |
| M4 | **No verificado:** que el login de STOD del prototipo no sea `sa` (lo marcaba la versión anterior de este plan) y que su repositorio de GitHub ya sea privado. | Fase 0 de [PLAN_DE_TRABAJO.md](PLAN_DE_TRABAJO.md) |

**De la auditoría del 24/09/2026:**
- **Ya resueltos:** la lectura con sesión interactiva de Graph, `pyodbc` y `fpdf2` en requirements, el texto directo antes del OCR, el respaldo cuando STOD falla y la empresa por defecto.
- **Sigue abierto:** el nombre del adjunto, que pasa a ser C2.

---

## 3. Cómo queda en el hub

**Criterio:** **trasladar la lógica sin reescribirla,** con sus 594 pruebas como red de seguridad.
Solo cambia lo que el hub ya resuelve mejor: sesión, ejecuciones, configuración, migraciones y
logs. Lo demás se corrige por separado, cada cosa con su prueba (C2, C3 y A6).

```text
app/modulos/contrasenas/
├── __init__.py        # MODULO: id "contrasenas", tareas {"procesar": …}
├── models.py          # adopta las tablas CONTRASENAS_* existentes
├── views.py           # trámites, detalle/Aceptar, impresión, reportes, autorizadores, terceros,
│                      # anular, cambiar autorizador, control de correos
├── cli.py             # interruptores visibles, revisión de configuración
├── servicios/         # lógica trasladada: extraccion (OCR), conciliacion, propuesta,
│                      # proceso (un correo), emision, envio, avisos
├── adaptadores/       # Protocol + real + simulado: buzon (OWA), stod, carpeta, crystal
└── templates/contrasenas/
```

| Pieza | Decisión propuesta | Alternativa descartada |
|---|---|---|
| **Niveles** | *Supervisa*: ver trámites y reportes. *Opera*: validar, Aceptar, recalcular, imprimir y registrar tercero. *Administra*: autorizadores, terceros, anular y cambiar autorizador | Todo en *Opera* (anular un compromiso de pago es más delicado que crearlo) |
| **Tarea** | `procesar` cada 2 min, con la ejecución exclusiva del núcleo, desde una tarea programada de Windows como en corte de caja. Incluye la revisión de forma de pago cada 30 min | Hilo dentro del proceso web (A1) |
| **STOD** | Adaptador **propio del módulo**, con `CONTRASENAS_STOD_*` y el login del robot (permiso de ejecución solo sobre los SP de contraseñas) | Reusar `app/integraciones/stod.py`, que es la conexión de identidad del hub, con otro login y otro propósito; ampliarla le daría permiso de escritura a todo el hub |
| **Buzón** | Adaptador propio con `exchangelib` (ya está en `requirements-corte_caja.txt`) | Importar el buzón de `corte_caja`: lo prohíbe la regla de convivencia. Pasarlo a `integraciones/` obligaría a tocar un módulo que ya está en producción |
| **Candado de grabación** | La regla "solo pruebas" pasa de las constantes del código a la configuración (`CONTRASENAS_STOD_GRABAR`, `CONTRASENAS_STOD_SERVIDOR_PERMITIDO`), y se sigue verificando el servidor real antes de grabar | Quitar el candado |
| **Tablas** | Migración que **adopta** las tablas existentes (las crea solo si no existen) y agrega `ejecucion_id`. Las horas nuevas se guardan en UTC | Tablas nuevas y copia de datos, que deja dos fuentes de verdad durante el corte |
| **OCR** | `requirements-contrasenas.txt` con `torch` para CPU. El lector se carga la primera vez que se usa. Poppler y Crystal quedan fuera de git, con su ruta en una variable (`CONTRASENAS_POPPLER_DIR`, `CONTRASENAS_CRYSTAL_DIR`) | Dejar los binarios versionados (A5) |
| **Interruptores** | Los mismos, renombrados `CONTRASENAS_*`, con los mismos valores por defecto (todo apagado) | — |

---

## 4. Plan de trabajo

Cada fase va en su propia rama `feature/contrasenas-<fase>`, se fusiona en `dev` y se sube a `dev`
solo cuando se pide (ver [FORMA_DE_TRABAJO.md](FORMA_DE_TRABAJO.md)). **Ninguna fase escribe en
STOD ni lee el buzón real hasta la fase 6.**

| Fase | Contenido | Hecho cuando | Tamaño |
|---|---|---|---|
| **0. Preparación** (sin código) | Confirmar las decisiones de la sección 5. Commit de los cambios pendientes del prototipo, y fijar ese commit como la versión que se traslada. Confirmar en el 70 el runtime de Crystal, el espacio para `torch` y el acceso de SYSTEM a la carpeta de contraseñas | Decisiones anotadas en [PLAN_DE_TRABAJO.md](PLAN_DE_TRABAJO.md) | S |
| **1. Esqueleto y datos** ✅ spec 001 | Módulo, niveles, modelos que adoptan las tablas, migración y una pantalla de trámites **de solo lectura** con los datos reales del prototipo | Juego mínimo de AGREGAR_MODULO.md §9 y la migración probada en SQLite con las tablas ya creadas y sin ellas | M |
| **2. Lógica trasladada** | `servicios/` (extracción, conciliación, propuesta, fecha de cheque, emisión), copiados con sus pruebas unitarias adaptadas a los fixtures del hub | Las ~594 pruebas pasan en ORBIT | L |
| **3. Adaptadores** | Buzón, STOD (lectura), carpeta y Crystal, con `Protocol` y simulados. Se corrigen **C2** (nombres de adjuntos) y **A6** (sin respaldo local silencioso) | Pruebas de nombres maliciosos, de STOD caído y de carpeta no disponible | M |
| **4. Tarea `procesar`** | Un correo de principio a fin, con la ejecución exclusiva y logs del hub, y sin commits propios salvo el de `GRABANDO` (documentado) | Pruebas de proceso de correo trasladadas y una ejecución en el tablero de ejecuciones | M |
| **5. Panel completo** | Detalle y validación, Aceptar, impresión, paquete del gerente, reporte por gerente, autorizadores, terceros, anular, cambiar autorizador y control de correos. CSP sin JavaScript en línea, y el lápiz y el selector de hojas en archivos `.js`. Se corrige **C3** | Pruebas del panel trasladadas, prueba de doble Aceptar concurrente y e2e de Aceptar con STOD simulado | L |
| **6. Corte en pruebas** | Apagar el robot del prototipo, crear la tarea programada en el 70 y activar los interruptores con los mismos valores que tiene hoy el prototipo. Revisar la primera hora como en corte de caja | Primera hora de correos procesados sin errores y contraseñas iguales a las que habría hecho el prototipo | S |
| **7. Retiro del prototipo** | Retirar el robot y el panel viejos, y archivar el repositorio | Una semana sin incidentes | S |

**Producción** (STOD .180, carpeta de producción y correos al proveedor) queda **fuera de este
plan:** cada interruptor se enciende con la autorización del responsable, como hoy.

---

## 5. Decisiones pendientes

1. **Conexión a STOD:** ¿adaptador propio con el login del robot (recomendado) o conexión
   compartida del hub? Ver la tabla de la sección 3.
2. **Quién anula y cambia autorizador:** ¿*Administra* (recomendado) u *Opera*?
3. **Intervalo de la tarea:** 2 min propuesto. Hoy es cada 60 s, pero el OCR puede tardar más.
4. **Fecha del corte (fase 6):** se puede leer el buzón con **un solo lector a la vez**. El
   prototipo se apaga antes de encender la tarea.
5. **Graph:** se elimina (M2).

## 6. Riesgos del traslado

| Riesgo | Mitigación |
|---|---|
| Regresión en la lectura de documentos (A7) | Se trasladan sin reescribir y con sus pruebas; en la fase 6 se comparan los resultados contra los del prototipo |
| Doble grabación en STOD durante el corte | Prototipo apagado antes de la tarea, `UPDATE` condicional (C3) y revalidación en STOD antes de grabar |
| Instalación de `torch` y Crystal en el 70 bajo SYSTEM | Se verifica en la fase 0, antes de escribir código que dependa de eso |
| Dos escritores sobre `CONTRASENAS_*` | El panel del prototipo se apaga en la fase 6 junto con el robot |
