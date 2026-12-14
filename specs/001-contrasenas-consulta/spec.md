# Spec 001 — Contraseñas de pago en ORBIT: consulta de solicitudes

**Estado:** Implementada
**Fecha:** 2026-12-02
**Relacionada con:** [docs/PLAN_INTEGRACION_CONTRASENAS.md](../../docs/PLAN_INTEGRACION_CONTRASENAS.md),
fase 1 del plan de trabajo. Corrige el hallazgo C1 en lo que toca a la consulta.

## Contexto y objetivo

Las solicitudes de contraseña de pago las procesaba un prototipo aparte, con un panel sin inicio
de sesión. Hoy solo se usa en un **ambiente de pruebas**. Su panel y su robot están **apagados
desde el 02/12/2026 a las 09:00**.

**Objetivo:** que Tesorería consulte las solicitudes **desde ORBIT**, con su usuario de STOD y solo
si tiene asignado el módulo. Debe ver la misma información y los mismos filtros que el panel del
prototipo, y quedar registrado quién consultó qué.

**Criterio para todo el traslado:**
- **La funcionalidad es la misma que la del prototipo,** con buenas prácticas y **conservando todas sus validaciones.**
- **Si una regla no está escrita aquí, manda lo que hace el prototipo.**

Es el primer paso del traslado. **Esta entrega no cambia nada:**
- No procesa correos.
- No graba ni anula contraseñas.
- No abre documentos.

## Usuarios

- **Personal de Tesorería con el módulo asignado** (cualquier nivel): consulta las solicitudes, su estado y su contraseña.
- **Quien administra el hub:** asigna el módulo y puede revisar quién consultó qué.

## Historias de usuario

- **H1:** Como persona de Tesorería, quiero ver las solicitudes de contraseña de un día o de un rango de fechas, para saber qué llegó y en qué estado está.
- **H2:** Como persona de Tesorería, quiero filtrar por estado (aceptada o rechazada) y por gerente autorizador, para revisar el trabajo de un gerente sin recorrer toda la lista.
- **H3:** Como persona de Tesorería, quiero abrir una solicitud y ver su detalle, para saber por qué se rechazó o qué contraseña se armó o se generó.
- **H4:** Como responsable del proceso, quiero que solo entre quien tiene el módulo asignado y que quede registrado quién consultó cada solicitud, para proteger los datos de proveedores y montos.

## Requisitos funcionales (EARS)

**Acceso y registro**

- **RF-1:** SI una persona sin sesión, o sin el módulo asignado, intenta ver cualquier pantalla del módulo, ENTONCES el sistema DEBERÁ negarle el acceso sin mostrar ningún dato de las solicitudes.
- **RF-2:** DONDE la persona tenga el módulo asignado con cualquier nivel (Supervisa, Opera o Administra), el sistema DEBERÁ mostrarle la lista y el detalle de **todas** las solicitudes, de todas las empresas y de todos los gerentes, sin restricción por persona.
- **RF-3:** El sistema NO DEBERÁ ofrecer en esta entrega ninguna acción que modifique una solicitud, una contraseña, el buzón, la carpeta de red o STOD.
- **RF-17:** CUANDO una persona abra el detalle de una solicitud, el sistema DEBERÁ registrar quién la abrió, cuándo y qué solicitud fue.
- **RF-18:** CUANDO una persona consulte la lista, el sistema DEBERÁ registrar quién la consultó, cuándo y con qué rango de fechas y filtros.

**Lista**

- **RF-4:** CUANDO la persona abra el módulo sin elegir fechas, el sistema DEBERÁ mostrar las solicitudes cuyo correo llegó hoy, según la hora de Guatemala.
- **RF-5:** CUANDO la persona elija una fecha desde y una fecha hasta, el sistema DEBERÁ mostrar las solicitudes cuyo correo llegó en ese rango, ambos días incluidos y según la hora de Guatemala. Si «desde» es posterior a «hasta», DEBERÁ intercambiarlas. El rango no tiene límite, como en el prototipo.
- **RF-6:** Para cada solicitud, la lista DEBERÁ mostrar:
  - Fecha y hora de llegada.
  - Remitente y asunto.
  - Proveedor y NIT.
  - Estado de la solicitud.
  - Ubicación de sus archivos.
  - Estado y número de la contraseña.

  La columna «Docs» del prototipo (ver e imprimir los documentos) queda fuera de alcance.
- **RF-7:** La lista DEBERÁ ordenarse como en el prototipo:
  - Por día de llegada, del más reciente al más antiguo.
  - Dentro de cada día, primero las que no tienen contraseña generada y al final las generadas.
  - Dentro de cada grupo, de la llegada más reciente a la más antigua.
