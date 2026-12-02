# 003 · Sellos de aseguradora en los documentos del paquete

Módulo: `expedientes_seguros`. Estado: **spec aprobada** (02/12/2026).

## Qué y por qué

Algunas aseguradoras exigen un **sello** con los datos del reclamo sobre un documento del
expediente, hoy sobre la factura de Canella. En papel, Caja estampa un sello de hule en la zona de
«Descripción» de la factura y escribe los datos a mano. Las muestras están en
`Escritorio/SELLO_DE_ASEGURADORAS_`: La Ceiba, Rural y Universales.

En el hub, la factura es el PDF digital que adjunta Caja o una página del escaneo de SAP, así que
**hoy el paquete sale sin sello** o con uno escrito a mano antes de escanear. Este cambio deja
poner el sello digitalmente, con los datos escritos en el teclado, sobre cualquier documento que
lo requiera.

Cada aseguradora tiene su propio sello:

| Aseguradora | Campos del sello (en este orden) |
|---|---|
| La Ceiba | Tipo / Veh. · Modelo · Marca y Línea · No. Póliza · Reclamo · No. Agente · Placa · Unidad (dos columnas) |
| Rural | Marca y Línea · Placa · Reclamo · No. Póliza |
| Universales | Nombre · Placa · Reclamo |

## Actores

| Actor | Qué hace |
|---|---|
| Quien **administra** el módulo | Define el sello de cada aseguradora y qué documentos del checklist lo llevan |
| Quien **opera** el módulo (Caja) | Pone el sello al armar el paquete y escribe sus datos |

## Requisitos (EARS)

- **RF-1** El sistema deberá permitir que quien administra el módulo defina, por aseguradora, un
  sello con sus campos, su orden y si se distribuyen en una o en dos columnas.
- **RF-2** El sistema deberá traer ya cargados los sellos de La Ceiba, Rural y Universales con
  los campos de la tabla de arriba.
- **RF-3** El sistema deberá permitir que quien administra marque, en el checklist de la
  aseguradora, qué documentos **llevan sello**. Es un interruptor por documento, como «archivo
  aparte». Una aseguradora sin sello definido no muestra el interruptor.
- **RF-4** Cuando Caja asigne en el visor una página a un documento que lleva sello, el sistema
  deberá ofrecer **«Poner sello»** sobre esa página.
- **RF-5** Cuando Caja adjunte el PDF de la factura y el documento «Factura original» lleve sello,
  el sistema deberá ofrecer **«Poner sello»** sobre la primera página de ese PDF.
- **RF-6** Cuando Caja elija «Poner sello», el sistema deberá mostrar la página en grande con el
  sello encima y un campo de texto libre por cada dato del sello.
- **RF-7** El sistema deberá generar el sello **con lo que Caja escribe**. Los campos empiezan
  vacíos y el sello sobre la página se actualiza mientras se escribe; no se consulta SAP para
  llenarlos.
- **RF-8** El sistema deberá permitir que Caja **mueva** el sello sobre la página. Por defecto el
  sello queda en la zona de «Descripción» de la factura, como en las muestras.
- **RF-9** El sistema deberá mostrar en la miniatura y en la vista grande que la página lleva
  sello, y permitir editarlo o quitarlo antes de generar el paquete.
- **RF-10** Cuando se genere el paquete, el sistema deberá estampar cada sello en la **copia** de
  la página que va en el PDF. El original de SAP y el PDF que subió Caja no se modifican.
- **RF-11** El sello estampado deberá ser nítido al ampliarlo, es decir, texto y líneas del PDF,
  no una foto. Imita el sello de hule: recuadro, rótulos en mayúsculas y los valores en azul.
- **RF-12** Si un documento que lleva sello tiene páginas elegidas pero ninguna sellada, el
  sistema deberá advertirlo al generar, igual que los documentos faltantes del checklist, sin
  impedir que se genere.
- **RF-13** El sistema deberá guardar en el registro del paquete qué páginas se sellaron y con
  qué datos, como evidencia.
- **RF-14** Si la sesión vence mientras se arma el paquete, el sistema deberá conservar los sellos
  en el borrador del visor, igual que las páginas y las asignaciones.

## Casos límite

- La misma página asignada a dos documentos que llevan sello. Se le pone un solo sello: es una
  página física.
- Un documento marcado «archivo aparte» y además con sello. El sello aparece en su PDF aparte y,
  si la página también va en el principal, también ahí.
- Página horizontal o girada, como las de Universales. El sello se coloca respecto a la página tal
  como se ve, no como está guardada.
- Un valor más largo que su casilla se reduce de tamaño hasta caber. Nunca se sale del recuadro.
- Tildes y eñes en los valores («PÓLIZA», «Peña») deben salir bien.
- Un campo vacío deja la línea en blanco, como el sello de hule.
- Se cambia el sello de la aseguradora mientras alguien arma un paquete. Vale el sello que se
  cargó al abrir el visor.
- Quien solo supervisa ve los sellos de un paquete ya generado, pero no puede ponerlos.

## Fuera de alcance

- El sello rojo «CREDITO»: no se necesita.
- Llenar los datos del sello desde SAP o con OCR del escaneo: se escriben a mano (RF-7).
- Dibujar a mano, con firma o trazo libre, sobre la página.
- Sellos con imagen (logo de la aseguradora): solo recuadro, rótulos y valores.

## Clarificaciones

- **02/12/2026, decisión del usuario:** el sello se puede poner en **cualquier documento que lo
  requiera**, no solo en la factura. Por eso es un interruptor por documento del checklist (RF-3).
- **02/12/2026, decisión del usuario:** el sello rojo «CREDITO» **no es necesario**.
- **02/12/2026, decisión del usuario:** el sello se genera con lo que Caja escribe, sin datos de
  SAP (RF-7).
- **02/12/2026:** por ahora solo La Ceiba, Rural y Universales llevan sello. Si otra aseguradora
  lo pide, quien administra lo define desde la pantalla (RF-1), sin tocar código.
