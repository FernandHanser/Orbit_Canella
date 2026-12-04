# 005 · Robot de contraseñas en ORBIT (punto 3 de la migración)

Modo rápido (spec, plan y tareas en un solo documento), como la spec 004. Fuente: prototipo
`AUTOMATIZACION_CONTRASEÑAS`, solo lectura: `email_service.py`, `ocr_service.py`, `contrasena_service.py`,
`conciliador_service.py`, `owa_service.py`, `emision_automatica_service.py`, `notificacion_service.py`,
`envio_contrasena_service.py` y las consultas de `stod_db_service.py`. Sus pruebas (`tests/unitarias`,
`tests/integracion`) se trasladan junto con el código.

## Qué hace (igual que el prototipo)

1. Lee el buzón de Tesorería por OWA (solo lectura; mover y marcar como leído, apagados).
2. Un correo con PDF es un trámite: OCR (texto directo y, si no hay, EasyOCR), datos de SAP y STOD (solo SELECT),
   conciliación por OC, una contraseña por persona que hizo las OC, carpeta del trámite y propuesta con alertas.
3. Registra solicitudes en `CONTRASENAS_SOLICITUDES`, facturas en `CONTRASENAS_FACTURAS_BACKLOG` y el correo en
   `CONTRASENAS_CORREOS_PROCESADOS`.
4. Emisión automática (encendida, como el prototipo): graba sola en STOD de pruebas la propuesta sin alertas que no
   es CONTADO ni 8 días, hasta 30 por día, y genera su PDF oficial.
5. Revisa cada 30 minutos la forma de pago de las que la esperaban en SAP.
6. Recalcular desde el detalle (vuelve a leer los PDF guardados).
7. Avisos al proveedor y correo de la contraseña: construidos y apagados (`NOTIFICACIONES_MODO=log`).

## Decisiones (02/12/2026)

- Comportamiento igual al prototipo; la meta es dejarlo óptimo y sin errores.
- Emisión automática igual que el prototipo (30 por día, solo STOD de pruebas).
- Credenciales OWA del prototipo copiadas al `.env` local de ORBIT (no se versiona).
- Sin duplicados aunque el prototipo siga encendido: cada correo se reserva en `CONTRASENAS_CORREOS_PROCESADOS`
  (`msg_id` único) antes de procesarlo; si otro proceso ya lo tomó, se omite.
- Corre como tarea del hub (`flask tareas ejecutar contrasenas revisar_buzon`) desde el Programador de tareas;
  cada correo en su propio punto de guardado (un error no revierte los demás). Un trámite por corrida
  (`CONTRASENAS_CORREO_LOTE=1`): la tarea confirma al final y el OCR de una OC escaneada tarda ~30 s por hoja.
- Validado con un trámite real (7 OC escaneadas y 7 facturas): ORBIT extrae los mismos 20 datos que el prototipo.
- Documentos en la carpeta del prototipo (`CONTRASENAS_CARPETA`, recurso del 70).
- OCR igual que el prototipo (PyPDF2, pdf2image con Poppler en `CONTRASENAS_POPPLER_DIR` y EasyOCR), para que las
  hojas escaneadas se lean igual; `CONTRASENAS_OCR_CACHE` puede apuntar a su caché (`cache_ocr`).
- STOD: SELECT y dos procedimientos de lectura (`CPRO_ValidarProveedor`, `CPRO_ObtenerDiasPagoCode`) dentro de una
  transacción que siempre se revierte.

## Tareas

- [x] T1 Lectura de documentos: `robot/ocr.py` (texto, OCR, clasificación, metadatos) + pruebas del prototipo.
- [x] T2 Reglas: `robot/conciliador.py` y `robot/propuesta.py` (propuesta, fecha de cheque, verificación) + pruebas.
- [x] T3 Consultas de STOD/SAP que usa el robot, en `stod.py` (solo SELECT) + pruebas.
- [x] T4 Buzón OWA (`buzon.py`, contrato + exchangelib), carpeta de documentos y tabla de correos procesados.
- [x] T5 Tarea `revisar_buzon` (`robot/correo.py`): reserva, proceso por correo, registros, carpetas + pruebas.
- [x] T6 Emisión automática con tope diario y PDF oficial; revisión de forma de pago + pruebas.
- [x] T7 Recalcular desde el detalle.
- [x] T8 Avisos (apagados) y mover generados (apagado), con sus candados.
- [x] T9 Configuración (`.env.example`), guía, Programador de tareas y validación contra el prototipo.

## Validación (03/12/2026)

- Pruebas: 1180 en total, 515 del robot.
- Revisión previa del buzón (solo lectura): todo lo anterior al apagado del prototipo (02/12, 09:00) ya estaba
  procesado; quedaban 82 trámites con PDF desde las 09:14.
- Primera corrida real (`flask --app wsgi tareas ejecutar contrasenas revisar_buzon`): un trámite, la solicitud
  #6931 emitida sola como A-87993 en STOD de pruebas, con su carpeta en el 70 (OC, factura y PDF oficial), y 294
  correos sin PDF anotados para no volver a revisarlos.
- Programador de tareas: `revisar_buzon` cada minuto y `revisar_forma_pago` cada 30 minutos, con «no iniciar una
  instancia nueva si ya hay una en ejecución». Además, el hub admite una sola ejecución del módulo a la vez.
