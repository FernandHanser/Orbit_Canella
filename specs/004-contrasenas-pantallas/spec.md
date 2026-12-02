# Spec 004 — Contraseñas de pago en ORBIT: control de correos, reporte por gerente e impresión

**Estado:** Implementada (modo rápido); falta la comparación contra el prototipo
**Fecha:** 2026-12-02
**Relacionada con:** [spec 001](../001-contrasenas-consulta/spec.md) (consulta de solicitudes), fase 5 del
[plan de integración](../../docs/PLAN_INTEGRACION_CONTRASENAS.md). Sigue el mismo criterio: **la misma
funcionalidad que el prototipo, con buenas prácticas y conservando todas sus validaciones**. Si una regla no
está escrita aquí, manda lo que hace el prototipo.

## Contexto y objetivo

Hoy el módulo de ORBIT solo tiene la lista de solicitudes y su detalle (spec 001). Tesorería sigue
necesitando del prototipo:
- El **calendario de control de correos**.
- El **reporte por gerente autorizador** del cierre del día.
- **Ver e imprimir los documentos** de cada trámite.

**Objetivo:** que esas tres cosas estén en ORBIT como **pestañas del mismo módulo** (como corte de caja).
Ninguna de ellas modifica nada.

Esta spec **no incluye** los PDF con el formato Crystal de STOD (el PDF oficial de la contraseña, el PDF del
reporte por gerente y el paquete del gerente). Necesitan Crystal Reports en el servidor y van en una spec
aparte. Tampoco incluye Autorizadores ni Proveedores de terceros: van completas (ver y editar) en la spec 003.

## Usuarios

- **Personal de Tesorería con el módulo asignado** (cualquier nivel): revisa los correos del mes, saca el
  reporte del día por gerente e imprime los documentos de cada trámite.

## Historias de usuario

- **H1:** Como persona de Tesorería, quiero ver en un calendario del mes cuántos correos llegaron cada día y si se aceptaron, para detectar días con problemas sin revisar la lista día por día.
- **H2:** Como persona de Tesorería, quiero ver por gerente autorizador las contraseñas y facturas de un rango de fechas, para hacer el cierre del día como lo hago en STOD.
- **H3:** Como persona de Tesorería, quiero ver, descargar e imprimir en un solo PDF los documentos de un trámite (contraseña, facturas y orden de compra), en el orden en que los archiva Tesorería, para no abrir los archivos uno por uno.
- **H4:** Como persona de Tesorería, quiero elegir qué hojas imprimir y escribir una anotación sobre una hoja antes de imprimirla, como hacía a mano.

## Requisitos funcionales (EARS)

**Pestañas**

- **RF-1:** El módulo DEBERÁ ofrecer las pestañas **Solicitudes** (la lista de la spec 001), **Control de correos** y **Reporte por gerente**, y DEBERÁ marcar la pestaña activa.
- **RF-2:** Ninguna pantalla de esta spec DEBERÁ modificar solicitudes, STOD, SAP, el buzón ni la carpeta de documentos.

**Control de correos** (calendario del mes, como `control_correos` del prototipo)

- **RF-3:** CUANDO la persona abra Control de correos sin elegir mes, el sistema DEBERÁ mostrar el mes actual en la hora de Guatemala, con flechas al mes anterior y al siguiente. Un mes inválido en la dirección se toma como el actual.
- **RF-4:** El sistema DEBERÁ mostrar cada día del mes con la cantidad de correos que llegaron y un color según sus correos: todos aceptados, aceptados y rechazados, todos rechazados, o sin correos / futuro. Un correo con varias solicitudes cuenta una vez: aceptado si todas se aceptaron, rechazado si ninguna, mixto en otro caso.
- **RF-5:** CUANDO la persona elija un día, el sistema DEBERÁ mostrar los correos de ese día con hora, correo (remitente y asunto), contraseñas que generó, estatus y acceso a sus archivos. Sin día elegido: hoy si es el mes actual; si no, el último día con correos del mes, o el 1.
- **RF-6:** El sistema DEBERÁ mostrar tarjetas con los totales del día elegido (aceptados, rechazados, mixtos y total). CUANDO la persona pulse una tarjeta, la tabla DEBERÁ mostrar solo los correos de ese estado; las tarjetas siguen contando todo el día y «Ver todos» quita el filtro.
- **RF-7:** El sistema DEBERÁ mostrar la leyenda de colores del calendario.

**Reporte por gerente** (como `reporte_gerentes` del prototipo y el «Rep. Diario de Contraseña» de STOD)

- **RF-8:** El sistema DEBERÁ ofrecer filtros de empresa (las activas de STOD), fechas desde y hasta (hoy por defecto; si vienen al revés se intercambian) y moneda (quetzales o dólares), y DEBERÁ mostrar cuántas contraseñas hay en cada moneda.
- **RF-9:** El sistema DEBERÁ mostrar, por gerente autorizador ordenado por nombre, sus contraseñas vigentes del rango con: contraseña, programación de pago, proveedor, cada factura con su orden de compra e importe, y quién la creó; con el total por gerente.
- **RF-10:** El sistema DEBERÁ mostrar los totales del reporte: gerentes, contraseñas, facturas e importe.
- **RF-11:** El reporte DEBERÁ incluir las contraseñas del robot y las hechas a mano por el personal de contraseñas, con la misma consulta que el prototipo (en quetzales, los usuarios del mismo grupo que el usuario del robot; en dólares, sin filtro de grupo).
- **RF-12:** SI STOD no responde, ENTONCES el sistema DEBERÁ avisarlo en lenguaje claro, sin detalles técnicos, y mostrar la pantalla vacía.

