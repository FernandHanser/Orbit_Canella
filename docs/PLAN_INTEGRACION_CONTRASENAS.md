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
   - **Correos de otros temas** (avisos de facturas electrónicas, cobros de servicios, anticipos, cheques,
     transferencias, viáticos, altas de proveedores, estados de cuenta, planillas): se ignoran. No se rechazan,
     no aparecen en el panel y no reciben ningún correo; solo quedan anotados para no leerlos otra vez.
     Regla (Tesorería, 13 y 15/12/2026; `_es_de_otro_tramite` en `robot/correo.py`):

     | El correo trae | Se procesa si |
     |---|---|
     | OC y factura | Siempre |
     | Le falta la OC o la factura, y el asunto pide una contraseña o un trámite | Siempre (el aviso dice qué faltó) |
     | La OC o la factura, y es un escaneo interno («Attached Image») | Siempre: el OCR no siempre reconoce la otra (en noviembre, OC de Maquipos) |
     | Solo la OC | El asunto no es de otro tema (anticipo, cheque, transferencia, comisión, viático, alta de proveedor…) |
     | Solo la factura | El asunto nombra la OC («OC», «PO» u «orden de compra») |
     | Ni OC ni factura | Nunca |

     Revisión del 15/12/2026, solo lectura: en 30 días llegaron 2,998 correos al buzón y unos 1,276 eran de
     contraseñas o facturas. De los 474 rechazos de diciembre, la regla oculta 270; de las 349 aceptadas, ninguna.
   - **Remitentes de otro trámite** (Tesorería, 17/12/2026): Administración manda los **anticipos** a Tesorería
     con su OC y su factura, así que la regla de arriba los tomaba como trámite y había que rechazarlos a mano
     (#7788–#7793 y #7831). La OC no dice «anticipo» en ningún lado: llega escaneada y en SAP es de contado,
     igual que una normal. Lo que sí la distingue es quién la manda. Desde noviembre llegaron 18 OC de esos
     remitentes y ninguna tuvo contraseña nunca. Los correos de las direcciones de
     `CONTRASENAS_CORREO_REMITENTES_OTRO_TRAMITE` (en el `.env`, separadas por coma) se ignoran como los de otro
     tema, sin descargar sus adjuntos. Si Tesorería reenvía uno de esos correos, el remitente ya es Tesorería y
     se procesa normal. Desde el 21/12/2026 también se ignora, sin descargar sus adjuntos, el correo de alguien de
     Canella (`CONTRASENAS_CORREO_DOMINIO_INTERNO`) cuyo asunto dice «anticipo»: lgutierrez@ mandó un escaneo de
     anticipos de Maquipos (rechazadas N.º 113 a 117, tres OC ya con su anticipo en SAP) y no se le puede ignorar
     por remitente porque también manda trámites normales. Un proveedor que menciona un anticipo sí se procesa.
2. **Extrae los datos de los PDF:** texto directo con PyPDF2 y, si no hay texto, OCR con EasyOCR
   y Poppler. Obtiene NIT, empresa, OC, autorizador, facturas, totales, moneda y el número FEL.
   El Número de Autorización FEL se reconoce aunque el texto del PDF lo parta con un espacio dentro de
   un bloque (#7391).
   Si el número de factura sale pegado a su serie y la serie empieza con dígitos («No.3031780333408B1841», El Ébano
   con INFILE, 14/12/2026), la lectura se quedaba con los dígitos del inicio de la serie (3031780333408) y la
   solicitud se bloqueaba. Ahora se usa el número que da la autorización, solo si ese número está escrito seguido de
   su serie completa.
   Si Poppler no puede abrir un PDF escaneado, se reintenta y luego las hojas se dibujan con pdfium. Si nada lo
   abre, el correo no se procesa a medias: se reintenta en la siguiente corrida. El 10/12/2026 el correo de Compro
   pasó con 4 de sus 16 facturas por este error.
   Desde el 16/12/2026 hay un caso más:
   - **Serie y número en tabla.** Si la factura trae la serie y el número en una tabla («Serie | No. de DTE» en una
     fila y los valores debajo), se lee la hoja respetando las columnas, y solo cuando el número no está junto a su
     etiqueta. Caso #7736, Autoselect: el número 402148585 se perdía y el correo salía «falta la factura».
   - **Factura emitida por Canella (17/12/2026).** Los distribuidores que cobran comisiones (Lanforita, #7824)
     adjuntan como respaldo la factura de venta del vehículo que Canella le hizo al cliente. El robot la tomaba
     como factura por pagar y el trámite salía con sobremonto (Q1,013,700 en #7824). Ahora una hoja con Canella
     como **emisora** («Canella, S.A. Nit.: 32561-9») y, además, el número de transacción de la venta o un
     «NOMBRE CLIENTE» que no es Canella se guarda con el trámite como anexo, pero no se cobra. Esto vale también
     cuando el correo no trae otra factura. La regla tolera lo que el OCR cambia en las escaneadas
     («Canela SA Nil: 32561-0»). Antes de activarla se revisaron solo leyendo 1,030 hojas de facturas y 1,054 de OC
     aceptadas, y 393 hojas escaneadas de la caché del OCR: solo marcó las facturas de venta de Canella.
   - **Reparto en grupos por monto (17/12/2026).** Cuando una factura no dice su OC, el robot la une a la OC de su
     mismo total (planes C y D). Eso no alcanza cuando una OC tiene varias líneas y llega una factura por línea:
     ninguna iguala sola el total y todas caían en la primera OC del correo. Ejemplo, Lanforita #7829: las 3
     comisiones de la OC 44018252 (Q39,785) quedaron en la 44018455, que salió con Q39,785 de sobremonto, y la
     44018252 salió sin factura. Ahora, si una OC queda excedida, las facturas que no nombran su OC se reparten en
     grupos, solo si con el reparto **todas** las OC del correo cuadran exacto y no hay otro reparto posible. Las
     facturas que sí nombran su OC no se mueven. Si hay dos repartos posibles, falta la factura de alguna OC o el
     cálculo se alarga demasiado, no se adivina y el trámite sigue como antes.
   - **Total con columna de descuento (17/12/2026).** De la fila «TOTALES» de la factura se toma el monto mayor,
     porque casi siempre es «descuento, impuestos, total». Algunas facturas (Roble Blanco, certificador
     Guatefacturas, rechazada N.º 30 del 17/12) traen «subtotal, descuento, total»: el mayor es el subtotal antes del
     descuento y la factura salía con un sobremonto igual al descuento (Q524). Ahora, si la factura tiene columna de
     descuento y el primer monto menos un descuento de la fila da exacto el último, el total es el último. Sin esa
     columna se sigue tomando el mayor, porque «total con IVA, IVA, base» también resta exacto. Además, «TOTAL EN
     GTQ: CUATRO MIL… CON 00/100» se reconoce como total en letras, que solo se usa de respaldo. Antes de
     publicarlo se comparó la regla vieja con la nueva, solo leyendo: no cambia ningún total en las 1,076 facturas
     aceptadas ni en las 418 hojas escaneadas de la caché del OCR.
   - **Total solo en letras (18/12/2026).** Algunas facturas digitales (TBWA, certificador Megaprint, rechazada
     N.º 46 del 18/12) traen todas las etiquetas arriba y los montos aparte («Q.4,471.88»): ninguna línea con
     «TOTAL» trae el monto y la factura quedaba en Q0. El total en letras, que es el respaldo, solo se usaba si
     cuadraba con el total de la OC, y la OC escaneada se leyó mal (Q4,452.00 en lugar de Q4,471.88). Ahora, si no
     se leyó ningún total en números, vale el total en letras cuando la factura escribe ese mismo monto en números.
     No depende de la OC. En las 1,076 facturas aceptadas no cambia ningún total.
   - **Boletas Declaraguate (18/12/2026).** El gestor de traspasos y placas (Erna Alejandra González Rodas) cobra
     con una sola OC sus honorarios, que factura, y los impuestos que pagó por Canella (SAT-2311 IVA de traspaso,
     SAT-8028 y SAT-8611 privativos), que solo traen su boleta. Tesorería graba la factura por el **total de la
     OC** (factura + boletas) y SAP la registra igual. El robot ignoraba las boletas y rechazaba el trámite
     (rechazada N.º 54 del 18/12: factura Q2,700, 18 boletas Q2,880, OC Q5,580). Ahora la hoja «BOLETA
     DECLARAGUATE» se guarda como anexo, se lee su «Monto a pagar» y su número de formulario (cada hoja trae la
     boleta dos veces y se cuenta una), y las boletas se suman a la factura de la OC a la que le falta. Solo si
     cada OC incompleta tiene una sola factura, ninguna está excedida, todas las boletas tienen monto legible y con
     ellas **todas** las OC del correo cuadran exacto; si no, no se toca nada. La propuesta avisa de cuánto es la
     factura y cuánto las boletas. Revisado solo leyendo: ningún trámite aceptado trae boletas; de los rechazados
     con boletas, la OC 42017948 cuadra, la 42017440 ya cuadraba sin ellas y la 42017902 sigue sin cuadrar por
     Q15 (la OC dice IVA Q1,198.02 y la boleta Q1,183.02), así que se revisa a mano.
   - **Agente aduanal con cuenta ajena (18/12/2026).** Transexpress (Telefacsimil) factura en FEL solo su
     servicio; el IVA de la importación que pagó por Canella va como «TOTAL CUENTA AJENA» y se cobra junto
     («TOTAL CANCELAR»). Tesorería graba la suma, que es el total de la OC (A-96227: Q950.90). El robot tomaba el
     mayor monto de la hoja, y cuando el valor CIF de la póliza tiene tres cifras («CIF de Q207.98») lo tomaba por
     total de la factura y de la OC (rechazada N.º 66 del 18/12: sobremonto de Q79). Ahora, con cuenta ajena, el
     total de la factura es el total en letras más la cuenta ajena, si esa suma está escrita en la factura. Y en la
     OC se lee también el pie sin moneda con las etiquetas antes de los montos («Sub Total Sin IVA IVA TOTAL 117.84
     11.14 128.98»), solo si subtotal + IVA da el total. Revisado solo leyendo: las tres facturas aceptadas con
     cuenta ajena dan lo que grabó Tesorería, y ninguna OC aceptada cambia de total.
   - **Chasís en la OC y en la factura (18/12/2026).** Auto Select mandó tres facturas iguales (Q4,633.20) para
     tres OC iguales, sin que la factura diga su OC: el robot las cargaba todas a una (rechazada N.º 69 del 18/12).
     Cada OC trae en Comentarios el chasís del vehículo y su factura lo repite. Ahora, si la factura no dice su OC ni
     la OC nombra la factura, se une a la única OC del trámite cuyo chasís (VIN de 17 caracteres; el escaneo puede
     leer O por 0) está escrito en la factura. Un chasís que aparece en dos OC no decide.
   - **Etiqueta «No. DTE:» (18/12/2026).** Las facturas de ecofactura escriben el número como «No. DTE: 2028160379» y
     ninguna regla lo leía. En un escaneo el robot lo sacaba de la autorización, y si el escaneo cambiaba una letra
     (Perinola: 4 por A y B por 8) la factura quedaba sin número: rechazadas N.º 63, 65 y 70 del 18/12, con dos
     avisos al proveedor. Ahora se lee «No. DTE» y se compara con la autorización como cualquier número leído:
     si no coincide ni corrigiendo las confusiones del escaneo, queda la alerta para revisar.
   - **Total en letras con el escaneo destrozado (18/12/2026).** Globustek manda facturas escaneadas con el total
     en cursiva; el escaneo no leyó el total en números y el total en letras salió con una palabra partida
     («CUARE,NTA») y otra destrozada («SEISC/E/VIOS»). El robot tomó otro monto por total y rechazó el trámite de
     6 OC (rechazada N.º 71 del 18/12: sobremonto de Q0.40 en la OC 44022781 y faltante de Q890 en la 44022792).
     Ahora, al leer, dos pedazos que no son palabras de número se juntan si juntos forman exactamente una. Y
     después de consultar SAP, si a la OC le falta monto, el total en letras de su factura se compara con lo que
     falta cambiando cada pedazo ilegible por la palabra de número que más se le parece: si da exacto, se usa ese
     monto. Solo confirma el monto de SAP, nunca lo deduce: una palabra legible no se cambia, los centavos deben
     coincidir, y si un pedazo se parece a dos palabras de distinto valor (SESENTA y SETENTA) o a ninguna, no se
     confirma nada. Revisado solo leyendo en 1,676 hojas (facturas aceptadas y caché del OCR): juntar pedazos no
     cambia ningún total, y la lectura tolerante solo difiere de la estricta en tres hojas, las tres bien
     («TPECE MIL» por Q13,000.00, «OUATROC|ENTOS» por Q400.00 y la de Globustek).
   - **Total con el punto decimal perdido (21/12/2026).** La factura escaneada de Marcelo Ardón (rechazadas N.º 59 y
     64 del 18/12) se leyó «TOTALES: 0.00 0 00 12,527 53», sin puntos, y el total quedó en Q15.52, la hora de
     emisión «15.52.30». Como con el total en letras, solo se confirma el monto de SAP: si a la OC le falta
     exactamente lo que trae la fila TOTAL o TOTALES con un espacio en lugar del punto, y entre la etiqueta y el
     monto no hay texto, se usa ese monto. Nunca se deduce de la factura sola.
   - **OC que ya tiene contraseña por su total (21/12/2026).** Un escaneo interno de New Holland (rechazadas N.º 97
     a 100 del 21/12) traía 4 OC que ya tenían contraseña del 18/12 por su total exacto en SAP; como no se leyeron
     bien los números de factura, salieron «no se pudo leer» o «sobremonto» en lugar de duplicado. Ahora, si un
     registro ya iba a rechazarse por lectura o montos (sobremonto, ilegible, faltan documentos, sin factura, no
     cuadra, sin total, NIT de la factura) y **todas** sus OC tienen contraseñas vigentes del mismo proveedor en STOD
     que suman su total, queda como DUPLICADO con esas contraseñas y el motivo anterior al final. No cambia el
     resultado (sigue rechazada), no toca los rechazos por regla de Tesorería y no avisa al proveedor: no se sabe qué
     factura repitió y el aviso de sobremonto o ilegible sería falso.
   - **Varias facturas sin su OC en el mismo correo (21/12/2026).** Universal de Motos (rechazada N.º 111 del 21/12)
     mandó la OC 26012552 con su factura en el mismo PDF y, aparte, tres facturas nuevas de OC viejas, cada una
     con la contraseña que esas OC ya tenían; las tres no nombran su OC. Dos fallas la rechazaron por sobremonto:
     1. En esas facturas se tomó una línea por total (Q760 en lugar de Q2,009.98). Ahora el total en letras se usa
        también cuando es **mayor** que el total en números y la factura escribe ese mismo monto en números
        («Q 2009.98»): no depende de la OC ni de cómo quedaron agrupadas las facturas.
     2. Las tres cayeron en la única OC del correo. Antes solo se apartaba **una** factura sin su OC; ahora, si las
        facturas de su propio documento (la nombran o vienen en su PDF) cubren la OC exacto, se apartan **todas**
        las que no la nombran, en un registro «Factura sin su OC» que revisa Tesorería, sin aviso al proveedor.
     Cuando de una OC se apartaron facturas, su contraseña lleva la alerta «revisar» y no se crea sola: quien valida
     confirma que lleva solo las facturas de su OC.
   - **Factura de otro NIT (21/12/2026, Tesorería).** La factura debe estar emitida por el mismo NIT que el
     proveedor de la OC en SAP. Si coincide, sigue normal; si no, la OC se rechaza «NIT no coincide» y se avisa al
     proveedor (aviso `nit`). Solo los proveedores de la lista «Facturas de terceros» pueden presentar facturas de
     otro NIT: entran aceptadas con la alerta «Factura de tercero» para que quien valida lo confirme. Antes toda
     factura de otro NIT entraba así (del 16 al 18/12, cuatro: N.º 38, 64, 70 y 73). La aceptada N.º 52 del 18/12
     (OC de Josué Oropin, factura de KRAS, S.A.) salió «no se pudo confirmar el NIT»: el NIT del emisor venía pegado
     al número de factura y justo después de la etiqueta suelta «CERTIFICADOR:», y se tomaba como el del
     certificador. Ahora, si entre «Certificador» y el NIT está el título «Factura Electrónica», es el del emisor
     (revisado en 1,019 facturas aceptadas y 799 hojas del caché del OCR: ningún resultado cambia).
   - **Factura fuera de mes (21/12/2026, Tesorería).** Solo se tramitan facturas emitidas en el mes en que llega el
     correo (hora de Guatemala), sea cual sea la cuenta contable de la OC (1, 2, 5 o 6). La OC con una factura de un
     mes anterior se rechaza «Factura fuera de mes» y se avisa al proveedor (aviso `factura_fuera_de_mes`, que debe
     estar en `CONTRASENAS_AVISOS_PROVEEDOR`): «no procede la gestión de su contraseña de pago». La fecha es la
     etiquetada «Fecha de emisión»; si no está, la de certificación (etiquetada o el sello FEL «2026-11-03T12:15»), y
     si tampoco, una fecha seguida de su hora. No se usa la fecha más cercana a la autorización: en muchas facturas es
     el vencimiento. Si la emisión no cae en los 5 días antes de la certificación, o hay varias fechas, se toma la más
     reciente, para que una mala lectura nunca rechace una factura del mes. Si no se lee ninguna fecha (el 4 % de los
     PDF digitales y cerca del 40 % de los escaneos), no se rechaza: la propuesta lleva la alerta «Revisar» y la
     contraseña no se crea sola. Si la OC ya tiene contraseña por su total, queda como DUPLICADO. En las 1,019 facturas
     aceptadas de oct-dic 2026, 36 eran de un mes anterior al del trámite y hoy se habrían rechazado.
   - **Lectura de la fecha, el total y la pareja OC-factura (23/12/2026).** El 22/12 solo 11 de 60 facturas
     traían una fecha legible y 4 rechazos (N.º 124 a 127) eran trámites que se debían aceptar. Cambios:
     1. *Fecha de emisión.* Se leen también las casillas «DÍA MES AÑO» («15 12 2026», «22 DICIEMBRE 2026», con
        el NIT en medio), la fecha detrás de «Guatemala,», el sello con la T y los dos puntos mal escaneados
        («2026-12-10715.21.49»), la etiqueta separada de su fecha (encabezado de tabla, «FECHA:» sola) y el
        encabezado de Claro con tres fechas (la emisión es la segunda). Ninguna fecha posterior al día en que llegó
        el correo cuenta como emisión: Galma (N.º 128) daba su vencimiento 08/01/2027. La fecha lejos de su etiqueta
        no se impone a la certificación: solo vale sin ella o si cae en los 5 días antes.
     2. *Pareja OC-factura en un solo PDF.* Si el PDF empieza con una factura, cada factura va con la OC de la
        hoja **siguiente**; antes iba con la anterior y Claro (N.º 124) quedó con cada factura en la OC equivocada.
        Si una sola de las OC vecinas tiene el total de la factura, gana esa.
     3. *Total.* Se lee «Valor en letras» (Disatel) y los centavos «CON 88/00». Para **confirmar** un monto de SAP
        con el total en letras, una palabra destrozada vale si se parece a la del monto con un margen de 0.10
        (FERCA, N.º 125: «IRIINTA» → TREINTA, Q1,136.00); para deducir el total sigue el margen de 0.15.
     4. *Facturas que se descartaban.* La hoja que solo repite la autorización de la factura de una hoja anterior
        del mismo PDF es su continuación y le aporta el total (Disatel, N.º 126, Q10,430.00). Si el número escrito
        difiere en un solo dígito del que da la autorización y la serie está escrita aparte, vale el de la
        autorización, con una nota en la factura (FERCA). Se acepta «No."» como etiqueta del número (SILSA, N.º 127).
     En 1,340 facturas ya leídas: con fecha de 1,095 a 1,245; cambian 2 fechas (ambas DISMAR, ahora la de emisión y
     no la de impresión) y 5 totales (ahora el escrito en letras). Los 27 aceptados del 21 y 22/12 dan las mismas
     facturas, totales y OC. No se reprocesa nada de lo ya aceptado o rechazado. Pruebas:
     `test_formatos_del_22_de_diciembre`, `test_una_fecha_posterior_a_la_llegada_no_es_la_emision`,
     `test_si_el_pdf_empieza_con_factura_va_con_la_oc_vecina_de_su_monto`, `test_valor_en_letras`,
     `TestNumeroConUnDigitoMalLeido` y `TestHojaDeContinuacion`.
   - **Factura a nombre de otro (23/12/2026).** La factura debe estar a nombre de Canella, S.A. (NIT 32561-9). Antes
     no se revisaba: solo el emisor (factura de otro NIT) y la mención de Mauto. En STOD de producción, Tesorería
     hace la contraseña de una factura a nombre de otra empresa del grupo en esa empresa (MQ-1125, IP-322, D-207 y
     D-208 de nov-dic 2026). Las dos de terceros con contraseña de Canella (A-96149, Grupo Los Tres Guatemala, y
     A-96213, Multicopy) no se pagaron: el proveedor mandó después otra factura a nombre de Canella, SAP registró y
     pagó esa, y las dos contraseñas quedaron duplicadas en STOD. Por eso no se rechaza: la factura lleva la alerta
     «Factura a nombre de otro» (revisar) y la contraseña no se crea sola. Vale el NIT del receptor etiquetado
     («NIT Receptor», «NIT del cliente») y, sin él, que una factura FEL no nombre a Canella ni su NIT. Si es de
     Taller, SCR, Maquipos, VESA o INVERCA (NIT de su base de SAP), la alerta dice en qué empresa de STOD va. Solo
     en las OC de Canella. En 2,157 facturas FEL de nov-dic 2026 marca 1 de las 1,134 aceptadas (la A-96149) y 58
     de las 1,023 rechazadas y escaneos (47 de otra empresa del grupo). Pruebas: `TestFacturaANombreDeOtro`,
     `test_factura_a_nombre_de_otro_no_se_crea_sola` y `test_factura_a_nombre_de_otro_entra_aceptada_y_no_se_crea_sola`.
   - **PDF de menos de 10 KB (28/12/2026).** El robot, como el prototipo, descartaba todo adjunto de 10 KB o menos.
     La factura electrónica de Restaurantes y Servicios para la OC 43004138 (Gala, 23/12/2026) pesaba 7.6 KB: el
     robot no la leyó y rechazó el trámite por «Faltan documentos base: Factura» (rechazada N.º 140). Ahora a un
     PDF solo se le pide que no esté vacío; uno que no sea OC ni factura ya se descarta por su contenido. Los XML
     siguen con el límite. De 499 correos con adjuntos desde el pase, ese fue el único PDF tan pequeño. Prueba:
     `test_la_factura_en_un_pdf_de_menos_de_10_kb_tambien_se_lee`.
   - **Texto tapado en el PDF (28/12/2026).** Gastech (OC 26014306, por Solitek) arma cada factura sobre una vieja:
     la tapa con rectángulos blancos y escribe encima la nueva. En la hoja solo se ve la nueva (F0811425-2387495997
     por Q1,083.07 y CE24DCF3-1289962364 por Q43.79, que suman el total de la OC), pero el texto del PDF trae las
     dos y el robot leyó la vieja (1688813965, de 2022, a Puma Energy, Q17,904.69): rechazada N.º 158 por
     «sobremonto». Ahora, antes de leer una hoja, se quita el texto que un rectángulo blanco opaco dibujado después
     tapa por completo (la base y la mitad de la altura de la letra; un subrayado blanco no tapa, ni un rectángulo
     gris, semitransparente o solo con borde). Un PDF sin texto tapado se lee igual que antes. En los 949 PDF
     guardados desde el pase solo cambian esas 2 hojas; leyendo solo lo visible, el trámite sale aceptado por
     Q1,126.86. Pruebas: `TestTextoTapado`.
   - **Formatos de fecha y texto tapado con líneas (28/12/2026).** Revisión de las 613 hojas de factura guardadas
     del 16 al 28/12:
     1. *Rectángulo trazado con líneas.* Revtec (OC 32001871, aceptada N.º 99) tapa un documento de prueba de
        Novica de 2019 con rectángulos blancos dibujados con cuatro líneas, no con «re». El robot tomó la serie y el
        número de ese documento (0EB71D5F-814500411, fecha 21/06/2019) en vez de los de la factura
        (F8E47517-3689303479, 18/12/2026), y así quedó en la contraseña A-96789. Hoy esa fecha la rechazaría
        «fuera de mes». Ahora el trazo cerrado de cuatro esquinas rectas cuenta como rectángulo; una figura blanca
        de otra forma no tapa. En 969 PDF solo cambia esa hoja además de las de Gastech.
     2. *Fecha que se lee de dos formas.* Infile en Cemaco escribe la certificación mes/día («12/1/2026
        9:40:42AM» con la emisión 01/12/2026): se leía 12 de enero y hoy se rechazaría «fuera de mes». Una fecha
        así se lee al revés si así es otra fecha de la hoja, y solo hacia una fecha más reciente.
     3. *Año con coma.* El sistema de Megaprint de Isuzu, Cofiño Stahl y Hino escribe «14/12/2,026» y
        «17/Dic/2,026»: ahora se lee.
     4. *Fecha sin etiqueta.* Si no hay fecha etiquetada, de certificación ni con hora (Baco: «GUATEMALA :
        23/12/2026»; Oropín: «17 de Diciembre de 2026»), vale una fecha de la hoja solo si todas las de hasta el día
        del correo son de ese mes: confirma el mes, nunca rechaza.
     Siguen sin leerse, con la alerta «Revisar»: la fecha pegada al número («18-12-20261178094924», facturas
     cambiarias de Megaprint), los escaneos con la fecha destrozada («1711212026») y las hojas sin fecha. No se
     reprocesa nada de lo ya aceptado o rechazado. Pruebas: `test_formatos_del_28_de_diciembre`,
     `test_una_fecha_ambigua_no_se_lee_al_reves_hacia_atras`, `test_fecha_sin_etiqueta_del_mes_del_correo`,
     `test_fecha_sin_etiqueta_que_no_se_toma` y los casos de trazo en `TestTextoTapado`.
   - **Liquidación de la gestora de placas (21/12/2026).** Las gestoras de placas (Zamara Rodas y Osberto Salazar,
     «Placascanella») cobran con una sola OC sus honorarios, que facturan («Factura presentada por gestora en su
     Liquidación»), y lo que pagaron por Canella sin factura propia: el impuesto de circulación (cuenta 21020210,
     cobros por cuenta ajena) y otros gastos no deducibles (cuenta 63010401). Tesorería graba la factura por el
     **total de la OC** (70 de las 74 contraseñas de OC de gestoras de 2026; las otras 4 son reingresos) y SAP la
     registra igual. El robot la rechazaba por faltante (rechazadas N.º 86 y 88 a 92 del 18/12, y 93 a 95 del 19/12)
     y, con varias OC, cargaba todas las facturas a la primera (N.º 86). Ahora `datos_ocs_sap` suma las líneas de
     esas dos cuentas de cada OC y, si la **única** factura de la OC da exacto el resto (los honorarios), se le suman
     esos gastos; antes, una factura que no nombra su OC pasa a la OC cuyos honorarios iguala, si la suya no cuadra.
     Si la factura no da exacto los honorarios o la OC tiene dos facturas, no se toca nada. Como la OC lleva cuenta
     2, la contraseña la revisa Tesorería antes de crearse, y la propuesta avisa de cuánto es la factura y cuánto
     los gastos. Esto reemplaza lo que el prototipo hacía con esas OC (caso 10, OC 44022450: rechazar y pedir más
     documentos), que no era lo que hace Tesorería: grabó esa misma OC como A-95877 por el total.
   - **Escaneo de pendientes de varios proveedores (28/12/2026).** Un escaneo de 37 hojas con 14 OC de cinco
     proveedores (las dos gestoras, Disatel, Soluciones y Servicios, Claudia Muñiz) quedó rechazado en las
     N.º 167 a 170 aunque 11 OC cuadraban. Cuatro causas, cuatro reglas:
     1. *Honorarios iguales.* Cuatro OC de Osberto Salazar tienen honorarios de Q448; con varias OC posibles la
        factura no se movía. Ahora va a la OC cuya hoja está pegada a la factura en el PDF (antes, o después de la
        factura y sus hojas sin número). Con una OC posible a cada lado no se adivina.
     2. *Cada parte se ajusta con SAP.* Los gastos de la liquidación y la confirmación del total se calculaban antes
        de separar el correo por proveedor, con facturas de otros proveedores mezcladas en la OC de la gestora: la
        OC no tenía una sola factura y no se sumaron los Q33,850.50. Ahora se repiten en cada parte. Una factura de
        otro proveedor del correo va a la única OC de ese proveedor, si tiene una sola.
     3. *Lo que Tesorería no tramita va aparte.* La OC 44023177 (Taller zona 13, gestión propia) rechazó las otras
        siete de Osberto. Una OC de gestión propia, fuera de cartera, de otra empresa del grupo o con cuenta no
        admitida va ahora en su propio registro, que no se muestra; las demás de la misma persona se evalúan sin
        ella. Cualquier otro problema (sobremonto, falta la factura…) sigue rechazando la contraseña entera.
     4. *Total y su IVA.* La factura escaneada de Disatel trae el total en la tercera hoja, sin número y con la
        autorización ilegible, y su total en letras salió destrozado («DIEZ VIL cuaTROCIEHTOS TRENTA»). Una hoja de
        factura sin número ni autorización que sigue a otra factura del mismo PDF, sin una OC en medio, le aporta
        su texto solo para confirmar el monto de SAP. El monto que le falta a la OC se confirma si la factura trae
        escritos ese monto y su IVA (12/112, a un centavo): «GT01,117.50 GTQ 10,430.00».
     Siguen rechazadas, y está bien: la 44023177 (gestión propia), la 26014307 (Mauto) y la 37001406 (ya en
     A-96373). Al repetir con estas reglas los 326 registros del panel desde el pase, solo cambian además las
     rechazadas N.º 118 y 124 (la OC 34015660 del Taller Isuzu Periférico rechazaba otras dos que cuadran) y la
     N.º 155 (Rexcargo: «TOTALES 7,556.00 906.72 8,462.72», se tomó el subtotal sin IVA y faltaban Q906.72).
     No se reprocesa nada: Carol debe reenviar el correo. Pruebas:
     `test_con_el_mismo_facturable_va_a_la_oc_pegada_a_su_factura`,
     `test_en_la_parte_de_la_gestora_se_suman_los_gastos_de_su_liquidacion`,
     `test_factura_de_otro_proveedor_va_a_su_unica_oc_y_se_confirma_su_total`,
     `test_la_oc_de_gestion_propia_no_rechaza_las_demas_de_la_persona`, `TestTotalConIva` y
     `test_la_hoja_sin_numero_ni_autorizacion_sirve_para_confirmar_el_monto`.
   - **Texto de signos sin palabras (30/12/2026).** La factura FEL de Trans Express (OC 21003440, rechazada N.º 174)
     trae una capa de texto cuya fuente da cada glifo como un signo común («!"#$ %%" &'()*%+,»): 1,268 caracteres y
     ninguna palabra. Pasaba de 100 caracteres, contaba como texto digital, no se leía con OCR y el trámite se
     rechazó por «Faltan documentos base: Factura». Ahora una hoja es digital solo si su texto trae al menos 3
     palabras de 3 letras o más; si no, se lee con OCR como una hoja escaneada. En 819 hojas digitales guardadas la
     que menos palabras tenía traía 7, y solo cambia esa factura. Con OCR se lee la 845695560 por Q7,498.36,
     verificada con su autorización FEL. No se reprocesa: Carol debe reenviar el correo. Pruebas:
     `test_hoja_con_texto_de_signos_sin_palabras_se_lee_con_ocr` y `test_un_indice_con_pocas_letras_sigue_siendo_digital`.
3. **Consulta STOD y SAP** (servidores vinculados), solo con `SELECT`. Valida el proveedor, la
   condición de pago, los anticipos y si las facturas ya tienen contraseña.
   - Si la factura tiene una contraseña vigente del mismo proveedor, se bloquea.
   - Si la contraseña es de otro proveedor, se pide revisar solo cuando el monto coincide o falta. Con otro monto
     es otra factura: en FEL dos emisores pueden repetir el número (#7391).
   - Aun así, STOD no deja grabar un número que ya esté en cualquier contraseña (`CPRO_ConsultaPor_Factura` no
     mira el proveedor). Esa factura va en una **contraseña aparte**, con un dígito al final del número (1, o el
     siguiente libre), como lo hace Tesorería (#7422: la 2977579024 de Dual chocaba con A-58522 de INVEROC y
     Tesorería la grabó como 29775790241 en A-96496). La propuesta lo avisa sin frenar la emisión. En las
     empresas que graban SERIE-NÚMERO no aplica: la serie ya distingue el número.
   - **Entregas parciales ya tramitadas (18/12/2026).** Para saber cuánto lleva una OC se suman, además de las
     facturas que registró el robot, las que ya están en contraseñas vigentes de STOD de esa OC y del mismo
     proveedor (p. ej. hechas a mano antes del pase), sin contar dos veces las del robot ni las del correo. Caso
     Cofiño, rechazada N.º 34 del 17/12: la OC 44021165 (Q357,120) tenía Q283,350 en A-95497 y A-95971, y la
     factura nueva de Q73,770 la completaba exacta, pero salía «faltan Q283,350». Si STOD no responde, solo cuenta
     lo del robot. Revisado solo leyendo contra los 100 trámites desde el pase: ninguno aceptado cambia, y entre
     los rechazados solo Cofiño pasa a aceptado.
   - **El número de cada OC lo confirma SAP** (#7435: la capa de texto del escáner decía 26414154 y la OC es
     la 26014154):
     - Si la OC no existe en SAP, se busca una OC del mismo proveedor (NIT) que esté abierta, tenga el mismo total
       y tenga un solo dígito distinto. Si hay exactamente una, se usa esa, con un aviso informativo.
     - Si no hay una sola, la OC queda **bloqueada**, con el motivo: no existe, está anulada (#6954) o es de otro
       proveedor.
     - Justo antes de grabar, con Aceptar o con la emisión automática, se vuelve a comprobar en SAP que cada OC
       exista, esté vigente y sea del proveedor.
   - **El total de cada OC también lo da SAP.** Las facturas que no dicen su OC se unen a la OC de su mismo
     total. Si SAP corrige el total que leyó el OCR, esas facturas se vuelven a unir con el total de SAP. Sus hojas
     pasan con ellas, para que el PDF vaya a la carpeta de su contraseña. Una factura solo se mueve si su monto
     coincide exacto con una sola OC sin factura (16/12/2026; #7732: el OCR leyó 6.41 en una OC de Q6,418.92, su
     factura quedó en otra OC y el correo salió rechazado por sobremonto y por una OC sin factura).
   - **Factura sin su OC, aparte** (16/12/2026). Si una factura no nombra su OC, no se encontró la OC en el
     correo y deja con sobremonto la OC en la que cayó, se aparta cuando, sin ella, esa OC cuadra exacto. Las
     demás OC siguen su curso y la factura queda en un registro propio, Rechazada («FACTURA SIN SU OC»), con
     sus hojas, para que la revise Tesorería; no se avisa al proveedor. Si dos facturas podrían sobrar, no se
     adivina y todo sigue como antes. Caso #7723 (Compro): la OC de una factura venía de cabeza, y el sobremonto
     tumbaba las 8 OC de Yamaha, que cuadraban (Tesorería hizo dos contraseñas a mano: A-96648 y A-96655).
   - **Empresa de la OC, solo entre las que tienen SAP** (16/12/2026, día del pase). STOD de producción tiene una
     fila «CANELLA » (Id 8) sin servidor de SAP, creada el 03/09/2026; por parecido de nombre el robot tomaba
     «CANELLA SOCIEDAD ANONIMA» como esa empresa y no validaba a ningún proveedor. Ahora el nombre leído se busca
     solo entre las empresas activas (`Status <> 3`) con servidor de SAP, y con dos del mismo nombre gana la de
     menor Id (INVERCA: la 6, no la 7 dada de baja).
4. **Concilia cada OC** contra sus facturas (completa, parcial, sobremonto o duplicada) y arma
   una **contraseña propuesta** por gerente, moneda y proveedor, con sus alertas.
5. **Archiva** los documentos en la carpeta de red, en el árbol de empresa, fecha, NIT,
   autorizador y OC.
   - **Ruta de más de 259 caracteres (31/12/2026).** El .70 no tiene activadas las rutas largas de Windows
     (`LongPathsEnabled` = 0): no abre una ruta de 260 caracteres o más. El informe de TEZO (OC 37001423, correo
     «FACTURA TEZO Y ASOCIADOS.» del 29/12) quedaba en 261. Guardarlo fallaba, el correo no se registraba y el robot
     lo reintentaba cada minuto, con OCR cada vez: 1,819 intentos hasta el 30/12, y todas las corridas terminaban en
     «advertencia». Ahora, si la ruta no cabe, el nombre del archivo se acorta por el final y conserva su extensión;
     también con « (1)», « (2)»… Pruebas: `test_nombre_que_no_cabe_en_la_ruta_de_windows_se_acorta`,
     `test_el_numerado_tambien_cabe` y `test_el_nombre_que_cabe_no_cambia`.
6. **Panel** (sin inicio de sesión) con estas funciones:
   - Validar y **Aceptar**: graba P1 y P2 en STOD.
   - Imprimir el paquete de Tesorería y el paquete del gerente.
   - Ver el reporte por gerente.
   - Ver, como en la pantalla de STOD, la condición de pago y la forma de pago que trae SAP.
   - **Proveedor sin forma de pago en SAP** (18/12/2026, pedido de Tesorería; antes bloqueaba Aceptar): la
     contraseña no se crea sola y queda para revisar, pero quien valida la puede crear con Aceptar (STOD no pide la
     forma de pago al grabar). Si no la acepta nadie, `revisar_forma_pago` la crea cuando Cuentas por pagar registre
     la forma de pago. Las propuestas guardadas con el bloqueo pasan a revisar al leerlas.
   - **Contraseña creada a mano en STOD** (18/12/2026, pedido de Tesorería): si mientras un registro aceptado espera
     (sin forma de pago, por validar…) alguien crea la contraseña directo en STOD, Aceptar la bloquea como duplicada
     y el registro se quedaba pendiente para siempre (aceptada N.º 84 del 18/12, A-96770). Ahora `revisar_forma_pago`
     revisa cada minuto los pendientes: si todas sus facturas están en contraseñas vigentes de STOD del mismo
     proveedor creadas después de que llegó el correo, el registro pasa a «Creada en STOD» y deja de verse en el panel
     (lista, tarjetas, búsqueda por OC y control de correos). No se borra: queda en la base con la contraseña de STOD,
     y su N.º del día no se reutiliza. Si la factura ya estaba en STOD cuando llegó el correo, es un reenvío y sigue a
     la vista. Solo consulta STOD.
     Lo mismo al procesar un correo (21/12/2026): si el robot estuvo detenido y mientras tanto Tesorería creó a mano
     la contraseña de ese correo, todas sus facturas están en STOD con fecha posterior a su llegada. Antes se
     rechazaba como duplicado (rechazadas N.º 76 a 81 y 85 del 18/12, A-96768 a A-96776); ahora nace como «Creada
     en STOD», sin aviso al proveedor, sin N.º del día (no deja hueco en la lista) y sin registrar sus facturas en el
     acumulado del robot: el reenvío se reconoce en STOD. Si alguna factura ya estaba antes, sigue siendo duplicado.
   - **Rechazos de lo que no tramita Tesorería** (21/12/2026, pedido de Tesorería): gestión propia (Grafipronto,
     taller zona 13 y taller Isuzu Periférico), gerente fuera de su cartera, otra empresa del grupo (Mauto) y cuenta
     contable no admitida. Como «Creada en STOD», nacen como «No la tramita Tesorería» y no se ven en el panel (lista,
     tarjetas, búsqueda por OC, control de correos y reporte), no toman N.º del día y no avisan al proveedor. Quedan
     en la base con su motivo y sus documentos en la carpeta Rechazadas. Solo si **todas** las OC del registro caen
     en esas reglas: si alguna tiene otro problema (sobremonto, ilegible…), el rechazo se ve como siempre. Los
     rechazos de Excluidos («No es de Tesorería», personas marcadas en Autorizadores) siguen a la vista. Aplica a los
     correos que llegan desde ese día: los registros ya rechazados no cambian.
   - **Reenvíos de lo ya procesado** (31/12/2026). Las rechazadas N.º 176 y 177 del 30/12 eran respuestas al correo
     de NEXSOFTWARE ya aceptado como N.º 169 (A-96843), con la misma factura y la misma OC: rechazos sin nada que
     revisar, que confundían en el panel. Ahora nacen como «Reenvío ya procesado»: no se ven en el panel, no toman N.º
     y quedan en la base con su motivo y sus documentos en Rechazadas. Para eso todo lo que trae el correo ya debe
     tener contraseña **con esa misma OC**, en el acumulado del robot o en una contraseña vigente de STOD del mismo
     proveedor. En el caso de una OC ya cubierta por su total en STOD, el correo no debe traer ninguna factura que no
     esté ya en esas contraseñas.
     Siguen a la vista, porque pueden ser un cobro doble:
     - una factura que entró con otra OC;
     - una factura nueva en una OC ya cubierta.

     Los avisos no cambian: a Canella nunca se le avisa, y al proveedor, una sola vez por factura (si todo venía de
     trámites aceptados, el aviso le confirma que ya se recibió). De los 41 duplicados desde el pase hasta el 30/12,
     37 eran la misma factura con la misma OC. Aplica a los correos que llegan desde ese día: los ya rechazados no
     cambian. Pruebas: clase `TestReenvioDeLoYaProcesado`,
     `test_sin_factura_nueva_es_un_reenvio`, `test_una_factura_nueva_en_una_oc_ya_cubierta_no_es_un_reenvio` y
     `test_el_reenvio_de_lo_ya_procesado_no_se_muestra_ni_toma_numero`.
   - **Corregir el número, la OC y el monto de una factura** que el robot leyó mal (16/12/2026; antes solo se podía
     quitarla). Lo corregido se comprueba como lo leído: que el número no sea el de una OC ni tenga otra contraseña
     vigente, que la OC exista en SAP y sea del proveedor, y que las facturas de cada OC sumen su total en SAP (si no,
     bloquea). Sin STOD no se acepta. La contraseña corregida nunca se crea sola, se marca «corregida» con lo que había
     leído el robot, y al rechazarla se libera también el número leído. Las facturas de entregas anteriores no se editan.
   - Mantener la tabla de autorizadores y la de proveedores de terceros.
   - Anular y cambiar autorizador, con los SP oficiales.
   - Revisar el control de correos.
   - **Número de cada registro** (16/12/2026, pedido de Tesorería): la lista muestra a la izquierda («N.º») el
     número de la solicitud en su lista; las aceptadas y las rechazadas tienen cada una la suya, desde el 1 y por
     orden de llegada (`numero_aceptada` y `numero_rechazada` en `CONTRASENAS_SOLICITUDES`). El robot numera al
     final de cada corrida de `revisar_buzon`, así que un correo que falla no gasta número. Un número dado no
     cambia: si Tesorería rechaza en el panel una aceptada, conserva el suyo y recibe el siguiente de rechazadas
     (queda un hueco en las aceptadas). En SQL Server, el robot y el panel no numeran a la vez (`sp_getapplock`,
     solo sobre la numeración) y un índice único filtrado impide repetir un número. Las dos columnas se agregaron
     a mano en AUTOMATE_CANELLA el 16/12/2026 a las 21:23, con respaldo previo
     (`AUTOMATE_CANELLA_20261216_2122.bak`); la migración `d1ccf4cf63f6` las respeta, numera las 15 que ya
     había y crea los índices.
   - **Lo pendiente pasa al día siguiente** (17/12/2026, pedido de Tesorería): la lista de un día ya no es solo lo
     que llegó ese día. Lo que sigue en trámite (`PENDIENTE`, `ERROR`, `GRABANDO`, `VALIDADA`, `ESPERANDO_OC`)
     aparece siempre en la lista de hoy, con la etiqueta «Viene de otro día», y sale de la de su día de llegada. Lo
     resuelto (generada, rechazada, anulada) se queda en el día en que se resolvió, también si había pasado de día:
     así no desaparece de la lista de hoy al generarla. Cada solicitud guarda su día en `dia_trabajo`
     (`CONTRASENAS_SOLICITUDES`): al llegar, el de llegada en hora de Guatemala; cada corrida de `revisar_buzon`
     pasa a hoy las que siguen en trámite. Si el robot no corre, la lista igual las muestra hoy. La fecha y hora del
     correo, la carpeta del trámite y el control de correos siguen con la llegada. El paquete del gerente toma las
     fechas igual que la lista. La migración `3ae955fca8c3` agrega la columna si falta y da a cada solicitud su día
     de llegada; al deshacerla la columna queda.
   - **Estado «Impresa»** (17/12/2026, pedido de Tesorería): al imprimir una aceptada desde el panel (Imprimir todo
     o Elegir páginas, en la lista, el detalle o Documentos), la lista muestra «Impresa» en la columna Contraseña
     STOD, justo debajo de su estado (Generada, Validar…); al pasar el mouse dice cuándo y quién (la última
     impresión). Se anota al armar el PDF que se manda a imprimir, en
     `impreso_en` (hora de Guatemala) e `impreso_por` (`CONTRASENAS_SOLICITUDES`). Si no se puede anotar, la
     impresión sale igual. Las rechazadas no se marcan. Migración `9e777c0d09a2`: agrega las columnas si faltan; al
     deshacerla quedan.
     La fila de una contraseña generada se ve en azul claro y pasa a amarillo claro (18/12/2026) cuando lo que se
     imprime incluye la hoja de la contraseña oficial; no hace falta imprimir todas las hojas (21/12/2026: el N.º 103
     del 19/12 se imprimió sin las hojas sobrantes de la OC y se quedaba azul). Hojas sin la contraseña, o un
     registro sin contraseña generada, muestran «Impresa», pero no cambian de color. Se anota en `paquete_impreso_en`; migración
     `b7d2e94c1a60` (agrega la columna vacía si falta; al deshacerla queda).
   - **Buscar por OC** (18/12/2026, pedido de Tesorería): la lista tiene el campo «N.º de OC» junto a los demás
     filtros. Busca, en aceptadas y rechazadas, entre las OC que el robot leyó de cada correo (`extracted_oc`), con
     las fechas, el estado y el gerente elegidos. Basta parte del número, y lo que no es dígito se ignora
     («OC 44022721»). Las tarjetas conservan la búsqueda al pasar de aceptadas a rechazadas y siguen contando todo
     el rango; «Quitar búsqueda» la quita. Si en esas fechas no está, la lista dice en qué día y con qué N.º aparece
     (hasta 10, de la más reciente), con enlace a ese día; si ningún correo la tiene, lo dice. Un correo cuya OC el
     robot no pudo leer no aparece en la búsqueda. La OC buscada queda en el registro de consultas (`oc`).
7. **Emisión automática:** graba sola, sin Aceptar, la contraseña nueva que no tiene alertas y
   cuya condición de pago no es CONTADO ni 8 días. Sin límite por día (Tesorería, 15/12/2026); un tope diario
   opcional se pone con `CONTRASENAS_EMISION_MAX_POR_DIA` mayor que 0.
   - **Proveedor sin correo en STOD** (desde el 17/12/2026, Tesorería): se crea sola como cualquier otra, porque
     la contraseña se envía a quien mandó el correo (ver «Enviar al proveedor»). La lista sigue mostrando «Sin
     correo en STOD» debajo de la contraseña, y al pasar el mouse dice a qué dirección va. Del 15 al 17/12/2026
     quedaba para Aceptar, porque entonces no le llegaba a nadie.
   - **Gerente asignado desde Autorizadores** (16/12/2026): cuando se registra en la pestaña Autorizadores a quien
     hizo la OC, el panel le pone el gerente a sus solicitudes pendientes que lo esperaban. En la siguiente vuelta
     de `revisar_forma_pago` (cada minuto) el robot intenta crear cada una **una sola vez**, con las mismas reglas
     que un correo nuevo: si no tiene otras alertas, se crea sola; si tiene alguna, queda para Aceptar. Si quien
     valida cambió algo después (otro gerente, facturas, fecha de cheque), se crea con Aceptar.
   - **Nunca dos contraseñas para la misma solicitud** (15/12/2026): el robot pasa la solicitud a GRABANDO solo si
     sigue PENDIENTE en la base, igual que Aceptar. Además, al grabar en STOD, las grabaciones de ORBIT de un mismo
     proveedor esperan su turno (`sp_getapplock`, hasta 30 s) y, con el turno, se vuelve a buscar cada factura en
     las contraseñas vigentes del proveedor: si ya está, no se graba nada. Hace falta porque `CPRO_InsertarContrasenasP2`
     inserta sin revisar duplicados.
   - **Cuenta contable de la OC** (primer dígito de la cuenta de sus líneas en SAP; regla de Tesorería del
     11/12/2026). Cuenta la fecha de llegada del correo, en hora de Guatemala:

     | Cuenta | Qué pasa |
     |---|---|
     | 1 y 5 | Se crea sola todo el mes |
     | 2 | Queda pendiente todo el mes: la revisa Tesorería |
     | 6 | Se crea sola hasta el último día de emisión automática; después queda pendiente |
     | Otra (3, 4, 7, 8…) o línea sin cuenta | Se rechaza en el panel, sin aviso al proveedor (`CUENTA_NO_ADMITIDA`) |

   - Último día de emisión automática de la cuenta 6: en diciembre de 2026, el 18. Desde enero de 2027, el 23; si el
     23 cae sábado o domingo, el viernes anterior.
   - Una OC puede tener líneas de varias cuentas (Telefacsimil: 1 y 2; placas: 2 y 6). No se parte, como hace
     Tesorería: manda la más estricta. Lo mismo entre las OC de una contraseña.
   - Las propuestas armadas antes de esta regla quedan pendientes hasta que se pulse Recalcular.
   - Aviso en el detalle (21/12/2026): una pendiente sin alertas que no se creó sola (cuenta 6 después del último
     día, cuenta 2, factura sin comprobar…) muestra «No se crea sola: <motivo>. Se crea con Aceptar.» como
     Información. Antes el motivo solo salía al pasar el mouse por «Manual» en la lista y parecía olvidada.
8. **PDF oficial** con los formatos Crystal de STOD (`.rpt`), mediante dos ejecutables .NET
   propios (`bin/crystal_pdf`).
9. **Correos al proveedor:** avisos de rechazo y el correo de la contraseña. Están construidos y
   **apagados**.
   - **Documentos en imagen (16/12/2026):** si falta la OC o la factura y el correo trae una imagen **adjunta como
     archivo**, el aviso es «Los documentos deben enviarse en PDF», con el nombre de la imagen, en lugar de «falta la
     orden de compra». Las imágenes pegadas en el cuerpo (logos y firmas) no cuentan. Caso #7735, Galma: mandó la
     OC en PNG y el aviso le habría dicho que no la mandó.
   - **Texto del correo de la contraseña (15/12/2026):** se pide a STOD en cada envío,
     `UTILS.dbo.usp_GetEmailBody('ContrasenaProveedor')`, por el servidor vinculado de STOD que apunta a
     `CONTRASENAS_STOD_SERVIDOR_UTILS` (128.1.200.167; en producción se llama `SAP_CANELLA` y en pruebas
     `128.1.200.167`). Así la fecha límite de recepción es siempre la de STOD; el SP solo lee. Si STOD no
     responde, sale la copia de ORBIT (versión del SP del 25/11/2026: el 23 del mes, el 18 en diciembre de 2026,
     sábado o domingo al viernes) y el envío queda anotado con `texto: copia de ORBIT`.
   - **Reenvío de un trámite ya aceptado, caso 13 (16/12/2026, #7799/#7800):** el proveedor escribió a
     proveedores-canella@ y 4 minutos después reenvió el mismo correo («Fwd:») a la dirección de Tesorería; las
     dos llegan al mismo buzón. El segundo es DUPLICADO y el aviso de rechazo le hacía creer que su trámite no
     pasó. Si todas las facturas repetidas del correo están en un trámite **Aceptada**, el aviso es
     `ya_recibidos`: «Ya recibimos sus documentos: su contraseña de pago está en trámite» (o «ya fue generada»,
     con su número de STOD), con la fecha de llegada del trámite aceptado. Se enciende con `duplicados`, se envía
     una sola vez por factura (junto con los de duplicados) y su copia también queda en «Correo de rechazos». Si
     el correo trae además documentos nuevos o el trámite anterior fue rechazado, sigue el aviso de duplicados.
   - **Copia de los avisos de rechazo (16/12/2026, pedido de Tesorería):** el aviso sale por SMTP desde el
     remitente de STOD y no queda en ningún buzón. Después de enviarlo en modo `produccion`, el robot guarda una
     copia en la carpeta «Correo de rechazos» del buzón de Tesorería (`CONTRASENAS_CORREO_CARPETA_RECHAZOS`; vacía =
     sin copia). La copia queda como correo enviado y leído, no como borrador, y lleva el mismo asunto, texto y
     logo. Si la carpeta no existe o la copia falla, el aviso ya salió: solo queda una advertencia en el registro.
     Con `CONTRASENAS_CORREO_ENVIO_MEDIO=owa` no se copia, porque el aviso ya queda en Elementos enviados.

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
  - Número de contraseña sin repetir (14/12/2026): STOD no lo impide (P1 lee el contador sin bloquearlo y la base usa `READ_COMMITTED_SNAPSHOT`), y el robot comparte la serie A con Tesorería. Justo antes de confirmar, `grabar_contrasena` revisa que ninguna otra contraseña tenga su número y que ninguna sesión de STOD esté esperando su grabación. Si pasa algo de eso, deshace todo y reintenta hasta 3 veces, con un segundo entre intentos; si sigue, no graba y avisa «Intente de nuevo».
  - Después de grabar, verifica la serie, el número, la cantidad de líneas y el total.
  - Además comprueba que la conexión real sea la del servidor configurado: `SRV-DESAIT5/STOD_SAPBONE` en pruebas o `SRV-STOD2022/STOD_SAPBONE` en producción (este último, preparado el 16/12/2026 para el pase).
- **Contra la doble grabación:**
  - El estado `GRABANDO` queda guardado antes de escribir en STOD.
  - Revalida en STOD justo antes de grabar.
  - Tope diario de emisión automática opcional (por defecto, sin límite).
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
| **Candado de grabación** | **Hecho para el pase (16/12/2026):** el código conoce solo los dos STOD (pruebas y producción) y verifica el servidor real antes de grabar; en producción exige además la fecha del pase (`CONTRASENAS_STOD_GRABAR_DESDE`). Cuál se usa lo decide `CONTRASENAS_STOD_SERVIDOR` | Quitar el candado, o un `CONTRASENAS_STOD_SERVIDOR_PERMITIDO` en el `.env`, que dejaría abrir cualquier servidor sin cambiar código |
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

---

## 7. Lo apagado y las conexiones: pruebas y producción

Inventario del 02/12/2026, **verificado** contra el `.env` de pruebas del prototipo (el que se usa),
su plantilla `.env.produccion`, STOD de pruebas y el código. Aquí no van usuarios, contraseñas ni
direcciones de correo: viven en los `.env`, que no se versionan.

### 7.1 Qué puede afectar la vida real hoy

| Pieza | Estado | Verificado |
|---|---|---|
| Robot y panel del prototipo | **Apagados** desde el 02/12/2026 a las 09:00. Nadie lee el buzón ni graba en STOD | Sin proceso ni tarea programada; puerto 5002 cerrado en el equipo y en el .70; último registro en `CONTRASENAS_SOLICITUDES` a las 09:00 |
| Módulo `contrasenas` de ORBIT | **Solo lectura** y sin publicar (rama `feature/contrasenas-consulta`) | Ninguna ruta acepta cambios (prueba `test_ninguna_ruta_acepta_cambios`) |
| Lo único que escribe el módulo | Sus eventos de consulta en el log central | Spec 001, RF-17 y RF-18 |
| Al arrancar ORBIT con el módulo contra la base compartida | El núcleo lo anota en el catálogo de módulos (sin usuarios). Para quien no tenga el código aparece como «sin código»; no borra nada | `app/core/catalogo.py` |
| Migración `03faba6c56e6` | **Sin aplicar.** La base sigue en `c2e8b5a41f07` | Tabla `alembic_version` |

### 7.2 Interruptores del prototipo

Todo lo que sale hacia afuera o graba está detrás de un interruptor. En ORBIT pasarán a llamarse
`CONTRASENAS_*`, con los mismos valores por defecto (apagados).

| Interruptor | Qué hace si se enciende | Pruebas (`.env` en uso) | Plantilla de producción |
|---|---|---|---|
| `NOTIFICACIONES_MODO` | Interruptor general de correos hacia afuera: `log` no envía nada, `prueba` desvía todo a una dirección de prueba, `produccion` envía a los destinatarios reales | `log` | `log` |
| `NOTIFICACIONES_CORREO_PRUEBA` | Dirección a la que se desvía todo en modo `prueba` | **No está:** el modo `prueba` no tendría a quién enviar | Definida |
| `AVISOS_PROVEEDOR` | Avisos de rechazo al proveedor (monto, NIT, duplicados…) | Vacío: ninguno | Vacío |
| `ENVIAR_CONTRASENA_PROVEEDOR` | Correo de la contraseña al proveedor, como STOD | `false` | `false` |
| `CORREO_MOVER_GENERADOS` | Mueve en el buzón real los correos ya generados | `false` | `false` |
| `CORREO_MARCAR_LEIDOS` | Marca como leídos los correos en el buzón real | `false` | `false` |
| `CORREO_DESDE` | Desde cuándo se leen correos | `2026-11-05T08:12` | `PENDIENTE_FECHA_DE_SALIDA` |
| `STOD_GRABAR_CONTRASENAS` | Graba P1/P2 en STOD al pulsar Aceptar | `true` (STOD de pruebas) | `false` |
| `EMISION_AUTOMATICA` y `_MAX_POR_DIA` | Graba sola, sin Aceptar, la contraseña sin alertas | `true`, sin límite por día (STOD de pruebas) | `false`, sin límite |
| `STORAGE_PRODUCCION_ACTIVA` | Guarda los documentos en la carpeta de producción | `false` | `false` |

### 7.3 Mapa de conexiones

| Sistema | En pruebas (hoy) | En producción | Acceso | Qué toca |
|---|---|---|---|---|
| **Buzón de Tesorería** (OWA, `owa.canella.com.gt`) | **El buzón real** de Tesorería | El mismo (la plantilla no lo cambia). El buzón oficial de proveedores sigue pendiente | Lectura. Mover y marcar están apagados | Correos de los proveedores |
| **SMTP** (`srv-ex2010`, remitente `stod@`) | Bloqueado por `NOTIFICACIONES_MODO=log` | El mismo | Envío | Avisos y contraseñas al proveedor |
| **STOD** (`STOD_SAPBONE`) | **Pruebas:** SRV-DESAIT5, 128.1.200.70 | **Producción:** 128.1.200.180. El login del robot no existe allí (Login failed 18456) | Lectura y, en pruebas, escritura con 4 procedimientos | Ver 7.4 |
| **SAP Business One** (servidores vinculados según `CPRO_Empresa` de STOD) | **SAP de producción:** CANELLA en 128.1.200.167 `SBO_CANELLA`, el mismo que usa Expedientes. TALLER, SCR y VESA en 128.1.200.74; MAQUIPOS e INVERCA en 128.1.200.85 | El que diga `CPRO_Empresa` de STOD de producción (por confirmar que sea el mismo) | **Solo lectura:** `OPOR`, `POR1`, `OVPM`, `OPCH`, `PCH1`, `OCRD`, `OCTG`, `OUSR`, `OUDP` | OC, pagos, facturas, condiciones de pago y quién hizo la OC |
| **Formatos Crystal** (`.rpt`) | La carpeta de **STOD de producción** (servidor 128.1.200.180, sitio `STODNET`) | La misma | Solo lectura (copia el `.rpt` si cambió) | PDF oficial de la contraseña y reporte por gerente |
| **Carpeta de documentos** | Recurso `AUTOMATIZACION_CONTRASEÑAS` del 128.1.200.70 (y su temporal `_T`) | Unidad `F$\Contraseñas` del 128.1.200.171 (apagada) | Escritura | Facturas, OC y PDF de cada trámite |
| **AUTOMATE_CANELLA** (tablas `CONTRASENAS_*`) | 128.1.200.70, la base que comparten ORBIT y el prototipo | Servidor pendiente (`PENDIENTE_SERVIDOR_AUTOMATE_PRODUCCION`) | Lectura y escritura | Solicitudes, autorizadores, anulaciones… |
| **Microsoft Graph** | Código sin uso (hallazgo M2) | No aplica | — | — |
| **Módulo `contrasenas` de ORBIT** | STOD de pruebas (`CONTRASENAS_STOD_*`) y las tablas `CONTRASENAS_*` | Se decide al pasar a producción | Lectura; escribe en STOD de pruebas solo para cambiar autorizador y anular (autorizado el 02/12/2026), y P1/P2 al Aceptar únicamente con `CONTRASENAS_STOD_GRABAR=1` (autorizado el 02/12/2026 para STOD de pruebas; apagado, Aceptar deja la solicitud VALIDADA en simulación). Los PDF de Crystal (contraseña oficial y reporte por gerente) leen STOD de pruebas con los ayudantes de `CONTRASENAS_CRYSTAL_DIR`. El robot (spec 005) lee el buzón de Tesorería por OWA (`CONTRASENAS_OWA_*`, mover y marcar apagados), SAP por los servidores vinculados de STOD (solo SELECT) y escribe en `CONTRASENAS_CARPETA`; con `CONTRASENAS_EMISION_AUTOMATICA=1` crea contraseñas en STOD de pruebas. Correos hacia afuera: `CONTRASENAS_NOTIFICACIONES_MODO=log` | Gerente vigente, solicitudes, validación, rechazo (libera `CONTRASENAS_FACTURAS_BACKLOG`), PDF oficial, solicitudes nuevas del buzón, `CONTRASENAS_CORREOS_PROCESADOS` |

### 7.4 Qué graba el prototipo en STOD de pruebas

Leído del texto de cada procedimiento el 02/12/2026 (`OBJECT_DEFINITION`, sin ejecutarlos):

| Procedimiento | Escribe en | ¿Toca SAP u otra base? |
|---|---|---|
| `CPRO_InsertarContrasenasP1` | `CPRO_ContrasenasMaestro`, `CPRO_Parametros` y `CONT_Parametros` (numeración) | No |
| `CPRO_InsertarContrasenasP2` | `CPRO_ContrasenasDetalle` | No |
| `CPRO_AnularContrasenas` | `CPRO_ContrasenasMaestro` | No |
| `CPRO_CambiarAutorizador` | `CPRO_ContrasenasMaestro` | No |

Esas cuatro tablas **no tienen disparadores**. Las 224 contraseñas que generó el prototipo existen
solo en STOD de pruebas: no son compromisos de pago reales.

### 7.5 Lo que en «pruebas» ya es producción

1. **El buzón es el real de Tesorería.** Hoy solo se lee; encender `CORREO_MOVER_GENERADOS` o `CORREO_MARCAR_LEIDOS` cambia el buzón que usa la gente.
2. **SAP es el de producción.** Solo se lee, pero las consultas cargan el SAP real.
3. **Los formatos Crystal se leen del servidor de STOD de producción.**
4. **`NOTIFICACIONES_MODO` es lo único que impide que salgan correos reales.** En pruebas no hay dirección de desvío definida.

### 7.6 Lista para pasar a producción

Cada punto requiere la autorización del responsable. Nada de esto se hace dentro de la spec 001.

| # | Qué cambia | Quién |
|---|---|---|
| 1 | Login del robot en STOD de producción (128.1.200.180), con permiso solo de ejecución sobre los 4 procedimientos | TI/DBA |
| 2 | Conexión a STOD de producción y candado de grabación apuntando a producción | Desarrollo, con autorización |
| 3 | Confirmar que `CPRO_Empresa` de producción apunta a los mismos SAP | TI/DBA |
| 4 | Buzón oficial y `CORREO_DESDE` con la fecha de salida | TI y Tesorería |
| 5 | Correos al proveedor: `NOTIFICACIONES_MODO`, `AVISOS_PROVEEDOR`, `ENVIAR_CONTRASENA_PROVEEDOR` | Tesorería |
| 6 | Carpeta de producción: `STORAGE_PRODUCCION_ACTIVA` y permisos de la cuenta del servicio | TI |
| 7 | Servidor de AUTOMATE_CANELLA de producción y sus migraciones | TI/DBA |
| 8 | Cambios de los procedimientos del reporte por gerente en STOD de producción (`tools/stod_reporte_fecha_pago/` del prototipo) | DBA |
| 9 | Emisión automática en producción | Decisión de Tesorería |

### 7.7 Mapa de ORBIT: de pruebas a producción

Revisado el 03/12/2026 contra el código del módulo, `.env.example`, el `.env` de pruebas y el
`.env.produccion` del prototipo. Sin usuarios, contraseñas ni correos. Hoy todo lo que se escribe va a
pruebas; producción exige cambios de `.env` **y**, donde se indica, de código.

| Conexión | Variables de ORBIT | Pruebas (hoy) | Producción | Qué falta | Quién |
|---|---|---|---|---|---|
| **STOD (lectura)** | `CONTRASENAS_STOD_SERVIDOR`, `_BASE`, `_USUARIO`, `_CONTRASENA`, `_DRIVER`, `_TIMEOUT` | 128.1.200.70 · `STOD_SAPBONE` | 128.1.200.180 · `STOD_SAPBONE` | Login del robot en el .180 (hoy *Login failed 18456*): lectura y `EXECUTE` solo sobre los 4 procedimientos de 7.4 | TI/DBA |
| **STOD (escritura)** | `CONTRASENAS_STOD_GRABAR` | `1` | Por decidir | **Cambio de código preparado el 16/12/2026** (rama `feature/contrasenas-produccion`, sin subir): `stod_escritura.py` graba en 128.1.200.70 (`SRV-DESAIT5`) o en 128.1.200.180 (`SRV-STOD2022`), y en producción solo con `CONTRASENAS_STOD_GRABAR_DESDE`. Se sube con la orden del pase | Desarrollo, con autorización |
| **Usuario que firma en STOD** | `CONTRASENAS_STOD_USUARIO_ROBOT` | Vacío = `ROBOT_STOD` | El mismo u otro | Confirmar que exista en los usuarios de STOD de producción | TI/DBA y Tesorería |
| **PDF de Crystal** | `CONTRASENAS_CRYSTAL_DIR`, `CONTRASENAS_STOD_FORMATOS_DIR` | Ayudantes locales; formatos del .180 | Los mismos formatos del .180 | **Cambio de código preparado el 16/12/2026** (misma rama): `GenerarPdfContrasena.cs` y `GenerarReporteDiario.cs` aceptan `SRV-DESAIT5` y `SRV-STOD2022`. Se recompilan en el .70 el día del pase | Desarrollo, con autorización |
| **SAP Business One** | Ninguna: se lee por los servidores vinculados de STOD (`CPRO_Empresa`) | SAP de producción, solo lectura | El que diga `CPRO_Empresa` del .180 | Confirmar que apunte a los mismos SAP | TI/DBA |
| **Buzón** | `CONTRASENAS_OWA_SERVIDOR`, `_USUARIO`, `_CONTRASENA`, `_CORREO` | Buzón real de Tesorería, solo lectura | El oficial de proveedores (pendiente) o el mismo | Definir el buzón | TI y Tesorería |
| **Lectura del buzón** | `CONTRASENAS_CORREO_DESDE`, `_MOVER_GENERADOS`, `_CARPETA_GENERADOS`, `_CARPETA_RECHAZOS`, `_MARCAR_LEIDOS` | Desde 05/11/2026 08:12; mover y marcar apagados | Fecha de salida; mover y marcar por decidir | Fecha de salida y si se mueve o marca en el buzón | Tesorería |
| **Correos hacia afuera** | `CONTRASENAS_NOTIFICACIONES_MODO`, `_CORREO_PRUEBA`, `AVISOS_PROVEEDOR`, `ENVIAR_CONTRASENA_PROVEEDOR`, `AVISOS_MAX_POR_DIA` | Ausente = `log`; nada sale | `prueba` primero, luego `produccion` | Dirección de desvío (no existe en pruebas), qué avisos de los 12 se encienden y si se envía la contraseña | Tesorería |
| **SMTP** | `CONTRASENAS_CORREO_SMTP_SERVIDOR`, `_REMITENTE`, `_ENVIO_MEDIO`, `CONTRASENA_REMITENTE`, `_COPIAS_CANELLA`, `_COPIAS_OTRAS_EMPRESAS` | `srv-ex2010`, remitente de STOD (sin uso por `log`) | Los mismos | Permitir el envío desde el servidor de ORBIT y confirmar remitente y copias | TI y Tesorería |
| **Carpeta de documentos** | `CONTRASENAS_CARPETA` (en ORBIT no existe `STORAGE_PRODUCCION_ACTIVA`: se cambia la ruta) | En el .70 `E:\AUTOMATIZACION_CONTRASEÑAS`; en la PC `\\128.1.200.70\AUTOMATIZACION_CONTRASEÑAS` (la misma carpeta) | `E:\contabilidad\AUTOMATIZACION_CONTRASEÑAS` en el .70 (decisión del 13/12) | Ninguno. Cada solicitud guarda la ruta del equipo donde corrió el robot; si en otro equipo esa ruta no existe, el panel busca el mismo trámite (desde `Aceptadas\` o `Rechazadas\`) dentro del `CONTRASENAS_CARPETA` de ese equipo (`documentos.ubicar_carpeta`, 14/12/2026). Para ver desde la PC los documentos de producción, su `CONTRASENAS_CARPETA` debe apuntar a `\\128.1.200.70\AUTOMATIZACION_CONTRASEÑAS2` | — |
| **Emisión automática** | `CONTRASENAS_EMISION_AUTOMATICA`, `_MAX_POR_DIA` | `1`, sin límite por día (vacío o `0`) | El prototipo la dejaba apagada | Decidido: se enciende con el pase y sin límite (15/12/2026) | Tesorería |
| **Base de ORBIT** | `DATABASE_URL` (del hub, no del módulo) | `AUTOMATE_CANELLA` en el .70 | Servidor pendiente | Servidor, las migraciones del módulo y **qué datos pasan** (ver abajo) | TI/DBA |
| **Servidor y tareas** | Tareas `revisar_buzon` y `revisar_forma_pago` (§8.1); `CONTRASENAS_POPPLER_DIR`, `_OCR_CACHE` | La PC de desarrollo | ORBIT de producción (`main`) | Instalar Poppler, OCR y Crystal, crear las tareas y quitar las de pruebas: un solo lector del buzón | TI |

**Datos de pruebas en las tablas `CONTRASENAS_*`.** Las solicitudes, correos procesados y facturas en
`CONTRASENAS_FACTURAS_BACKLOG` de pruebas apuntan a contraseñas que solo existen en STOD de pruebas. Si
producción usara esas tablas, las facturas ya vistas en pruebas se rechazarían como duplicadas. Producción
arranca con las tablas vacías y solo se copia la configuración: `MAPEO_AUTORIZADOR`, `PROVEEDORES_CONFIG` y
`PROVEEDORES_TERCEROS`.

---

## 8. Robot en operación (pruebas)

Todo contra pruebas: STOD de pruebas (128.1.200.70, `STOD_SAPBONE`), carpeta del 70 y correos en
modo `log`. Antes de encender el robot en un equipo nuevo, confirmar esos tres valores en su `.env`.

### 8.1 Tareas programadas

| Tarea | Frecuencia | Qué hace |
|---|---|---|
| `revisar_buzon` | Cada minuto | Toma un trámite nuevo del buzón (OCR ~30 s por hoja escaneada) y, si corresponde, lo emite solo |
| `revisar_forma_pago` | Cada minuto, 30 s después de `revisar_buzon` (desde el 15/12/2026; antes cada 30 min y la mitad de las corridas se saltaban por coincidir con el buzón) | Vuelve a consultar en SAP la forma de pago de las solicitudes que la esperaban |

En el Programador de tareas, con la cuenta del servicio (ver [EJECUCIONES.md](EJECUCIONES.md)):

- Programa: `C:\ORBIT\.venv\Scripts\flask.exe`
- Argumentos: `--app wsgi tareas ejecutar contrasenas revisar_buzon --proceso robot-contrasenas`
  (y `... revisar_forma_pago --proceso robot-contrasenas`)
- Iniciar en: `C:\ORBIT`
- «Si la tarea ya se está ejecutando»: **No iniciar una instancia nueva**. Además, el hub admite una
  sola ejecución del módulo a la vez (código de salida 3 = omitida).

Un solo equipo lee el buzón: al pasar las tareas al 70 se quitan del equipo donde corrían. Aunque
coincidan dos, ninguno toma un correo que el otro ya reservó (`CONTRASENAS_CORREOS_PROCESADOS`).

### 8.2 Preparar el servidor de pruebas (70)

Lo trae el despliegue de `dev` (`scripts/actualizar.ps1`): el código, `requirements-contrasenas.txt`
(torch CPU, EasyOCR, exchangelib…) y las migraciones. Lo que se pone a mano, porque no se versiona:

1. `instance\contrasenas_crystal`: `GenerarPdfContrasena.exe` y `GenerarReporteDiario.exe`
   (`crystal_pdf\compilar.ps1 -Salida ...`) y los tres `.rpt`, con el runtime de Crystal Reports
   instalado en el servidor.
2. `instance\contrasenas_poppler` (binarios de Poppler) e `instance\contrasenas_ocr_cache`.
3. `.env` del servidor: las variables `CONTRASENAS_*` de `.env.example` con los valores de pruebas
   (STOD 70, `CONTRASENAS_CARPETA` del 70, buzón OWA, `CONTRASENAS_STOD_GRABAR=1`,
   `CONTRASENAS_EMISION_AUTOMATICA=1`, `CONTRASENAS_NOTIFICACIONES_MODO=log`) y las rutas de los
   puntos 1 y 2.
4. Permiso de la cuenta del servicio para leer y escribir en `\\128.1.200.70\AUTOMATIZACION_CONTRASEÑAS`.
5. Las dos tareas de 8.1 y quitarlas del equipo de desarrollo.

Prueba: una corrida a mano de `revisar_buzon` en el servidor termina en `exito` o `sin_cambios`.

### 8.3 Pruebas de las siete pestañas (03/12/2026)

- `tests/test_contrasenas_pestanas.py`: cada pestaña con parámetros malformados (fechas imposibles, números
  gigantes o negativos, inyecciones, textos de 3000 caracteres), formularios raros, ids inexistentes y STOD
  caído. Nunca un error 500 ni una escritura en STOD; cada nivel ve y abre solo sus pestañas.
- `tests/e2e/test_contrasenas_pestanas.py`: recorrido de las siete pestañas en el navegador, celular a 390 px,
  y los flujos de Control de correos, Reporte por gerente, Facturas de terceros, Autorizadores, Cambiar
  autorizador y Anular, con sus confirmaciones.

Lo que encontraron y se corrigió:
1. Cambiar autorizador y Anular enviaban a STOD ids negativos o fuera del rango `int`: con el STOD real el
   driver fallaba con un error 500. Ahora se rechazan en la pantalla.
2. Control de correos con un mes como `9999-12` daba error 500: fuera de 2000–2100 se muestra el mes actual.
3. El PDF de la contraseña y el reporte sin Crystal configurado respondían 500; ahora 503 con el mismo mensaje.
4. En el calendario de Control de correos, el lector de pantalla leía el día y su conteo pegados («102»);
   cada día tiene ahora un nombre claro («Día 10, 2 correos»).

### 8.4 Autorizadores: buscar y desplegar (04/12/2026)

En «Personas por gerente», cada gerente es una lista desplegable: al entrar se ven solo los gerentes, con
cuántas personas tienen, y al tocar uno se abren sus personas y las acciones (cambiar o quitar gerente). Un
buscador filtra por gerente o por persona, sin distinguir mayúsculas ni tildes, mientras se escribe, y despliega
los que coinciden. Sin JavaScript, el botón «Buscar» filtra en el servidor (`?buscar=`). Después de asignar,
editar, quitar una persona o cambiar de gerente, el gerente tocado queda abierto (`?abrir=`). Pruebas:
`test_buscar_filtra_por_gerente_o_persona_sin_tildes_y_despliega`, `test_tras_guardar_queda_desplegado_el_gerente_tocado`
y la e2e `test_autorizadores_buscar_gerente_y_desplegar_sus_personas`.

**Gerente de una lista (04/12/2026).** En «Empleados nuevos por asignar» y en cada persona de «Personas por gerente»,
el gerente se elige de una lista desplegable con todos los autorizadores activos de STOD agrupados por empresa: viene
puesto el sugerido por STOD (o el que ya tiene la persona) y se puede cambiar por cualquier otro. Un gerente que ya no
está activo se conserva y se marca «(no activo en STOD)». Sin respuesta de STOD vuelve el campo de texto.

**Mismo estándar en todo el módulo.** Todo lugar donde se elige un gerente usa esa lista desplegable (sin las sugerencias del navegador): Asignar, «Cambiar a otro gerente…» (el gerente actual aparece sin poder elegirse), cada persona, Empleados nuevos, Cambiar autorizador y la validación. Todas empiezan con «Elija el gerente…».

**Rechazar sin motivo (04/12/2026).** En «Validar», Rechazar es solo un botón con su confirmación: no pide motivo.
La solicitud queda con «Rechazada al validar.» y en su validación quedan quién y cuándo. Prueba:
`test_rechazar_sin_motivo_y_libera_solo_sus_facturas`.

**Excluidos: no son de Tesorería (07/12/2026).** «Rechazar: no es de Tesorería» (Empleados nuevos por asignar), además
de rechazar las solicitudes pendientes de la persona, la guarda en `CONTRASENAS_PERSONAS_EXCLUIDAS` (migración
`c6d4e2a8f913`). El robot rechaza solas las solicitudes nuevas de las OC que esa persona hizo: libera sus facturas
y no avisa al proveedor. Si el correo trae OC de otras personas, esas siguen normal, porque el robot ya separa por
gerente. El nombre se compara exacto, sin tildes ni mayúsculas: "Pedro Perez" no excluye a "Pedro Perez Lopez". La
pestaña «Excluidos» de Autorizadores las lista con quién y cuándo, y «Quitar» la devuelve al flujo normal; lo ya
rechazado no cambia. Pruebas: `test_robot_rechaza_las_solicitudes_nuevas_de_excluidos`,
`test_persona_excluida_compara_el_nombre_exacto` y `test_excluidos_se_ven_y_se_quitan`.

**Enviar al proveedor (07/12/2026).** STOD toma el correo del proveedor de su tabla «Mantenimiento de Proveedores»
(`CPRO_ContrasenasProveedores*`, procedimiento `CPRO_ObtenerCorreoProveedor`), no de SAP; ORBIT hace lo mismo. Si el
proveedor no está allí, desde el 17/12/2026 (Tesorería) la contraseña va a **quien mandó el correo** con la OC y la
factura: el proveedor o la persona de Canella que lo reenvió, que se la hace llegar. Sale igual que siempre (texto del
SP de STOD, PDF oficial y las mismas copias) y el envío queda con `destino: remitente` (`stod` si fue al correo de
STOD); el detalle lo dice debajo del resultado. Solo si el remitente tampoco es una dirección válida queda «Pendiente
de entrega». Como STOD, va con copia a `stod@` y al correo del usuario de STOD que creó la contraseña, salvo que sea
el usuario del robot (`CONTRASENAS_STOD_USUARIO_ROBOT`): en STOD de producción ROBOT_STOD tiene el correo de una
persona, que recibía copia de todas (Tesorería, 21/12/2026). En el detalle de una contraseña
GENERADA, la fila «Contraseña al proveedor» muestra el último envío y el botón «Enviar al proveedor» (o «Reenviar»
si ya salió), para quien opera: vuelve a leer los correos de STOD en ese momento y envía el mismo correo con el PDF
oficial de siempre, según `CONTRASENAS_NOTIFICACIONES_MODO`. Cada intento queda en `envios_proveedor` con
`origen: manual:<usuario>`. Pruebas: `test_enviar_al_proveedor_busca_el_correo_en_stod_al_pulsar`,
`test_sin_correo_en_stod_va_a_quien_mando_el_correo`, `test_sin_correo_en_stod_ni_remitente_valido_queda_pendiente_de_entrega`,
`test_enviar_al_proveedor_solo_con_la_contrasena_grabada` y `test_quien_supervisa_no_envia_al_proveedor`.

**Gerente por departamento (07/12/2026).** Para quien tiene varios gerentes en Autorizadores (Ingrid Velásquez,
Taller Yamaha, Isuzu), el robot elige el gerente por el nombre del gerente en la OC, por su unidad y, si nada de eso
decide, por el «Departamento:» impreso en la OC según `CONTRASENAS_GERENTE_POR_DEPARTAMENTO` (migración
`d8f1b3c5a702`, con TIENDAS HOME OFFICE → Jose Miguel Garcia - VENTAS RETAIL y CANON PERIFERICOS Y DJI → Jorge
Muralles - DIST. CANON). Tolera letras distintas (85 % de parecido, sin empates) y solo usa un gerente que sea de
esa persona. Si la OC queda dudosa, al aceptarla se aprende «departamento → gerente elegido» (no cambia lo ya
registrado). La pestaña «Departamentos» de Autorizadores los lista con su origen (registrado o aprendido) y permite
registrar, cambiar y quitar. Pruebas: `TestPersonaConVariosGerentes`, `test_aceptar_aprende_el_gerente_del_departamento`
y `test_departamentos_se_registran_cambian_y_quitan`.

**Misma persona escrita distinto en Autorizadores (14/12/2026).** Las filas de un empleado cuyo nombre solo cambia
en espacios o signos («RRHH-Licet Esquivel» y «RRHHLicet Esquivel») son la misma persona y suman sus gerentes. Antes
el robot veía una sola fila y emitía con ese gerente: #7587 (Tezo y Asociados) salió con Henri Ruiz - Auditoría y
Tesorería la hizo con Nicolle Martínez - Recursos Humanos. Ahora, si nada en la OC decide entre los dos, queda en
revisión. Para no confundir a otra persona («Ana Lopez» dentro de «Juana Lopez»), el nombre sin separadores se
compara completo, nunca como parte de un texto. Pruebas: `TestPersonaEscritaDistintoEnElPanel`.

**Rechazos por lectura revisados el 14/12/2026.** Tres errores de lectura rechazaban trámites que Tesorería sí grabó:
- *Factura con descuento al pie* (plantilla Megaprint: «Sub-total 1,054.93 Descuento 15.0% 158.26 TOTAL 896.67»):
  el subtotal queda en la misma línea que el TOTAL y se tomaba el mayor. Ahora, si la resta subtotal − descuento
  da el total, vale el total. Casos: Autocom #7580 (Q49.99) y Moto Importaciones Cofal #7585/#7604, rechazados por
  un sobremonto que no existía. Pruebas: `test_total_despues_del_descuento` y
  `test_factura_con_descuento_toma_el_total_y_no_el_subtotal`.
- *Hoja con texto de glifos ilegibles*: algunos PDF traen una capa de texto de caracteres de uso privado (U+F020…)
  sin una letra. Contaba como texto digital y no se leía con OCR. Así llegan las OC de Autoselect («23057684-chs.pdf»):
  sus 20 correos desde el 05/11 se rechazaron por «falta la Orden de Compra». Ahora esos caracteres se quitan
  antes de decidir si la hoja necesita OCR. Pruebas: `test_hoja_con_texto_de_glifos_ilegibles_se_lee_con_ocr` y
  `test_una_hoja_digital_con_algunos_glifos_sigue_siendo_digital`.
- *Expresiones de respaldo del total*: tenían caracteres de retroceso donde iba `\b` y no encontraban ningún total.
  Solo se usan si la regla del proveedor no trae las suyas (la DEFAULT sí las trae). Prueba:
  `test_regla_sin_expresion_de_total_usa_la_de_respaldo`.