- **RF-8:** CUANDO la persona filtre por estado (Aceptada o Rechazada), el sistema DEBERÁ mostrar solo las solicitudes de ese estado dentro del rango de fechas. MIENTRAS la persona no haya elegido estado, el sistema DEBERÁ abrir la lista con «Aceptadas» elegido; «Todas» sigue mostrando todas (14/12/2026).
- **RF-9:** El sistema DEBERÁ ofrecer como opciones del filtro de gerente solo los gerentes autorizadores que tienen solicitudes en el rango. Junto a cada uno DEBERÁ mostrar dos números:
  - **Generadas:** cuántas contraseñas tiene vigentes en STOD.
  - **Pendientes:** cuántas solicitudes tiene que todavía no lo están, en cualquier otro estado.
- **RF-10:** CUANDO la persona filtre por gerente, el sistema DEBERÁ mostrar solo las solicitudes de ese gerente. El gerente de cada solicitud se determina así:
  - Contraseña **generada**: el gerente **vigente en STOD**, consultado solo para leer.
  - Contraseña **anulada en STOD**: no tiene gerente.
  - Solicitud **aceptada pendiente**: el gerente de la contraseña propuesta, o el que eligió a mano quien la validó.

  Si el gerente elegido a mano no trae nombre, el sistema DEBERÁ buscarlo en STOD. Si no lo encuentra, DEBERÁ mostrarlo como «AUTORIZADOR <código>».
- **RF-19:** SI STOD no responde al consultar el gerente vigente, ENTONCES:
  - Las contraseñas generadas DEBERÁN quedar sin gerente, como en el prototipo.
  - El sistema DEBERÁ avisar en lenguaje claro, sin detalles técnicos, que no se pudo leer de STOD el gerente de las contraseñas generadas.
  - La lista DEBERÁ mostrarse igual.
- **RF-11:** El sistema DEBERÁ contar **correos**, no solicitudes, como el prototipo, en el rango elegido y sin importar los demás filtros:
  - **Aceptados:** correos en los que todas sus solicitudes se aceptaron.
  - **Rechazados:** correos en los que no se aceptó ninguna.
  - **Mixtos:** los correos con solicitudes aceptadas y rechazadas no van en ninguna de las dos tarjetas; se indican en una nota con el total de correos de la tabla.
- **RF-21:** CUANDO la persona pulse la tarjeta de correos aceptados o la de rechazados, el sistema DEBERÁ mostrar solo las solicitudes de ese estado, en las mismas fechas y sin filtro de gerente, como el prototipo.
  - SI esa tarjeta ya es el filtro activo, ENTONCES al pulsarla DEBERÁ quitar el filtro de estado.
  - La tarjeta activa DEBERÁ distinguirse a la vista y para los lectores de pantalla.
- **RF-22:** CUANDO la persona elija un gerente en el filtro, el sistema DEBERÁ aplicarlo sin que tenga que pulsar «Filtrar», como el prototipo. Sin JavaScript, el botón «Filtrar» sigue funcionando.
- **RF-12:** CUANDO la persona abra una solicitud y vuelva a la lista, el sistema DEBERÁ conservar el rango de fechas y los filtros que tenía.
- **RF-20:** El sistema DEBERÁ mostrar los estados de la solicitud y de la contraseña con los mismos nombres y la misma distinción visual (lista, revisar, bloqueada, generada) que el panel del prototipo.

**Detalle**

- **RF-13:** CUANDO la persona abra una solicitud, el sistema DEBERÁ mostrar los datos del correo: remitente, asunto, fecha de llegada y estado de la solicitud.
  - SI está rechazada, ENTONCES DEBERÁ mostrar el motivo registrado.
- **RF-14:** DONDE la solicitud tenga contraseña propuesta, el sistema DEBERÁ mostrar:
  - Su encabezado: empresa, proveedor, gerente, moneda y fecha de cheque.
  - Sus líneas: factura, OC y monto, con el total.
  - Sus alertas, cada una con su nivel.

  El gerente del encabezado DEBERÁ ser el mismo con el que la solicitud aparece en la lista (RF-10), con su nombre. SI es distinto del que traía la propuesta, ENTONCES DEBERÁ indicar también el de la propuesta original.
- **RF-15:** DONDE la solicitud tenga validación registrada, el sistema DEBERÁ mostrar:
  - Cuándo se validó.
  - Si la emisión fue manual o automática.
  - Las correcciones hechas. Un cambio de gerente se muestra con el nombre del gerente, no solo con su código.
  - Si se generó, la serie y el número de la contraseña en STOD.

  En las validaciones hechas en el prototipo, en lugar de una persona DEBERÁ mostrar el equipo registrado, con la indicación «sin usuario: registrado antes de ORBIT».
- **RF-16:** El sistema DEBERÁ mostrar el resultado registrado del aviso al proveedor y del movimiento del correo, si existen.

## Requisitos no funcionales

- **Datos:**
  - ORBIT **adopta las tablas del prototipo tal como están**, con su historial de pruebas (1,436 solicitudes al 02/12/2026). No crea tablas nuevas ni copia datos.
  - Mientras el prototipo siga apagado, nadie más escribe en ellas.