**Documentos e impresión de un trámite** (como `api/archivos`, `api/descargar` y `paquete` del prototipo)

- **RF-13:** CUANDO la persona abra los documentos de una solicitud, desde la lista, el detalle o Control de correos, el sistema DEBERÁ listar los archivos de su carpeta, sin las imágenes (firmas y logos de los correos) ni los archivos internos del robot, y DEBERÁ permitir ver o descargar cada uno.
- **RF-14:** El sistema DEBERÁ armar el **paquete de impresión** en un solo PDF, en el orden de Tesorería y como el prototipo:
  - **Compaginado (por defecto):** la contraseña oficial (si ya existe en la carpeta) y luego, por cada orden de compra, sus facturas seguidas de la OC; al final, las hojas que no se pudieron asociar a ninguna OC.
  - **Sin compaginar** (la persona lo elige): contraseña, todas las facturas, todas las órdenes de compra y los demás PDF.
  - El comprobante interno del robot (`Comprobante_STOD`) nunca entra al paquete.
- **RF-15:** CUANDO la persona elija hojas, el sistema DEBERÁ imprimir solo esas, mostrando antes una miniatura de cada hoja y permitiendo verla en grande.
- **RF-16:** CUANDO la persona escriba una anotación sobre una hoja ampliada, el sistema DEBERÁ incluirla en el PDF impreso, en la misma posición. Las anotaciones no se guardan.
- **RF-17:** SI la carpeta del trámite no existe o no se puede leer, ENTONCES el sistema DEBERÁ avisarlo en lenguaje claro, sin mostrar la ruta interna ni detalles técnicos.
- **RF-18:** SI la contraseña oficial todavía no tiene su PDF en la carpeta, ENTONCES el paquete DEBERÁ armarse sin ella y avisarlo. Generarlo queda para la spec de Crystal.
- **RF-19:** El sistema NO DEBERÁ permitir abrir un archivo fuera de la carpeta del trámite, aunque el nombre pedido lo intente (`..`, rutas absolutas).
- **RF-20:** CUANDO la persona abra los documentos de una solicitud o imprima su paquete, el sistema DEBERÁ registrar quién lo hizo, cuándo y de qué solicitud, como en la spec 001.

## Requisitos no funcionales

- **Frontera crítica:** STOD de pruebas solo se lee (empresas y reporte diario). La carpeta de documentos solo se lee. Los PDF de impresión se arman en memoria o en una carpeta temporal y no se dejan en la carpeta del trámite.
- **Rendimiento:** Control de correos de un mes y el reporte de un día típico responden en menos de 3 segundos; una miniatura, en menos de 2.
- **Consistencia:** las pestañas, tarjetas y tablas siguen los patrones del hub; sin JavaScript en línea.
- **Horas:** todas en la hora de Guatemala.

## Casos límite

- **Mes sin correos:** el calendario se ve completo, con todos los días sin correos, y la tabla lo dice.
- **Día futuro:** se ve en gris y sin correos.
- **Rango del reporte sin contraseñas:** la pantalla lo dice y los totales son 0.
- **Solicitud rechazada sin carpeta:** los documentos dicen que no hay archivos.
- **PDF dañado en la carpeta:** el paquete se arma con los demás y avisa cuál no se pudo leer.
- **Hoja girada:** la miniatura y la anotación respetan la orientación, como en el prototipo.

## Fuera de alcance

- PDF oficial de la contraseña, PDF del reporte por gerente y paquete del gerente (Crystal Reports).
- Autorizadores y Proveedores de terceros (spec 003).
- Cualquier acción que grabe: aceptar, anular, cambiar autorizador, recalcular (spec 004).

## Criterios de completitud

- Todos los RF tienen al menos una prueba o verificación que pasa.
- Comparación contra el prototipo, como en la spec 001: el calendario y las tarjetas de un mes real, el reporte de un día real y el paquete de un trámite real coinciden.
- Ninguna prueba ni verificación escribe en la base, STOD, SAP, el buzón ni la carpeta.

## Preguntas abiertas

- [NECESITA ACLARACIÓN] ¿Quién puede ver el Reporte por gerente? En el prototipo lo veía cualquiera; en ORBIT, ¿todos los niveles del módulo o solo algunos?

## Clarificaciones

- P: ¿Se incluyen los PDF de Crystal? → R: No. Van en una spec aparte cuando se confirme Crystal en el 70 (decisión del 02/12/2026).
- P: ¿Las miniaturas? → R: Sí, con pypdfium2 y Pillow, que ya usa Expedientes: no hace falta Poppler en el servidor. Las notas del lápiz se escriben con fpdf2 (`requirements-contrasenas.txt`).
- P: ¿Quién ve el Reporte por gerente? → R: Cualquiera con el módulo, como el prototipo (modo rápido, 02/12/2026).
- P (02/12/2026): ¿Y las demás pantallas del menú del prototipo? → R: También en esta entrega: Autorizadores y Facturas de terceros (nivel Administra) y, con autorización del responsable para escribir en STOD de pruebas, Cambiar autorizador y Anular contraseña (nivel Administra). Pendiente: rechazar las solicitudes de un empleado nuevo (va con las acciones del detalle).
