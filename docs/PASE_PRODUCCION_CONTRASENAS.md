# Pase a producción: Contraseñas de pago

Hoja de ruta para que, con la orden «sale a producción», el módulo `contrasenas` pase de pruebas a
producción en un solo recorrido. Detalle técnico de cada conexión: [PLAN_INTEGRACION_CONTRASENAS.md §7](PLAN_INTEGRACION_CONTRASENAS.md#7-lo-apagado-y-las-conexiones-pruebas-y-producción).
Sin usuarios, contraseñas ni correos: viven en el `.env`, que no se versiona.

Estado al 14/12/2026.

**Resumen: lo que falta para salir (14/12/2026)**

Antes de la orden:

| # | Qué | Quién | ¿Frena el pase? |
|---|---|---|---|
| 1 | La **fecha** del pase y la orden «sale a producción», que trae la autorización para grabar en STOD de producción (E10) | Responsable | Sí |
| 2 | ~~Emisión automática (D6)~~ **Decidido 14/12:** se enciende con la orden del pase. **15/12:** sin límite de contraseñas por día | Responsable | — |
| 3 | ~~Commit, fusión y push~~ **Hecho 14/12:** todo está en `dev` y el .70 se actualizó a las 12:34 (candados, protección del número y comando del pase) | Desarrollo | — |
| 4 | Cambiar las contraseñas que quedaron escritas en el chat (D5) | TI | No, pero conviene |
| 5 | ~~Series en otras empresas (E12)~~ **Decidido 14/12:** por ahora el robot solo hace Canella; las demás empresas siguen a mano | Responsable | — |
| 6 | Correos (E7): **se encienden con la orden del pase.** El código está listo. Ese día: los 12 avisos en `CONTRASENAS_AVISOS_PROVEEDOR`, las 2 copias fijas que hoy pone STOD (`CPRO_ObtenerCorreoProveedor`) en `CONTRASENAS_CONTRASENA_COPIAS_*`, `CONTRASENAS_ENVIAR_CONTRASENA_PROVEEDOR=1` y el modo (`prueba` con una dirección de Tesorería, o directo `produccion`). La firma es opcional: sin ella sale «Departamento de Tesorería» | Responsable y Desarrollo | Solo para encender correos |
| 7 | ~~Probar que el .70 puede enviar por `srv-ex2010` (E8)~~ **Hecho el 15/12/2026** | Desarrollo y TI | — |
| 8 | ~~Ensayo en pruebas~~ **Hecho 14/12/2026 14:42:** el robot corre en el .70, todavía contra STOD de pruebas. Tareas «ORBIT - Contrasenas revisar_buzon» (cada minuto) y «ORBIT - Contrasenas revisar_forma_pago» (cada 30 min; **desde el 15/12/2026 cada minuto, en el segundo :21**, para no cruzarse con el buzón, que arranca en el :51), como SYSTEM, en `C:\ORBIT`, con `--proceso robot-contrasenas-70`. Corridas de prueba a mano: las dos en `sin_cambios`, sin error. Las tareas `\ORBIT\` de la PC se borraron | Desarrollo | — |

**Revisión del 14/12/2026 (hallazgos nuevos, solo lectura):**

| # | Hallazgo | Qué hacer | Quién | ¿Frena? |
|---|---|---|---|---|
| F1 | La base `AUTOMATE_CANELLA` (en el .70) **nunca se ha respaldado** (`msdb` sin registros) y está en recuperación `FULL`. Desde el pase guardará datos de producción (panel, correos procesados) | Programar respaldos (completo diario y de log, o pasarla a `SIMPLE`). **14/12:** se hizo una copia manual verificada (`COPY_ONLY`, 6.5 MB) en la carpeta del responsable (`Documents\CONTABILIDAD\CONTRASEÑAS CONTRASEÑAS PROVEEDORES AUTOMATIZACION\repaldo bd`); los respaldos periódicos siguen pendientes | TI/DBA | Sí, recomendado |
| F2 | El robot entra al buzón con la **cuenta personal** de quien atiende Tesorería. Si esa contraseña cambia o vence, el robot deja de leer correos | Cuenta de servicio con acceso al buzón, o anotar que al cambiar la contraseña se actualiza el `.env` del .70 | TI y responsable | No |
| F3 | **No hay alerta si el robot falla**: solo se ve en Ejecuciones del panel | Aviso por correo a desarrollo tras varios errores seguidos (cambio pequeño en ORBIT) | Desarrollo | No |
| F4 | ~~`.env` del .70 incompleto~~ **Resuelto 14/12 (para pruebas):** se agregaron las 14 variables de contraseñas que faltaban (buzón, emisión, rutas de Crystal, Poppler, OCR y la carpeta `E:\AUTOMATIZACION_CONTRASEÑAS`), copiadas del `.env` de la PC. Las claves viajaron cifradas en una tarea de un solo uso con SYSTEM, ya borrada, sin mostrarse. No se tocó ninguna variable existente; respaldo previo en `C:\ORBIT\instance\env_respaldos\`. Sigue apuntando a STOD de pruebas y con correos apagados | El día del pase solo se cambian las líneas marcadas en §6 | Desarrollo | — |
| F5 | ~~Red desde el .70~~ **Comprobado 14/12:** `owa.canella.com.gt:443` responde (EWS pide credenciales: 401), `srv-ex2010:25` responde y acepta el saludo desde el .70 (srv-ex2016-B) y STOD producción `128.1.200.180:1433` está abierto. En el .70 el código del robot (`correo`, `ocr`, `emision`) carga con Python 3.13; `pase` llegó con el push del 14/12 | — | — | — |
| F6 | Crear las tareas del robot en el .70 (como SYSTEM, desde la PC) pide la autorización explícita del responsable en ese momento: el control de seguridad del asistente lo bloquea sin ella. No es un trámite con TI | El responsable lo autoriza ese día, o corre por escritorio remoto un script preparado | Responsable y Desarrollo | Sí, el día del pase |
| F7 | El .70 tiene 60 GB de memoria y 2.7 GB libres; SQL Server usa 15 GB y puede llegar a 45 GB. El OCR usa 1 a 2 GB por corrida con documentos escaneados | Vigilar los primeros días; si falta, TI baja el máximo de SQL Server | TI | No |
| F8 | Corte de correos: `CONTRASENAS_CORREO_DESDE` y `CONTRASENAS_STOD_GRABAR_DESDE` deben ser **el momento exacto en que se apaga el robot de la PC** (paso 1). Lo llegado antes lo termina Tesorería a mano, como hoy | **Decidido 14/12:** no hay corte para Tesorería; los correos siguen entrando sin pausa. Las dos variables igual se ponen en la hora del cambio (requisito técnico). Lo que el robot de la PC ya procesó contra STOD de pruebas no se reprocesa: ese día se saca la lista de esas solicitudes desde el respaldo del pase | Desarrollo | Sí, el día del pase |
| F9 | Después del pase, **todo push a `dev` se despliega en producción** (el .70), también los de otras personas del equipo | Acordar con el equipo cómo se sube a `dev` desde ese día | Responsable | No |
| F11 | Hoy las tareas de la PC y las del .70 registrarían el mismo nombre de proceso (`robot-contrasenas`): en Ejecuciones no se distinguiría cuál corrió. Si la PC siguiera corriendo, procesaría correos de producción con su `.env` de pruebas (STOD de pruebas) | En el .70, crear las tareas con `--proceso robot-contrasenas-70`; quitar las de la PC (paso 1) y comprobarlo con la lista del §4, paso 8 | Desarrollo | Sí, el día del pase |
| F10 | En el panel solo `cpalacios` opera el módulo (nivel «administra») | Decidir si alguien la cubre en vacaciones y darle permiso | Responsable | No |

Ya resuelto: servidor y carpeta (.70), STOD producción (usuario, permisos, SAP), herramientas del robot en el .70 (E9),
formatos de Crystal, comando del pase, corte por fecha, robot que no queda trabado y número repetido (E11).

Todo lo demás está listo o se hace el mismo día del pase (§4).

**Decisiones del 13/12/2026:**
- STOD (lectura y escritura) pasa a producción: 128.1.200.180, base `STOD_SAPBONE`.
- La base `AUTOMATE_CANELLA` sigue en pruebas (.70) hasta nueva orden.
- La carpeta de documentos es `E:\contabilidad\AUTOMATIZACION_CONTRASEÑAS`, en el .70, con el mismo árbol de hoy:
  `Aceptadas|Rechazadas\<empresa>\<año>\<MM-Mes>\<día>\NIT-<nit>\<gerente>\OC-<número>` (o `SIN-OC <hora>`),
  con `OC-*.pdf`, `FAC-*.pdf`, `_paginas_oc.json` y, al generarse, `Contrasena_STOD_<serie>-<número>.pdf`.
- Los correos siguen apagados hasta la orden.
- El panel arranca **limpio** (§5).

## 1. Listo

| Pieza | Estado |
|---|---|
| Las siete pestañas del módulo (bandeja, validación, emisión, anulación, autorizadores, proveedores, reportes) | Hechas y probadas: 1528 pruebas unitarias e integración, 46 de navegador |
| Robot `revisar_buzon` y `revisar_forma_pago` | Funcionando en pruebas **en el .70** desde el 14/12 (resumen, punto 8). La PC de desarrollo ya no tiene tareas |
| Escritura en STOD (P1/P2, anular, cambiar autorizador) | Funcionando en STOD de pruebas |
| PDF de Crystal (contraseña y reporte por gerente) | Funcionando contra STOD de pruebas |
| Despliegue automático de `dev` al 70 | Funcionando (GitHub Actions) |
| Robot que no queda trabado | Hecho el 13/12: si Windows corta una corrida, la siguiente vuelta la libera al momento en vez de esperar 2 horas (`app/core/candados.py`, [EJECUCIONES.md](EJECUCIONES.md#ejecuciones-interrumpidas)) |
| Avisos al proveedor (13 casos) y correo de la contraseña | Hechos y probados: documentos_incompletos, duplicados, monto, facturas_repetidas, documentos_pendientes, nit, ilegible, falta_factura, oc_en_cero, oc_pagada, oc_otro_proveedor y documentos_en_imagen (16/12/2026). El 13, ya_recibidos (16/12/2026), se enciende con duplicados. Apagados hasta la orden |
| Firma y copias de los correos | Salen del `.env` (`CONTRASENAS_AVISOS_CONTACTO_*`, `CONTRASENAS_CONTRASENA_COPIAS_*`) |

## 2. Deshabilitado a propósito (interruptores)

| Interruptor | Hoy | En producción |
|---|---|---|
| `CONTRASENAS_NOTIFICACIONES_MODO` | `log`: no sale ningún correo | `prueba` unos días, luego `produccion` |
| `CONTRASENAS_AVISOS_PROVEEDOR` | Vacío: ningún aviso | Los que elija Tesorería |
| `CONTRASENAS_ENVIAR_CONTRASENA_PROVEEDOR` | Apagado | Decide Tesorería |
| `CONTRASENAS_CONTRASENA_COPIAS_CANELLA` | Vacío: la copia de la contraseña solo le llega a quien la acepta en STOD | Las copias fijas de STOD, entre ellas Tesorería (Carol Palacios). Sin esa copia, la regla de Outlook no lleva el correo a la carpeta **PROVEEDORES** (16/12/2026) |
| `CONTRASENAS_CORREO_MARCAR_LEIDOS` / `_MOVER_GENERADOS` | `0`: el buzón no se toca | Decide Tesorería |
| `CONTRASENAS_STOD_GRABAR` | `1`, solo STOD de pruebas | `1` tras quitar el candado (§3, punto C1) |
| `CONTRASENAS_EMISION_AUTOMATICA` / `_MAX_POR_DIA` | `1`, sin límite por día | `1`, sin límite (`_MAX_POR_DIA` vacío o `0`; decidido 15/12/2026) |

## 3. Falta

### Candados de código (los hace desarrollo cuando haya autorización)

| # | Qué | Dónde |
|---|---|---|
| C1 | **Preparado el 16/12/2026** en la rama `feature/contrasenas-produccion`, sin unir a `dev` ni subir. El candado doble deja grabar en pruebas (`128.1.200.70` → `SRV-DESAIT5/STOD_SAPBONE`) y en producción (`128.1.200.180` → `SRV-STOD2022/STOD_SAPBONE`, confirmado con una consulta el 16/12). En producción, además, nada se escribe (ni grabar, ni anular, ni cambiar el autorizador) sin `CONTRASENAS_STOD_GRABAR_DESDE` | `app/modulos/contrasenas/stod_escritura.py` |
| C2 | **Preparado el 16/12/2026** en la misma rama: los generadores de PDF aceptan `SRV-DESAIT5` y `SRV-STOD2022`. Compilan sin errores y el nuevo sacó bien el PDF de una contraseña de STOD de pruebas. Falta recompilarlos en el .70 el día del pase (§4, paso 0) | `crystal_pdf/GenerarPdfContrasena.cs`, `GenerarReporteDiario.cs` |
| C3 | **Preparado el 16/12/2026** en la misma rama: el despliegue ya no fija el servidor de STOD. Lo decide el `.env` del .70, así que subir el código no cambia de STOD por sí solo: el cambio se hace a mano en el paso 4 | `scripts/despliegue.psd1` (sección `Env`) |
| C4 | ~~Despliegue de producción~~ **Resuelto 13/12:** producción es el mismo .70, que se actualiza con cada push a `dev` | `.github/workflows/despliegue-pruebas.yml` |
| C5 | ~~Fecha de corte~~ **Hecho el 13/12/2026:** en STOD de producción solo se graban (Aceptar, emisión automática y `revisar_forma_pago`) las solicitudes de correos llegados desde `CONTRASENAS_STOD_GRABAR_DESDE`. Si esa variable está vacía o no es válida, no se graba nada en producción. En STOD de pruebas no aplica | `reglas.motivo_anterior_al_pase`, `validacion.py`, `robot/emision.py` |
| C6 | ~~Comando del pase~~ **Hecho el 13/12/2026:** `flask --app wsgi contrasenas pase-produccion revisar\|respaldar\|limpiar` (§5) | `app/modulos/contrasenas/pase.py`, `cli.py` |
| C7 | ~~Textos «STOD de pruebas»~~ **Hecho el 16/12/2026:** la pantalla, las confirmaciones y los mensajes dicen «STOD de pruebas» solo mientras `CONTRASENAS_STOD_SERVIDOR` sea `128.1.200.70`. Con el servidor de producción dicen «STOD», sin tocar código. Los avisos de los candados (C1) nombran el STOD configurado | `configuracion.ConfiguracionStod.nombre` |

### Lo que falta confirmar

| # | Qué | Quién |
|---|---|---|
| D1 | ~~Servidor~~ **Confirmado 13/12:** el ORBIT de producción es el del .70 (`C:\ORBIT`), que se actualiza solo con cada push a `dev` | Responsable |
| D2 | **Confirmado 13/12:** en producción el robot corre en el .70. Al 13/12 el .70 solo tiene la tarea «ORBIT - Corte de caja»; el robot de contraseñas corre en la PC de desarrollo (`\ORBIT\`). El día del pase se crean las dos tareas en el .70 y se quitan de la PC: un solo lector del buzón | Desarrollo |
| D3 | ~~Permiso a los formatos de Crystal de STOD producción~~ **Ya no frena (14/12):** el .70 tiene su copia de los `.rpt`, igual a la de producción. El permiso solo serviría para traer solo un formato que STOD cambie | TI |
| D4 | Carpeta de producción: `E:\contabilidad\AUTOMATIZACION_CONTRASEÑAS` en el .70 (decisión del 13/12), compartida el 13/12 como `\\128.1.200.70\AUTOMATIZACION_CONTRASEÑAS2` (visible y vacía). **Resuelto:** como el robot y el panel corren en el mismo .70, el `.env` usa la ruta local `E:\…`, no la compartida. Las tareas de ORBIT y el servicio del panel corren como SYSTEM, que tiene Control total en la carpeta, así que `itcanella` no hace falta. Recomendado: quitar «Todos» (hoy puede leer). El día del pase se confirma la primera escritura | TI |
| D5 | Cambiar las contraseñas de `usrStod`, `usrSap` y `ROBOT_STOD`, que quedaron escritas en el chat | TI |
| D6 | ~~Emisión automática y tope~~ **Decidido:** encendida con el pase (14/12) y sin límite por día (15/12) | Tesorería |

### Insumos externos

| # | Qué | Quién |
|---|---|---|
| E1 | ~~Login del robot en STOD de producción~~ **Confirmado 13/12:** `usrSTOD` entra a SRV-STOD2022/STOD_SAPBONE y tiene `EXECUTE` sobre P1, P2, anular y cambiar autorizador | TI/DBA |
| E2 | ~~`CPRO_Empresa` de producción~~ **Confirmado 13/12:** apunta a los mismos SAP que pruebas | TI/DBA |
| E3 | ~~Usuario que firma~~ **Confirmado 13/12:** `ROBOT_STOD` existe en STOD de producción, activo y con rol | TI/DBA y Tesorería |
| E4 | ~~Servidor y base de producción~~ **Resuelto 13/12:** ORBIT de producción es el .70 y la base sigue siendo la de pruebas hasta nueva orden | TI/DBA |
| E5 | ~~Carpeta en 128.1.200.171~~ **Reemplazado por D4** | TI |
| E6 | Buzón: el mismo de Tesorería que se usa en pruebas. `CONTRASENAS_CORREO_DESDE` se pone en la fecha y hora del pase (§4, paso 4) | Desarrollo, el día del pase |
| E7 | Dirección de desvío para el modo `prueba`, avisos a encender, copias y firma de los correos | Tesorería |
| E8 | ~~Envío por `srv-ex2010` desde el .70~~ **Hecho el 15/12/2026 09:52:** una tarea de un solo uso con SYSTEM envió desde el .70 (srv-desait5) un correo de contraseña de ejemplo a una dirección de Desarrollo: «Enviada». La tarea y sus archivos se borraron. Ese mismo día srv-ex2010 rechazaba la PC de desarrollo (128.1.3.129) con «421 4.3.2 Service not available», así que el permiso de envío depende del equipo: si el .70 deja de poder enviar, lo revisa TI | Desarrollo y TI |
| E9 | ~~Herramientas del robot en el .70~~ **Hecho el 14/12/2026**, ya con 72 GB libres en C:. Se instaló en `C:\ORBIT\instance\`, igual que en la PC: Poppler 24.07.0 (`contrasenas_poppler`), los `.rpt` y los dos generadores de Crystal compilados en el .70 contra su runtime 13.0.16 (`contrasenas_crystal`), la carpeta `contrasenas_ocr_cache` y los modelos del OCR en el perfil de SYSTEM (`C:\Windows\System32\config\systemprofile\.EasyOCR\model`). Comprobado en el .70: `pdftoppm` responde, compilación sin errores y el OCR carga los modelos sin descargar nada. Se hizo con una tarea de un solo uso con SYSTEM, que ya se borró, igual que la copia temporal. Las tres rutas ya están en el `.env` del .70 (14/12, F4). Falta recompilar los generadores después de C2 | Desarrollo |
| E10 | ~~Autorización para grabar en STOD de producción~~ **14/12:** el responsable la da con la orden del pase; hasta entonces no se graba nada en producción. Encender correos: con su orden aparte | Responsable |
| E11 | Revisado en STOD producción el 14/12 (solo consultas). `CPRO_InsertarContrasenasP1` toma el número de `CPRO_Parametros` (lee, suma 1, graba) **sin bloqueo de actualización**, y la base tiene `READ_COMMITTED_SNAPSHOT` encendido. `ROBOT_STOD` y CPALACIOS usan el mismo contador (Id_Parametro 15: Canella, serie A, en 96582). Si una grabación manual empieza mientras la del robot está abierta (P1, las P2 y las revisiones: menos de un segundo), STOD le da a la manual el mismo número. `CPRO_ContrasenasMaestro` no tiene índice único por empresa, serie y número, así que nada lo impide. En la serie A no hay repetidos desde 2023 (hubo en 2019, 2021 y 2022, solo con personas). ORBIT ya revisa antes y después de P1 que su número sea el esperado y, si no, deshace todo; pero el repetido lo recibiría la grabación manual. Opciones: (a) serie propia para el robot (decisión de Tesorería, la hace el DBA); (b) que el DBA lea el número con `UPDLOCK` o con `UPDATE … SET @Numero = Numero, Numero = Numero + 1` en P1; (c) ORBIT detecta un repetido justo después de grabar y avisa a Tesorería, sin borrar nada **Resuelto en ORBIT el 14/12/2026, sin cambiar STOD ni la serie (decisión del responsable):** justo antes de confirmar, `grabar_contrasena` revisa (1) que ninguna otra contraseña tenga su serie y número y (2) que ninguna sesión de STOD esté esperando a su transacción (`sys.dm_exec_requests`; `usrSTOD` tiene `VIEW SERVER STATE` en producción y en pruebas). Si pasa algo de eso, o si el contador avanzó antes de P1, deshace todo: la persona se queda con su número y el robot reintenta hasta 3 veces, con un segundo entre intentos. Queda una ventana de milésimas de segundo, la misma que hoy existe entre dos personas | Desarrollo |
| E12 | `ROBOT_STOD` tiene serie solo en Canella (A). CPALACIOS además usa D (empresa 3), MQ (4), VE (5), I (6) e IP (2): en 2026 fueron 124 de 7,371. Para que el robot grabe en esas empresas, el DBA debe agregar `ROBOT_STOD` a esos parámetros. Mientras no esté, ORBIT bloquea la grabación (exige una sola serie) y la contraseña se hace a mano | TI/DBA y Tesorería |

## 4. La orden: «sale a producción»

Requisito: todo §3 resuelto. Entonces, en este orden:

El orden importa: **nada de pruebas debe llegar a STOD de producción**. Producción arranca desde cero. Por eso
se apaga el robot y se limpia el panel **antes** de apuntar a STOD .180.

0. **Verificar E9:** Poppler, el OCR y Crystal ya están instalados en el .70 (14/12). Ese día, recompilar los generadores
   tras C2 (`compilar.ps1 -Salida C:\ORBIT\instance\contrasenas_crystal`).
1. **Apagar el robot de pruebas** donde esté corriendo: las tareas `\ORBIT\` de la PC de desarrollo o, si ya
   se pasó (resumen, punto 8), deshabilitar las dos del .70 mientras dura el pase. Un solo lector del buzón.
   Anotar la hora: es la de `CONTRASENAS_STOD_GRABAR_DESDE` y `CONTRASENAS_CORREO_DESDE`.
2. **Limpiar el panel** con el comando del pase: revisar → respaldar → limpiar (§5). La base sigue siendo
   la de pruebas, pero queda sin ninguna solicitud.
3. **Código:** unir la rama `feature/contrasenas-produccion` (C1, C2 y C3, ya preparada) a `dev` y subirla. El .70 se
   actualiza solo y sigue en STOD de pruebas hasta el paso 4.
4. **`.env` de producción** (valores en §6), con `CONTRASENAS_STOD_GRABAR_DESDE` y `CONTRASENAS_CORREO_DESDE`
   en la fecha y hora del pase.
5. **Volver a habilitar las tareas del .70** (ya existen desde el 14/12, resumen punto 8).
6. **Prueba de humo:** una corrida a mano de `revisar_buzon` termina en `exito` o `sin_cambios`; una
   contraseña emitida aparece en STOD de producción con su PDF.
7. **Correos:** `prueba` → revisar el desvío → `produccion`. Con la primera contraseña real, confirmar que la copia
   llegó al buzón de Tesorería y que su regla de Outlook la dejó en la carpeta **PROVEEDORES**, igual que las de STOD
   (mismo remitente, «Canella-Proveedores» stod@canella.com.gt, y mismo asunto, «Contraseña de pago»).
8. **Comprobar dónde corre el robot** (desde la PC, solo lectura):
   - PC: `Get-ScheduledTask -TaskPath "\ORBIT\"` no devuelve tareas de contraseñas.
   - .70: `schtasks /s 128.1.200.70 /query` muestra las dos tareas de contraseñas, con último resultado 0.
   - Panel → Ejecuciones: las corridas nuevas dicen «proceso: robot-contrasenas-70», y después de la hora de corte no aparece ninguna «robot-contrasenas» (la de la PC).
   - Base: `SELECT proceso, MAX(inicio) FROM HUB_EJECUCIONES WHERE modulo_id = 'contrasenas' GROUP BY proceso`.

Vuelta atrás: apagar las dos tareas y poner `CONTRASENAS_STOD_GRABAR=0` y `CONTRASENAS_NOTIFICACIONES_MODO=log`.

## 5. Limpieza del panel el día del pase

Decisión del responsable (13/12/2026): el panel arranca sin ninguna solicitud aceptada, rechazada ni pendiente,
para evitar duplicados en STOD de producción. Se hace solo con la orden «sale a producción», en tres pasos:

1. **Revisar** (no toca nada): cuántos registros se borrarían de cada tabla.
2. **Respaldar:** copia completa de lo que se va a borrar, en un archivo fuera del repositorio. Se informa
   dónde quedó.
3. **Limpiar:** borra solo las tablas de abajo.

| Tabla | Qué se hace | Por qué |
|---|---|---|
| `CONTRASENAS_SOLICITUDES` (panel: aceptadas, rechazadas, pendientes y generadas) | Respaldar y borrar | Que nadie acepte algo viejo |
| `CONTRASENAS_FACTURAS_BACKLOG` (facturas registradas por el robot) | Respaldar y borrar | Son de pruebas: marcarían como duplicada una factura real |
| `CONTRASENAS_ANULACIONES` y `CONTRASENAS_CAMBIOS_AUTORIZADOR` | Respaldar y borrar | Son operaciones hechas en STOD de pruebas |
| `CONTRASENAS_CORREOS_PROCESADOS` | **No se borra nunca** | Es la lista de correos ya leídos. Sin ella, el robot reprocesaría los más de 4,000 correos del buzón |
| `CONTRASENAS_MAPEO_AUTORIZADOR`, `_GERENTE_POR_DEPARTAMENTO`, `_PERSONAS_EXCLUIDAS`, `_PROVEEDORES_CONFIG`, `_PROVEEDORES_TERCEROS` | Se conservan | Configuración de Tesorería |

Además, como doble seguro:
- La fecha de corte (C5, `CONTRASENAS_STOD_GRABAR_DESDE`) impide grabar en STOD de producción una solicitud de un
  correo anterior al pase, aunque alguien se salte el orden. Sin esa fecha no se graba nada en producción.
- `CONTRASENAS_CORREO_DESDE` se pone en la fecha y hora del pase.

Los PDF de pruebas que están en la carpeta de documentos no se borran.

### Comandos (en la carpeta de ORBIT, con su `.env`)

```bash
# 1. Revisar: solo cuenta, no cambia nada
flask --app wsgi contrasenas pase-produccion revisar

# 2. Respaldar: guarda un JSON en instance\respaldos_pase (o en --carpeta) y muestra la ruta
flask --app wsgi contrasenas pase-produccion respaldar

# 3. Limpiar: pide escribir «SALE A PRODUCCION»
flask --app wsgi contrasenas pase-produccion limpiar --respaldo "<ruta que mostró el paso 2>"
```

**En producción está prohibido borrar.** La limpieza solo borra en la base de ORBIT de pruebas
(`AUTOMATE_CANELLA` en 128.1.200.70). Nunca toca STOD ni SAP: en STOD el módulo solo crea, anula y cambia el
autorizador con los procedimientos oficiales, y sus consultas rechazan cualquier `DELETE`.

El comando no borra nada si:
- la base no es la de pruebas (128.1.200.70), porque en producción está prohibido borrar;
- falta la frase de confirmación;
- el respaldo no existe o no es un respaldo del pase;
- entró o se borró algún registro después del respaldo (hay que volver a respaldar).

Si algo falla a medias, se deshace todo.

Antes de limpiar, apagar las tareas del robot para que no entre un correo a mitad de la limpieza.

Conteo del 13/12/2026 en la base de pruebas, para tener referencia:

| Se borran | | Se conservan | |
|---|---:|---|---:|
| Solicitudes | 2,056 | Correos procesados | 2,826 |
| Facturas del backlog | 1,408 | Autorizadores del panel | 84 |
| Anulaciones | 3 | Gerente por departamento | 2 |
| Cambios de autorizador | 4 | Personas excluidas | 5 |
| | | Reglas de proveedores | 2 |

## 6. `.env` de producción (plantilla)

Desde el 14/12 el `.env` del .70 ya tiene todo lo de contraseñas con valores de pruebas (F4). El día del
pase no se arma de cero; solo cambia esto:

**Preparado el 16/12/2026:** las líneas listas para pegar, con las copias fijas leídas de STOD de producción (`CPRO_ObtenerCorreoProveedor`: las mismas 2 para las 6 empresas) más la que pidió el responsable, y los 12 avisos, están en `pase_produccion_env.txt`, en la carpeta del responsable (`Documents\CONTABILIDAD\CONTRASEÑAS CONTRASEÑAS PROVEEDORES AUTOMATIZACION`). Quedan apagadas hasta la orden.

| Variable | Pruebas (hoy) | Producción |
|---|---|---|
| `CONTRASENAS_STOD_SERVIDOR` | `128.1.200.70` | `128.1.200.180`, a mano en el `.env` del .70 (desde C3 el despliegue no lo cambia) |
| `CONTRASENAS_STOD_USUARIO` / `_CONTRASENA` | Los de pruebas | Los de producción (E1), si son distintos: los pega el responsable por escritorio remoto |
| `CONTRASENAS_STOD_GRABAR_DESDE` | No está | Nueva: la hora del paso 1 de §4 |
| `CONTRASENAS_CORREO_DESDE` | `2026-11-05T08:12` | La hora del paso 1 de §4 |
| `CONTRASENAS_CARPETA` | `E:\AUTOMATIZACION_CONTRASEÑAS` | `E:\contabilidad\AUTOMATIZACION_CONTRASEÑAS` |
| `CONTRASENAS_CORREO_MOVER_GENERADOS` | `0` | `1` |
| Correos (`NOTIFICACIONES_*`, `AVISOS_*`, `ENVIAR_CONTRASENA_PROVEEDOR`, `CONTRASENA_COPIAS_*`) | No están (apagados) | Nuevas, como abajo |

Lo demás (buzón, emisión, Crystal, Poppler, OCR, formatos) queda igual. Referencia completa:

```ini
CONTRASENAS_STOD_SERVIDOR=128.1.200.180
CONTRASENAS_STOD_BASE=STOD_SAPBONE
CONTRASENAS_STOD_USUARIO=            # E1
CONTRASENAS_STOD_CONTRASENA=         # E1
CONTRASENAS_STOD_USUARIO_ROBOT=      # E3
CONTRASENAS_STOD_GRABAR=1
CONTRASENAS_STOD_GRABAR_DESDE=       # el mismo momento que CORREO_DESDE (F8), hora de Guatemala, p. ej. 2027-01-04T08:00
CONTRASENAS_CARPETA=E:\contabilidad\AUTOMATIZACION_CONTRASEÑAS
CONTRASENAS_OWA_SERVIDOR=owa.canella.com.gt
CONTRASENAS_OWA_USUARIO=             # E6
CONTRASENAS_OWA_CONTRASENA=          # E6
CONTRASENAS_OWA_CORREO=              # E6
CONTRASENAS_CORREO_DESDE=            # momento exacto en que se apaga el robot de la PC (F8)
CONTRASENAS_CORREO_MARCAR_LEIDOS=0     # por decidir
CONTRASENAS_CORREO_MOVER_GENERADOS=1   # decidido: «Contraseñas generadas» se usa desde producción
CONTRASENAS_NOTIFICACIONES_MODO=prueba
CONTRASENAS_NOTIFICACIONES_CORREO_PRUEBA=   # E7
CONTRASENAS_AVISOS_PROVEEDOR=duplicados,documentos_incompletos,monto,facturas_repetidas,documentos_pendientes,nit,ilegible,falta_factura,oc_en_cero,oc_pagada,oc_otro_proveedor,documentos_en_imagen
CONTRASENAS_ENVIAR_CONTRASENA_PROVEEDOR=1
CONTRASENAS_CONTRASENA_COPIAS_CANELLA=      # las 2 copias fijas de CPRO_ObtenerCorreoProveedor (STOD producción), con Tesorería: carpeta PROVEEDORES
CONTRASENAS_CONTRASENA_COPIAS_OTRAS_EMPRESAS=   # E7
CONTRASENAS_AVISOS_CONTACTO_NOMBRE=         # E7
CONTRASENAS_AVISOS_CONTACTO_TELEFONOS=      # E7
CONTRASENAS_AVISOS_CONTACTO_CORREO=         # E7
CONTRASENAS_EMISION_AUTOMATICA=1            # decidido 14/12: se enciende con la orden
CONTRASENAS_EMISION_MAX_POR_DIA=0            # decidido 15/12: sin límite (vacío también)
CONTRASENAS_STOD_FORMATOS_DIR=               # vacío: SYSTEM del .70 no entra al .180; se usan los .rpt locales
CONTRASENAS_CRYSTAL_DIR=C:\ORBIT\instance\contrasenas_crystal
CONTRASENAS_POPPLER_DIR=C:\ORBIT\instance\contrasenas_poppler\poppler-24.07.0\Library\bin
CONTRASENAS_OCR_CACHE=C:\ORBIT\instance\contrasenas_ocr_cache
```