- **Frontera crítica:** STOD solo se consulta para leer, y únicamente para el gerente vigente y el nombre del gerente (RF-10).
- **Rendimiento:** la lista va paginada. Con un día típico (unas 170 solicitudes) responde en menos de 3 segundos, incluida la consulta a STOD.
- **Consistencia:** la interfaz sigue el aspecto y los patrones del hub (tablas, filtros, paginación, estados). ORBIT no tiene tema oscuro.
- **Horas:** todas las horas se ven en la hora de Guatemala.

## Casos límite

- **Un día sin solicitudes:** la lista lo dice y los conteos muestran 0.
- **Fecha inválida en la dirección:** se toma hoy.
- **Un correo que generó varias solicitudes** (una por proveedor o por gerente): cada una aparece como fila propia, y en los conteos cuenta como un solo correo (RF-11).
- **Solicitud aceptada sin contraseña propuesta:** no tiene gerente y no aparece al filtrar por gerente.
- **Contraseña generada cuyo gerente se cambió después:** aparece bajo el gerente vigente en STOD (RF-10).
- **Datos guardados con formato inválido** (propuesta o validación ilegibles): el detalle muestra lo demás y avisa que esa parte no se pudo leer.
- **STOD no responde:** RF-19.

## Fuera de alcance

- Procesar correos y la tarea programada.
- Aceptar, grabar, anular o cambiar autorizador.
- Recalcular, registrar tercero, imprimir, paquete del gerente y reporte por gerente.
- Abrir o descargar documentos de la carpeta de red.
- El conteo de «Archivos guardados» del prototipo, que lee la carpeta.
- Pantallas de autorizadores, proveedores de terceros y control de correos.

## Criterios de completitud

- Todos los RF tienen al menos una prueba o verificación que pasa.
- Con los mismos datos y el mismo rango, la lista, el orden y los conteos de ORBIT coinciden con lo que mostraba el panel del prototipo, verificado a mano sobre un día real del historial de pruebas.
- Ninguna prueba ni verificación escribe en las tablas del prototipo, en STOD, en el buzón ni en la carpeta. El único registro que se escribe es el de las consultas (RF-17 y RF-18).

## Clarificaciones

Criterio general (02/12/2026): misma funcionalidad que el prototipo, con buenas prácticas y
conservando todas sus validaciones.

- P: ¿Los conteos cuentan solicitudes o correos, y qué pasa con los mixtos? → R: Correos, como el prototipo; los mixtos se indican en una nota (RF-11).
- P: ¿Qué orden lleva la lista? → R: El del prototipo: por día, y dentro del día las generadas al final (RF-7).
- P: ¿Qué es «pendiente» en el filtro de gerente? → R: Todo lo que no está vigente en STOD (RF-9).
- P: ¿Qué se muestra en «quién validó» si el prototipo no tenía usuario? → R: El equipo registrado, con la indicación «sin usuario: registrado antes de ORBIT» (RF-15).
- P: ¿Qué estado se muestra y con qué nombres? → R: Los dos estados, con los mismos nombres y la misma distinción visual que el prototipo (RF-6, RF-13 y RF-20).
- P: ¿Hay límite de rango? → R: No, como en el prototipo. La lista va paginada y el rendimiento se mide sobre un día típico.
- P: ¿El panel del prototipo, que no tiene inicio de sesión, sigue abierto? → R: No. Se apagó el 02/12/2026; verificado: sin proceso, puerto 5002 cerrado en el equipo y en el .70, y último registro a las 09:00. Con él se detuvo el robot.
- P: ¿Se registra quién consulta qué? → R: Sí: la lista y el detalle (RF-17 y RF-18).
- P: ¿Quién ve qué? → R: Toda persona con el módulo ve todas las empresas y todos los gerentes, como hoy (RF-2).
- P: ¿Tablas del prototipo o tablas nuevas? → R: ORBIT adopta las tablas existentes. Como el prototipo está apagado, no hace falta excepción a la constitución. Si se vuelve a encender, será una excepción temporal y ORBIT solo leerá esas tablas mientras tanto.
- P: ¿Qué pasa si STOD no responde? → R: Como el prototipo: las generadas quedan sin gerente y se avisa, en lenguaje claro (RF-19).
- P: ¿Se registra también quién ve la lista? → R: Sí, sirve como log (RF-18).
- P: ¿Cómo se compara contra el prototipo, que está apagado? → R: El responsable enciende solo su página, sin el robot, en su equipo y por un rato. Claude compara el mismo día en las dos pantallas.
- P (QA, T13): ¿Qué gerente muestra el detalle? → R: El mismo que la lista, con su nombre; si cambió, también el de la propuesta original. Un cambio de gerente en las correcciones se ve con su nombre (RF-14, RF-15).
- P (QA, T13): ¿Tema oscuro? → R: ORBIT no lo tiene; se quita del requisito de consistencia.
- P (T15): ¿Las tarjetas filtran y el gerente se aplica al elegirlo, como en el prototipo? → R: Sí, se agregan antes de publicar la spec 001 (RF-21, RF-22).
- P (Tesorería, 14/12/2026): ¿Con qué estado abre la lista? → R: Con «Aceptadas» ya elegido; «Todas» y quitar el filtro de la tarjeta siguen mostrando todas (RF-8, RF-21).
