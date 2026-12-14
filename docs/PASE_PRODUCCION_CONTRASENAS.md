# Pase a producción: Contraseñas de pago

Hoja de ruta para que, con la orden «sale a producción», el módulo `contrasenas` pase de pruebas a
producción en un solo recorrido. Detalle técnico de cada conexión: [PLAN_INTEGRACION_CONTRASENAS.md §7](PLAN_INTEGRACION_CONTRASENAS.md#7-lo-apagado-y-las-conexiones-pruebas-y-producción).
Sin usuarios, contraseñas ni correos: viven en el `.env`, que no se versiona.

Estado al 13/12/2026.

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
| Robot `revisar_buzon` y `revisar_forma_pago` | Funcionando en pruebas (tareas `\ORBIT\` de la PC de desarrollo) |
| Escritura en STOD (P1/P2, anular, cambiar autorizador) | Funcionando en STOD de pruebas |
| PDF de Crystal (contraseña y reporte por gerente) | Funcionando contra STOD de pruebas |
| Despliegue automático de `dev` al 70 | Funcionando (GitHub Actions) |
| Robot que no queda trabado | Hecho el 13/12: si Windows corta una corrida, la siguiente vuelta la libera al momento en vez de esperar 2 horas (`app/core/candados.py`, [EJECUCIONES.md](EJECUCIONES.md#ejecuciones-interrumpidas)) |
| Firma y copias de los correos | Salen del `.env` (`CONTRASENAS_AVISOS_CONTACTO_*`, `CONTRASENAS_CONTRASENA_COPIAS_*`) |

## 2. Deshabilitado a propósito (interruptores)

| Interruptor | Hoy | En producción |
|---|---|---|
| `CONTRASENAS_NOTIFICACIONES_MODO` | `log`: no sale ningún correo | `prueba` unos días, luego `produccion` |
| `CONTRASENAS_AVISOS_PROVEEDOR` | Vacío: ningún aviso | Los que elija Tesorería |
| `CONTRASENAS_ENVIAR_CONTRASENA_PROVEEDOR` | Apagado | Decide Tesorería |
| `CONTRASENAS_CORREO_MARCAR_LEIDOS` / `_MOVER_GENERADOS` | `0`: el buzón no se toca | Decide Tesorería |
| `CONTRASENAS_STOD_GRABAR` | `1`, solo STOD de pruebas | `1` tras quitar el candado (§3, punto C1) |
| `CONTRASENAS_EMISION_AUTOMATICA` / `_MAX_POR_DIA` | `1`, 30 por día (pruebas) | Decide Tesorería (el prototipo la dejaba apagada) |

## 3. Falta

### Candados de código (los hace desarrollo cuando haya autorización)

| # | Qué | Dónde |
|---|---|---|
| C1 | El candado doble solo deja grabar en `128.1.200.70` / `SRV-DESAIT5/STOD_SAPBONE` | `app/modulos/contrasenas/stod_escritura.py` |
| C2 | Los generadores de PDF solo aceptan `SRV-DESAIT5`; hay que recompilarlos | `crystal_pdf/GenerarPdfContrasena.cs`, `GenerarReporteDiario.cs` |
| C3 | El despliegue fija STOD de pruebas en cada actualización | `scripts/despliegue.psd1` (sección `Env`) |
| C4 | ~~Despliegue de producción~~ **Resuelto 13/12:** producción es el mismo .70, que se actualiza con cada push a `dev` | `.github/workflows/despliegue-pruebas.yml` |
| C5 | ~~Fecha de corte~~ **Hecho el 13/12/2026:** en STOD de producción solo se graban (Aceptar, emisión automática y `revisar_forma_pago`) las solicitudes de correos llegados desde `CONTRASENAS_STOD_GRABAR_DESDE`. Si esa variable está vacía o no es válida, no se graba nada en producción. En STOD de pruebas no aplica | `reglas.motivo_anterior_al_pase`, `validacion.py`, `robot/emision.py` |
| C6 | ~~Comando del pase~~ **Hecho el 13/12/2026:** `flask --app wsgi contrasenas pase-produccion revisar\|respaldar\|limpiar` (§5) | `app/modulos/contrasenas/pase.py`, `cli.py` |

### Lo que falta confirmar

| # | Qué | Quién |
|---|---|---|
| D1 | ~~Servidor~~ **Confirmado 13/12:** el ORBIT de producción es el del .70 (`C:\ORBIT`), que se actualiza solo con cada push a `dev` | Responsable |
| D2 | **Confirmado 13/12:** en producción el robot corre en el .70. Al 13/12 el .70 solo tiene la tarea «ORBIT - Corte de caja»; el robot de contraseñas corre en la PC de desarrollo (`\ORBIT\`). El día del pase se crean las dos tareas en el .70 y se quitan de la PC: un solo lector del buzón | Desarrollo |
| D3 | Permiso de lectura a los formatos de Crystal de STOD producción (hoy «permiso denegado») | TI |
| D4 | Carpeta de producción: `E:\contabilidad\AUTOMATIZACION_CONTRASEÑAS` en el .70 (decisión del 13/12), compartida el 13/12 como `\\128.1.200.70\AUTOMATIZACION_CONTRASEÑAS2` (visible y vacía). **Resuelto:** como el robot y el panel corren en el mismo .70, el `.env` usa la ruta local `E:\…`, no la compartida. Las tareas de ORBIT y el servicio del panel corren como SYSTEM, que tiene Control total en la carpeta, así que `itcanella` no hace falta. Recomendado: quitar «Todos» (hoy puede leer). El día del pase se confirma la primera escritura | TI |
| D5 | Cambiar las contraseñas de `usrStod`, `usrSap` y `ROBOT_STOD`, que quedaron escritas en el chat | TI |
| D6 | Si la emisión automática queda encendida en producción y con qué tope por día | Tesorería |

### Insumos externos

| # | Qué | Quién |
|---|---|---|
| E1 | ~~Login del robot en STOD de producción~~ **Confirmado 13/12:** `usrSTOD` entra a SRV-STOD2022/STOD_SAPBONE y tiene `EXECUTE` sobre P1, P2, anular y cambiar autorizador | TI/DBA |
| E2 | ~~`CPRO_Empresa` de producción~~ **Confirmado 13/12:** apunta a los mismos SAP que pruebas | TI/DBA |
| E3 | ~~Usuario que firma~~ **Confirmado 13/12:** `ROBOT_STOD` existe en STOD de producción, activo y con rol | TI/DBA y Tesorería |
| E4 | ~~Servidor y base de producción~~ **Resuelto 13/12:** ORBIT de producción es el .70 y la base sigue siendo la de pruebas hasta nueva orden | TI/DBA |
| E5 | ~~Carpeta en 128.1.200.171~~ **Reemplazado por D4** | TI |
| E6 | Buzón oficial (o el mismo de Tesorería) y fecha de salida para `CONTRASENAS_CORREO_DESDE` | TI y Tesorería |
| E7 | Dirección de desvío para el modo `prueba`, avisos a encender, copias y firma de los correos | Tesorería |
| E8 | Permiso de envío SMTP desde el servidor de producción | TI |
| E9 | Revisado el 13/12 en el .70 (solo lectura). **Ya están:** el runtime de Crystal para .NET (64 y 32 bits), .NET Framework 4.8.1 y, en `C:\ORBIT\.venv`, easyocr, torch y pdf2image. **Faltan:** (a) Poppler, que no está en ningún disco; (b) los modelos del OCR (`.EasyOCR\model`, unos 108 MB) en el perfil de SYSTEM; (c) compilar `GenerarPdfContrasena.exe` y `GenerarReporteDiario.exe` con `crystal_pdf\compilar.ps1` (se recompilan después de C2); (d) copiar los `.rpt` (la copia local de la PC es igual a la de producción). **El 13/12 el disco C: del .70 tenía solo 0.7 GB libres de 600 GB**, así que todo va en `E:` (124 GB libres), por ejemplo `E:\contabilidad\ORBIT_contrasenas\`, con `CONTRASENAS_POPPLER_DIR`, `_CRYSTAL_DIR` y `_OCR_CACHE` apuntando allí. Los modelos del OCR van por defecto al perfil de SYSTEM, en C:, y hay que llevarlos a E:. Nada de esto toca producción. TI debe liberar espacio en C:, porque allí están Windows, SQL Server, `C:\ORBIT` (entorno y logs) y la memoria virtual. Hay que hacerlo desde una sesión en el .70: desde la PC, `C$` no deja escribir **⏸ EN ESPERA (13/12):** el responsable todavía no puede liberar el disco y avisará cuando haya espacio. Hasta entonces no se instala, copia ni mueve nada en los discos del .70. Pendiente también el cambio de código `CONTRASENAS_OCR_MODELOS`, para guardar los modelos fuera de C: | Desarrollo, en el .70 |
| E10 | Autorización escrita para grabar en STOD de producción y encender correos | Tesorería / jefatura |

## 4. La orden: «sale a producción»

Requisito: todo §3 resuelto. Entonces, en este orden:

El orden importa: **nada de pruebas debe llegar a STOD de producción**. Producción arranca desde cero. Por eso
se apaga el robot y se limpia el panel **antes** de apuntar a STOD .180.

0. **Verificar E9:** Poppler, los modelos del OCR y los generadores y formatos de Crystal ya están instalados en el .70
   y probados. Si no, el pase no sigue.
1. **Apagar el robot de pruebas:** `Unregister-ScheduledTask -TaskPath "\ORBIT\"` en la PC de desarrollo.
   Un solo lector del buzón.
2. **Limpiar el panel** con el comando del pase: revisar → respaldar → limpiar (§5). La base sigue siendo
   la de pruebas, pero queda sin ninguna solicitud.
3. **Código** (rama `feature/contrasenas-produccion` → `dev` → pruebas → `main`): C1, C2 y C3 apuntando
   al servidor de producción por `.env`, no fijo en el código.
4. **`.env` de producción** (valores en §6), con `CONTRASENAS_STOD_GRABAR_DESDE` y `CONTRASENAS_CORREO_DESDE`
   en la fecha y hora del pase.
5. **Crear las tareas** `revisar_buzon` y `revisar_forma_pago` en el servidor de producción
   ([PLAN §8.1](PLAN_INTEGRACION_CONTRASENAS.md#81-tareas-programadas)).
6. **Prueba de humo:** una corrida a mano de `revisar_buzon` termina en `exito` o `sin_cambios`; una
   contraseña emitida aparece en STOD de producción con su PDF.
7. **Correos:** `prueba` → revisar el desvío → `produccion`.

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

```ini
CONTRASENAS_STOD_SERVIDOR=128.1.200.180
CONTRASENAS_STOD_BASE=STOD_SAPBONE
CONTRASENAS_STOD_USUARIO=            # E1
CONTRASENAS_STOD_CONTRASENA=         # E1
CONTRASENAS_STOD_USUARIO_ROBOT=      # E3
CONTRASENAS_STOD_GRABAR=1
CONTRASENAS_STOD_GRABAR_DESDE=       # fecha y hora del pase (hora de Guatemala), p. ej. 2027-01-04T08:00
CONTRASENAS_CARPETA=E:\contabilidad\AUTOMATIZACION_CONTRASEÑAS
CONTRASENAS_OWA_SERVIDOR=owa.canella.com.gt
CONTRASENAS_OWA_USUARIO=             # E6
CONTRASENAS_OWA_CONTRASENA=          # E6
CONTRASENAS_OWA_CORREO=              # E6
CONTRASENAS_CORREO_DESDE=            # E6, fecha de salida
CONTRASENAS_CORREO_MARCAR_LEIDOS=0
CONTRASENAS_CORREO_MOVER_GENERADOS=0
CONTRASENAS_NOTIFICACIONES_MODO=prueba
CONTRASENAS_NOTIFICACIONES_CORREO_PRUEBA=   # E7
CONTRASENAS_AVISOS_PROVEEDOR=               # E7
CONTRASENAS_ENVIAR_CONTRASENA_PROVEEDOR=0   # E7
CONTRASENAS_CONTRASENA_COPIAS_CANELLA=      # E7
CONTRASENAS_CONTRASENA_COPIAS_OTRAS_EMPRESAS=   # E7
CONTRASENAS_AVISOS_CONTACTO_NOMBRE=         # E7
CONTRASENAS_AVISOS_CONTACTO_TELEFONOS=      # E7
CONTRASENAS_AVISOS_CONTACTO_CORREO=         # E7
CONTRASENAS_EMISION_AUTOMATICA=0            # decide Tesorería
CONTRASENAS_EMISION_MAX_POR_DIA=30
CONTRASENAS_CRYSTAL_DIR=                    # E9
CONTRASENAS_POPPLER_DIR=                    # E9
CONTRASENAS_OCR_CACHE=
```
