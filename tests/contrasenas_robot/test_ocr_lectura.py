"""Lectura de datos del texto de la OC y la factura (ocr_service): NIT, totales, serie, moneda y clasificación."""
from datetime import date
from types import SimpleNamespace

import pytest

from app.modulos.contrasenas.robot import ocr


class TestTotalEnLetras:
    def test_total_con_centavos(self):
        texto = "TOTAL EN LETRAS: CIENTO CINCUENTA Y CUATRO MIL OCHENTA QUETZALES CON 50/100"
        assert ocr._total_en_letras(texto) == 154080.50

    def test_total_exacto(self):
        assert ocr._total_en_letras("TOTAL EN LETRAS: DOS MIL QUETZALES EXACTOS") == 2000.0

    def test_millones(self):
        assert ocr._total_en_letras("TOTAL EN LETRAS: UN MILLON DOSCIENTOS MIL QUETZALES") == 1_200_000.0

    def test_centavos_en_palabras(self):
        """Perinola #5406: sin esto se leía 2,772.00 y no corregía el US$3,000.00 de la descripción."""
        texto = ("Inversión Directa en Medios US$3,000.00Unidades 2,772.90 2,772.90 TOTAL EN LETRAS: DOS MIL "
                 "SETECIENTOS SETENTA Y DOS QUETZALES CON NOVENTA CENTAVOSQ2,772.90")
        assert ocr._total_en_letras(texto) == 2772.90
        assert ocr._total_en_letras("TOTAL EN LETRAS: CIEN QUETZALES CON SETENTA Y CINCO CENTAVOS") == 100.75

    def test_sin_total_en_letras(self):
        assert ocr._total_en_letras("Factura sin montos escritos") is None

    @pytest.mark.parametrize("texto, total", [
        # Disatel, rechazada N.º 126 del 22/12/2026
        ("Valor en Letras: DIEZ MIL CUATROCIENTOS TREINTA 00/100 QUETZALES Tasa Referencia: 7.80 GTQ 10,430.00", 10430.0),
        ("VALOR EN LETRAS SEIS MIL OCHOCIENTOS SESENTA Y OCHO CON 88/00 6,868.88Q Régimen de impuestos", 6868.88),
        ("VALOR EN LETRAS MIL CIENTO NOVENTA Y SIETE EXACTOS 1,197.00Q Régimen de impuestos", 1197.0),
    ])
    def test_valor_en_letras(self, texto, total):
        assert ocr._total_en_letras(texto) == total


class TestNitEmisor:
    def test_coincide_con_guion_y_receptor_canella(self):
        texto = "Nit Emisor: 5596357-9  DISTRIBUIDORA  NIT Receptor: 32561-9 CANELLA, S.A."
        assert ocr._verificar_nit_emisor(texto, "5596357-9") == ("COINCIDE", "55963579")

    def test_otro_emisor(self):
        texto = "NIT Emisor: 1234567-8 NIT Receptor: 32561-9"
        assert ocr._verificar_nit_emisor(texto, "5596357-9") == ("NO_COINCIDE", "12345678")

    def test_solo_nit_del_certificador_sat_es_ilegible(self):
        texto = "Datos del certificador: SAT NIT: 16693949"
        assert ocr._verificar_nit_emisor(texto, "5596357-9") == ("ILEGIBLE", None)

    def test_nit_parecido_es_error_de_ocr_no_otro_proveedor(self):
        estado, leido = ocr._verificar_nit_emisor("NIT EMISOR: 55963578", "5596357-9")
        assert estado == "ILEGIBLE" and leido == "55963578"

    def test_nit_sin_etiqueta(self):
        assert ocr._verificar_nit_emisor("DISTRIBUIDORA EJEMPLO 5596357-9 Zona 4", "5596357-9")[0] == "COINCIDE"

    def test_etiqueta_mal_leida_por_el_ocr(self):
        texto = "Nlt Emlsor: 12345678 MARCELO NIT Receptor: 325619"
        assert ocr._verificar_nit_emisor(texto, "8332890-4") == ("NO_COINCIDE", "12345678")

    @pytest.mark.parametrize("nit_oc", ["", None, "NIT_DESCONOCIDO"])
    def test_sin_nit_de_la_oc(self, nit_oc):
        assert ocr._verificar_nit_emisor("NIT Emisor: 5596357-9", nit_oc) == ("ILEGIBLE", None)

    def test_etiqueta_nitdpi_y_nit_del_certificador(self):
        # Cofiño: el emisor viene como "NITDPI:" y el único "NIT:" es el del certificador MEGAPRINT
        texto = ("COFIÑO STAHL Y COMPAÑIA NITDPI:  33291-7 CANELLA, SOCIEDAD ANONIMA NITDPI: 32561-9 "
                 "Certificador: MEGAPRINT, S.A.  NIT: 5051023-1  CLIENTES A CRÉDITO")
        assert ocr._verificar_nit_emisor(texto, "33291-7") == ("COINCIDE", "332917")

    def test_nit_del_certificador_no_se_toma_como_emisor(self):
        texto = "Certificador: MEGAPRINT, S.A.  NIT: 5051023-1"
        assert ocr._verificar_nit_emisor(texto, "33291-7") == ("ILEGIBLE", None)

    def test_nit_del_certificador_en_la_linea_de_arriba(self):
        texto = "Certificador: DIGIFACT SERVICIOS, S.A.\nNIT: 7774558-1"
        assert ocr._verificar_nit_emisor(texto, "33291-7") == ("ILEGIBLE", None)

    # N.º 52 del 18/12/2026: OC de Josué Oropin (7664095-7) con factura de KRAS, S.A.; la etiqueta suelta
    # «CERTIFICADOR:» iba justo antes del título y del NIT del emisor: salía «no se pudo confirmar»
    KRAS = ("OCHO MIL QUINIENTOS QUETZALES EXACTOSNIT: NOMBRE: DIRECCION: IMPORTE EN LETRAS: Número de Autorización: "
            "CERTIFICADOR:Factura Electrónica NIT: 995390391659126540Serie:3A41A15E No.: INFILE, S.A. 12521337 "
            "KRAS, SOCIEDAD ANONIMA")

    def test_nit_del_emisor_despues_de_la_etiqueta_certificador_es_otro_emisor(self):
        estado, leido = ocr._verificar_nit_emisor(self.KRAS, "7664095-7")
        assert estado == "NO_COINCIDE" and leido.startswith("99539039")

    def test_eco_facturas_sigue_siendo_certificador(self):
        texto = "CERTIFICADOR ECO-FACTURAS NIT.: 64281167 www.ecofactura.com.gt"
        assert ocr._verificar_nit_emisor(texto, "10138821-7") == ("ILEGIBLE", None)

    def test_nit_del_emisor_pegado_al_numero_de_factura_coincide(self):
        assert ocr._verificar_nit_emisor(self.KRAS, "9953903-9") == ("COINCIDE", "99539039")


class TestSerieYMoneda:
    def test_serie_del_campo(self):
        assert ocr._serie_dte("Serie: 4B2C1D3E Número: 123456") == "4B2C1D3E"

    def test_serie_del_numero_de_autorizacion(self):
        texto = "Número de Autorización: 4b2c1d3e-1234-5678-9ABC-DEF012345678"
        assert ocr._serie_dte(texto) == "4B2C1D3E"

    def test_sin_serie(self):
        assert ocr._serie_dte("Factura 123") is None

    # Casos reales de la revisión del 26/11/2026 (aceptadas de 7 días: 21 series vacías o mal leídas)
    def test_letra_imposible_se_corrige_si_la_autorizacion_lo_confirma(self):
        # Perinola #5768: el escaneo lee "O" en lugar de 0 en las dos lecturas
        texto = "D4OC1139-2F26-4EA3-9A9F-8197CGDECC5O SERIE: D4OC1139 No. DTE: 791039651"
        assert ocr._leer_serie_dte(texto) == ("D40C1139", True)

    def test_letra_imposible_sin_confirmacion_no_se_corrige(self):
        # Cropa #5928: solo la etiqueta, con "O" y "G": no se inventa, se marca para revisión
        assert ocr._leer_serie_dte("SERIE: EFC7BOFG No. DTE: 3517402609") == ("EFC7BOFG", False)

    def test_serie_de_un_equipo_en_la_descripcion_no_es_la_serie_fel(self):
        # MG Rental 01/12/2026: "Serie:" quedó separada de su valor y la única "Serie: XXXXXXXX" es la del montacargas;
        # la autorización da el número de la factura (D2BB498F = 3535489423): manda la autorización
        texto = ("12521337FEF33721-D2BB-498F-A9FE-C5FCBB38AA96325619Serie:\nE-mail:NIT:FEF33721\n"
                 "Modelo: RD 5285S-30-400\nSerie: 1A296675\nID: RD22")
        assert ocr._leer_serie_dte(texto, "3535489423") == ("FEF33721", True)

    def test_etiqueta_con_i_pegada(self):
        # COMPRO #5721: el borde del recuadro sale como "ISERIE"
        texto = "Factura Cambiaría Electrónica COMPRO ISERIE: E8ABB617 COMPRO SOCIEDAD ANÓNIMA NUMERO: 48514358"
        assert ocr._leer_serie_dte(texto) == ("E8ABB617", True)

    def test_autorizacion_con_espacio_y_letra_mal_leida(self):
        # Natalia Fuentes #5681 (hoja escaneada): "ODCAF792-EDE3 48BF-..." y "Serie; ODCAF792"
        texto = "Nit Emisor: 75649616 ODCAF792-EDE3 48BF-B151-B6A242287037 GLOBARQ Serie; ODCAF792 Número de DTE"
        assert ocr._leer_serie_dte(texto) == ("0DCAF792", True)

    @pytest.mark.parametrize("texto, esperado", [
        # Dual Investments #5670: último bloque cortado por un salto de línea ("...3F126 C")
        ("AMATITLÁN, GUATEMALA A36FE4AD-45E7-4B43-AAAB-497F3C3F126 C NIT: 44029101A36FE4A D 1172785987SERIE NÚMERO",
         "A36FE4AD"),
        # Autocentro Gutiérrez #5940: pegado a la palabra anterior
        ("Numeraciòn interna32C9CDA0-D7A7-4CE9-B263-9EDFE268E162 Numero autorizaciòn:", "32C9CDA0"),
        # Accesorios Ilimitados #5744: pegado a la dirección ("ZONA 4")
        ("7A. AV. 8-65, ZONA 4B473437F-E691-462C-A5EB-B59D40E48286 CIENTO", "B473437F"),
    ])
    def test_autorizacion_pegada_a_otro_texto(self, texto, esperado):
        assert ocr._leer_serie_dte(texto) == (esperado, True)

    def test_numero_de_autorizacion_confirma_la_factura(self):
        # Perinola #5768: bloques 2 y 3 (2F264EA3) = 791039651, el número de la factura
        texto = "D40C1139-2F26-4EA3-9A9F-8197C6DECC50 SERIE: D40C1139 No. DTE: 791039651"
        assert ocr._leer_serie_dte(texto, "791039651") == ("D40C1139", True)

    def test_numero_de_autorizacion_mal_leido_no_es_confiable(self):
        # AYRE #5831 (escaneo): la etiqueta y la autorización coinciden, pero DBE3-4744 no da 3638773668
        # (sería D8E3-47A4): el escaneo confundió 8/B y A/4, así que la serie tampoco es segura
        texto = ("DE AUTORIZACION: AIRETEC 52DBEZF7-DBE3-4744-8816-FA4B96515589 BOULEVARD "
                 "SERIE: S2DBEZF7 NO. 3638773668")
        assert ocr._leer_serie_dte(texto, "3638773668") == ("52DBE2F7", False)

    @pytest.mark.parametrize("texto, numero, esperado", [
        # Autocentro Gutiérrez #5940: se tomó el número citado en la descripción, no el de la factura
        ("Nit:32C9CDA0 3618065641 No. factura:Serie: según factura No. 410207805, vendido al cliente "
         "Numeraciòn interna32C9CDA0-D7A7-4CE9-B263-9EDFE268E162 Numero autorizaciòn:", "410207805", 3618065641),
        # Llantas y Reencauches #5634: el "1" de "1ra. calle" quedó pegado al número
        ("Interno :48DB829B-FF6D-44BB-A861-D7692F6F7AB4Regimen FEL Serie:48DB829B - Número :42853510991ra. calle",
         "42853510991", 4285351099),
        # Coincide: no hay diferencia que reportar
        ("D40C1139-2F26-4EA3-9A9F-8197C6DECC50 SERIE: D40C1139 No. DTE: 791039651", "791039651", None),
        # Año antepuesto al número (#5625): coincide
        ("20262773303430Serie:EA306E5A QREA306E5A-A54D-4086-B005-E25ADD0D14BC", "20262773303430", None),
        # Sin Número de Autorización legible: no se puede comparar
        ("Serie: 4B2C1D3E Número: 123456789", "123456789", None),
    ])
    def test_numero_segun_autorizacion(self, texto, numero, esperado):
        assert ocr._numero_segun_autorizacion(texto, numero) == esperado

    def test_lecturas_distintas_no_es_confiable(self):
        texto = "Serie: 69550B75 Autorización: 69559875-1234-5678-9ABC-DEF012345678"
        assert ocr._leer_serie_dte(texto) == ("69550B75", False)

    def test_serie_valida_sola_es_confiable(self):
        assert ocr._leer_serie_dte("Serie: 4B2C1D3E Número: 123456") == ("4B2C1D3E", True)

    @pytest.mark.parametrize("texto, esperado", [
        ("Moneda: GTQ  Total 100.00", "Q"),
        ("Moneda: USD  Total 100.00", "$"),
        ("TOTAL EN LETRAS: MIL DOLARES EXACTOS", "$"),
        ("Cuenta Dólares No. 123-456  Total Q 1,000.00", "Q"),
        ("Total US$ 500.00 y US$ 20.00", "$"),
        ("Sin moneda", None),
    ])
    def test_moneda(self, texto, esperado):
        assert ocr._moneda_factura(texto) == esperado


class TestMontos:
    @pytest.mark.parametrize("texto, esperado", [
        ("2,036.80", 2036.80), ("799,83", 799.83), ("1.354,64", 1354.64), ("Q 15.00", 15.0), ("abc", None), ("", None),
    ])
    def test_a_numero(self, texto, esperado):
        assert ocr._a_numero(texto) == esperado

    def test_pie_de_oc(self):
        texto = "Sub Total Sin IVA GTQ 1,000.00  IVA 120.00  TOTAL GTQ 1,120.00"
        assert ocr._total_estructurado(texto) == (1120.0, 1120.0)

    def test_pie_de_oc_sin_total_etiquetado(self):
        assert ocr._total_estructurado("Sub Total GTQ 500.00 IVA 60.00") == (None, 560.0)

    def test_pie_de_oc_con_las_etiquetas_antes_de_los_montos(self):
        # Transexpress (rechazada N.º 66 del 18/12/2026): sin leer este pie se tomaba el valor CIF de una línea
        texto = ("IVA Sobre el valor CIF de Q207.98 según póliza OEA-6412931 Iva Pagado por cobrar 24.96 24.96 "
                 "Total de Articulos:3 Sub Total Sin IVA\nIVA\nTOTAL\n117.84\n11.14\n 128.98 Comentarios:CLU26/23892")
        assert ocr._total_estructurado(texto) == (128.98, 128.98)
        assert ocr._total_estructurado("Sub Total Sin IVA IVA TOTAL 8,325.89 999.11 9,325.00") == (9325.0, 9325.0)

    def test_pie_en_columnas_que_no_suma_no_se_usa(self):
        assert ocr._total_estructurado("Sub Total Sin IVA IVA TOTAL 117.84 11.14 207.98") == (None, None)

    def test_fila_totales_toma_el_mayor(self):
        assert ocr._total_fila_totales("Descuentos TOTALES: 0.00 0.00 2,000.00 Total en letras") == 2000.0

    def test_fila_totales_en_cero(self):
        assert ocr._total_fila_totales("TOTALES: 0.00 0.00") is None

    def test_sin_fila_totales(self):
        assert ocr._total_fila_totales("Total Q 2,000.00") is None

    # Roble Blanco (rechazada N.º 30 del 17/12/2026): la fila trae subtotal, descuento y total; el mayor es el
    # subtotal antes del descuento y la factura salía con un sobremonto igual al descuento
    ROBLE_BLANCO = ("DESCRIPCIÓN CANTIDAD PRECIO SUBTOTAL DESCUENTO VALOR EXENTO OTROS IMPUESTOS TOTAL (GTQ) "
                    "41000150 - CHOCOLATES 84 UN 15.00 1,260.00 126.00 1,134.00 13006118 - RON 20 UN 180.00 3,600.00 "
                    "398.00 3,202.00 TOTALES4,860.00 524.00 4,336.00 TOTAL EN GTQ: CUATRO MIL TRESCIENTOS TREINTA Y "
                    "SEIS CON 00/100 Certificador: GUATEFACTURAS")

    def test_fila_totales_con_columna_de_descuento_toma_el_total_despues_del_descuento(self):
        assert ocr._total_fila_totales(self.ROBLE_BLANCO) == 4336.0

    def test_fila_totales_sin_columna_de_descuento_sigue_tomando_el_mayor(self):
        # Total con IVA, IVA y base: la resta también da el último, pero sin descuento el total es el mayor
        assert ocr._total_fila_totales("IVA TOTALES: 1,120.00 120.00 1,000.00") == 1120.0

    def test_fila_totales_con_descuento_que_no_cuadra_sigue_tomando_el_mayor(self):
        assert ocr._total_fila_totales("DESCUENTO TOTALES: 4,860.00 500.00 4,336.00") == 4860.0

    def test_total_en_gtq_escrito_en_letras(self):
        assert ocr._total_en_letras(self.ROBLE_BLANCO) == 4336.0
        assert ocr._total_en_letras("TOTAL EN GTQ: 4,336.00 Certificador: GUATEFACTURAS") is None


class TestNitsExcluidos:
    @pytest.mark.parametrize("nit", ["32561-9", "325619", "32581-9", "3256", "6001020-7",
                                     "1669394-9"])   # SAT como certificador de la factura
    def test_excluidos(self, nit):
        assert ocr._es_nit_excluido(nit)

    @pytest.mark.parametrize("nit", ["5596357-9", "9383257-5", "325"])
    def test_no_excluidos(self, nit):
        assert not ocr._es_nit_excluido(nit)


class TestNumerosDeOcYFactura:
    @pytest.mark.parametrize("texto", [
        "Orden de compra número: 44021347 Código de Proveedor",
        "Orden de compra número: 44021347Código de Proveedor: P002301",   # caso #284: texto pegado
        "Orden de compra númerol.44021347",
    ])
    def test_numero_de_oc(self, texto):
        import re
        assert re.search(ocr.RE_NUMERO_OC, texto, re.IGNORECASE).group(1) == "44021347"

    def test_numero_de_oc_con_mas_digitos_no_se_corta(self):
        import re
        assert re.search(ocr.RE_NUMERO_OC, "Orden de compra número: 440213471", re.IGNORECASE) is None

    @pytest.mark.parametrize("texto, oc", [
        ("AulorizadorLaser 0rden de csmpra número: 260'1 3894 CaniidadGódigo", "26013894"),   # #5321 escaneada
        ("Orden de compra número: 2601.3894 Código", "26013894"),
        ("Autorizadorlaser Orden de compranúmero:44022000 Código", "44022000"),            # #5343 sin espacio
        ("AutorizadorLaser Orden de compra número:4402196'1 Cantidad", "44021961"),         # #5343
        ("Orden de compra número: 44021347 Código de Proveedor", "44021347"),
        ("usuarioa@canella com gt Orden ce compra número: 44022589 Código de Proveedor", "44022589"),   # #5734 "ce"
        ("Orden do compra número: 44022589", "44022589"),
        ("usuariob@canella com gt Orden ae compra número: 44021997 sódigo de Proveedor", "44021997"),
        ("Ana Perez Aulorizadorlaser Order de compra numero; 28000138 Código", "28000138"),
        ("Autorizadorlaser Orden de compra núnero: 44022512 Código de Proveedor", "44022512"),
        ("Orden de compra númcro: 36002334 Código de Provecdor", "36002334"),
    ])
    def test_numero_de_oc_con_ruido_del_ocr(self, texto, oc):
        assert ocr.numero_oc(texto) == oc

    @pytest.mark.parametrize("texto", [
        "Orden de compra número: 260'1 38945",         # 9 dígitos
        "Orden de compra número: 260'1 3894 5",        # un dígito más tras el separador
        "Orden de compra número: 2 6 0 1 3 8 9",       # solo 7 dígitos
        "Total: 260'1 3894",                           # sin la etiqueta de la OC
    ])
    def test_numero_de_oc_con_ruido_no_inventa(self, texto):
        assert ocr.numero_oc(texto) is None

    @pytest.mark.parametrize("autorizacion, numero", [
        ("860D06A0-007D-49D1-A65F-25B7E99B7968", "8210897"),      # caso #284: DTE de 7 dígitos
        ("E1E694B4-4063-49B4-A65F-25B7E99B7968", "1080248756"),
        ("FDBA8CF1-0103-45D2-BE7F-91EACO2DIGDD", "16991698"),     # Prolease: OCR lee mal el último bloque
    ])
    def test_numero_de_autorizacion_fel(self, autorizacion, numero):
        assert ocr._numero_de_autorizacion(f"No.: {numero} NÚMERO DE AUTORIZACIÓN {autorizacion} SERIE") == numero

    @pytest.mark.parametrize("autorizacion", [
        "860D06A0-007D-49D1-A65F-25B7E99B7968",
        "E1E694B4-4063-49B4-A65F-25B7E99B7968",
    ])
    def test_numero_de_autorizacion_no_escrito_no_se_usa(self, autorizacion):
        texto = f"NÚMERO DE AUTORIZACIÓN {autorizacion} SERIE"
        assert ocr._numero_de_autorizacion(texto) is None
        assert ocr._tiene_autorizacion_fel(texto)

    def test_nit_del_certificador_no_es_numero_de_factura(self):
        texto = "certificado por NIT: 77454820SERIE:7A9OFAA1 FECHA: 16/11/2026 NO.: 1556039309 NIT; 32561-9"
        assert ocr._es_numero_de_nit(texto, "77454820")
        assert not ocr._es_numero_de_nit(texto, "1556039309")

    def test_uuid_mal_leido_no_inventa_otro_numero(self):
        # #5343 Globustek: 64B9 se leyó 6489 -> daría 1686718818; la factura dice 1689864546
        texto = "NIT: 32561-9NO.r 1689864546 PRODUCTO UUID: 287D1A55-6489-4962-BBED-CA61613BABDD CERTIFICADOR"
        assert ocr._numero_de_autorizacion(texto) is None

    def test_sin_numero_de_autorizacion(self):
        assert ocr._numero_de_autorizacion("Factura 123") is None

    @pytest.mark.parametrize("autorizacion, numero", [
        ("3F4B3E06-2A90-43F2-B80B-A06A698B0ECF", "714097650"),
        ("76E9ECFF-68A2-43EC-8256-230CF45D8D45", "1755464684"),
    ])
    def test_numero_pegado_a_su_serie_que_empieza_con_digito(self, autorizacion, numero):
        # Accesorios Ilimitados (INFILE): el texto del PDF pega el número a la serie ("7140976503F4B3E06") y la
        # etiqueta "No.:" queda vacía; la primera regla toma la patente ("NO. 81299")
        serie = autorizacion[:8]
        texto = (f"ZONA 4{autorizacion} CUATRO MIL QUETZALES Fecha Certificación:2026-12-04T10:12:10-06:00 "
                 f"{numero}{serie} 325619NIT: 40029352 No.:Serie: PATENTE DE COMERCIO NO. 81299-487.79")
        assert ocr._numero_de_autorizacion(texto) == numero

    def test_numero_pegado_a_otra_serie_no_se_acepta(self):
        texto = "ZONA 43F4B3E06-2A90-43F2-B80B-A06A698B0ECF 7140976503F4B3E07 No.:Serie:"
        assert ocr._numero_de_autorizacion(texto) is None

    def test_primer_bloque_mal_leido_con_el_numero_escrito(self):
        # #5342 Novex escaneada: "1B5B9639" se leyó "1B8589639"; el número sí está escrito en la factura
        texto = "N? 1810581149 No. Autorización: 1B8589639-6BEB-469D-911F-AC27CC818D6E EMISOR"
        assert ocr._numero_de_autorizacion(texto) == "1810581149"

    def test_primer_bloque_mal_leido_sin_el_numero_escrito_no_se_usa(self):
        assert ocr._numero_de_autorizacion("No. Autorización: 1B8589639-6BEB-469D-911F-AC27CC818D6E") is None

    def test_numero_de_factura_con_igual_en_lugar_de_dos_puntos(self):
        import re
        texto = "FACTURA Serie: FDBA8CFI No.= 16991698 NIT. 85741191 ... Arrendamiento No. 202859 Renta No. 8/12"
        assert re.search(ocr.RE_FACTURA_NO_OCR, texto, re.IGNORECASE).group(1) == "16991698"
        assert re.search(ocr.RE_FACTURA_NO_OCR, "Arrendamiento No. 202859", re.IGNORECASE) is None
        assert re.search(ocr.RE_FACTURA_NO_OCR, "Orden de Compra No: 32001948", re.IGNORECASE) is None

    def test_numero_de_factura_con_comillas_en_lugar_de_dos_puntos(self):
        # SILSA, rechazada N.º 127 del 22/12/2026: la hoja se descartó por no tener número y faltaron Q5,656.00
        import re
        texto = 'SILSA Factura Electrónica Serie: CC4B1D87 SILSA AVENIDA A 9-67 No." 2925283377 GUATEMALA'
        assert re.search(ocr.RE_FACTURA_NO_OCR, texto, re.IGNORECASE).group(1) == "2925283377"


class TestOcQueNombraSuFactura:
    # Tropigas: varias OC con el mismo total; cada OC trae en sus comentarios la serie (y a veces el número) de su factura
    TEXTOS = {"26013899": "Orden de compra número: 26013899 TOTAL GTQ 411.00 Comentarios:4EDC85AC-3110159251",
              "26013900": "Orden de compra número: 26013900 TOTAL GTQ 411.00 Comentarios:D747DF51",
              "26013902": "Orden de compra número: 26013902 TOTAL GTQ 411.00 Comentarios:43605733"}

    @pytest.mark.parametrize("numero, serie, ocs", [
        ("3110159251", "4EDC85AC", ["26013899"]),   # por número y serie
        ("2256816015", "D747DF51", ["26013900"]),   # solo por la serie
        ("2978236171", "43605733", ["26013902"]),   # serie toda en dígitos
        ("999999999", "ABCDEF12", []),               # ninguna OC la menciona
        (None, None, []),
    ])
    def test_ocs_que_nombran_la_factura(self, numero, serie, ocs):
        assert ocr._ocs_que_nombran_factura(self.TEXTOS, numero, serie) == ocs

    def test_serie_con_espacios_del_texto_del_pdf(self):
        # Polaris: el texto extraído de la OC parte la serie ("FAC AC 48DBAD-180242607", "DEB 3426D- 1183205828")
        textos = {"16000657": "Comentarios:Servicio - Sample Information Form FAC AC 48DBAD-180242607",
                  "16000660": "Comentarios:Servicio - Vacuum Pump FAC DEB 3426D- 1183205828"}
        assert ocr._ocs_que_nombran_factura(textos, "32610151003", "AC48DBAD") == ["16000657"]
        assert ocr._ocs_que_nombran_factura(textos, None, "DEB3426D") == ["16000660"]

    def test_no_coincide_dentro_de_otro_numero(self):
        assert ocr._ocs_que_nombran_factura({"1": "Ref 143605733 y X43605733"}, None, "43605733") == []


class TestCacheOcr:
    def test_la_misma_pagina_no_se_vuelve_a_leer(self, monkeypatch):
        import numpy as np
        llamadas = []
        lector = SimpleNamespace(readtext=lambda img, detail=1: llamadas.append(1) or [(None, "FACTURA 123", 0.9)])
        monkeypatch.setattr(ocr, "reader", lector)
        pagina = np.zeros((20, 10, 3), dtype=np.uint8)
        assert ocr._ocr_de_imagen(pagina) == ("FACTURA 123", 0.9)
        assert ocr._ocr_de_imagen(pagina.copy()) == ("FACTURA 123", 0.9)
        assert len(llamadas) == 1
        ocr._ocr_de_imagen(np.ones((20, 10, 3), dtype=np.uint8))   # otra imagen sí se lee
        assert len(llamadas) == 2


class TestNitProveedorDeOc:
    def test_bloque_del_proveedor(self):
        texto = "Canella, S.A. NIT: 32561-9 PBX: 2338-5900 Código de Proveedor: P005843 Nombre: EJEMPLO NIT: 5596357-9"
        assert ocr._nit_proveedor_de_oc(texto) == "5596357-9"

    def test_punto_y_coma_y_nit_de_canella_mal_leido(self):
        # Caso #252: el OCR leyó "NIT;" en el bloque del proveedor y 32581-8 (dos dígitos cambiados) en el encabezado
        texto = ("Canella, S.A. 7 Avenida 8-05 Zana 4 NIT: 32581-8 PBX; 2338-5900 "
                 "código de Proveedor; POO7199 Nombre:MARCELO ARDON BOLAÑOS NIT; 8332890-4 Direccion:33' CALLE")
        assert ocr._nit_proveedor_de_oc(texto) == "8332890-4"

    def test_guion_leido_como_espacio(self):
        assert ocr._nit_proveedor_de_oc("Código de Proveedor: P1 Nombre: X NIT: 949026 4 Direccion") == "9490264"

    def test_espacio_antes_del_guion(self):
        # #7201: la OC digital trae "NIT: 11009303 -8"; se tomaba 11009303 y STOD no encontraba al proveedor
        texto = "Código de Proveedor : P006261 NIT: 11009303 -8Nombre :INVERSIONES LEMORA, SOCIEDAD ANÓNIMA"
        assert ocr._nit_proveedor_de_oc(texto) == "11009303-8"
        assert ocr._nit_proveedor_de_oc("Código de Proveedor: P1 NIT: 11009303 - 8 Nombre") == "11009303-8"

    def test_solo_nit_de_canella(self):
        assert ocr._nit_proveedor_de_oc("Canella, S.A. NIT: 32561-9 PBX") is None


class TestClasificarPagina:
    @pytest.mark.parametrize("texto, tipo", [
        ("FACTURA ELECTRÓNICA  Serie ABC Número 1", "FAC"),
        ("DOCUMENTO TRIBUTARIO ELECTRÓNICO Número de Autorización", "FAC"),
        ("CANELLA, S.A. Orden de compra número 42017333", "OC"),
        ("ORDEN DE COMPRA 42017333", "OC"),
        ("Detalle ... OC realizada por: COMPRAS - LAURA", "OC"),
        ("PEDIDO No. 55  Orden de Compra: NO", "UNKNOWN"),
        ("", "UNKNOWN"),
    ])
    def test_clasificacion(self, texto, tipo):
        assert ocr._classify_page(texto) == tipo

    def test_factura_que_menciona_una_oc_sigue_siendo_factura(self):
        assert ocr._classify_page("FACTURA ELECTRONICA ... ORDEN DE COMPRA 42017333") == "FAC"


class TestFacturaEmitidaPorCanella:
    """Lanforita, 17/12/2026 (#7824): el distribuidor cobra comisiones y adjunta como respaldo la factura de venta del
    vehículo que Canella le emitió al cliente. El robot la tomaba como factura por pagar (Q1,013,700 de sobremonto)."""
    VENTA = ("DOCUMENTO TRIBUTARIO ELECTRÓNICO FACTURA Transacción: 2954861 IH - 1237 ISUZU HUEHUETENANGO - Tels.: "
             "Canella, S.A. Nit.: 32561-9 GUATEMALA : 31/01/2026 13:55 NOMBRE CLIENTE: PEREZ,LOPEZ,,JUAN VENDEDOR : "
             "ISUZU - VENTAS Forma de Pago: Credito Serie: 5718BEA0 Número: 2152615503 No. Autorización: "
             "5718BEA0-804E-4E4F-A15E-1ED3FF353237 Camión Nuevo Marca Isuzu 219,900.00 Total: Q219,900.00")
    # La misma factura escaneada, como la lee el OCR
    VENTA_ESCANEADA = ("DOCUMENTO TRIBUTARIO ELECTRONICO Transacoon 2950601 CCcH 90125 CANella Serie: 5549CZACTRFO: "
                       "578961661 No Autorzscion: 5549C.368-2282-408F-B025-IEDJFF3JODC2 CANELLA S.A Tøls : 23185900 "
                       "Canela SA Nil: 32561-0 GUATEMALA 27/01/2020 16,J2 Oporador: cosucan MONURE LLENIL PEREZ JUAN")
    COMISION = ("Canella S.A. 3256197a. Avenida 8-65 zona 4, Guatemala DISTRIBUIDOR DE PRUEBA Nombre cliente: Dirección: "
                "Fecha: 14/12/2,026 Nit: EF0B956C 105138553No. factura: Serie: Documento Tributario Electronico "
                "FACTURANit: 2169134 IMPORTADORA DE PRUEBA Codigo cantidad concepto Unitario Total 10,995.00 1.00 "
                "COMISION POR VENTA DE CAMION NUEVO 10,995.00 Numero autorización: EF0B956C-0644-4979-9202-D8DD72CFD6BC")

    @pytest.mark.parametrize("texto", [VENTA, VENTA_ESCANEADA])
    def test_la_factura_que_emite_canella_es_respaldo(self, texto):
        assert ocr._classify_page(texto) == "RESPALDO"

    @pytest.mark.parametrize("texto", [
        COMISION,
        # Canella como compradora, con el nombre y el NIT juntos (formato de CCG)
        "FACTURA Serie: 1A2B3C4D Número: 123456789 Nombre: Canella, S.A. Nit: 325619 Dirección: 7 Avenida 8-65 Zona 4",
        # Proveedor que imprime su propio número de transacción
        ("DOCUMENTO TRIBUTARIO ELECTRÓNICO NIT CLIENTE: C000287 TRANSACCION: 1465444 FACTURA RAZON SOCIAL: CANELLA "
         "SOCIEDAD ANONIMA NIT: 325619"),
    ])
    def test_la_factura_de_un_proveedor_a_canella_sigue_siendo_factura(self, texto):
        assert ocr._classify_page(texto) == "FAC"

    def test_no_se_cobra_ni_aunque_no_venga_otra_factura(self, bd, monkeypatch):
        paginas = {"OC.pdf": [TestCuidareFacturaConOtraOculta.OC], "VENTA.pdf": [self.VENTA]}
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        m = ocr.extract_metadata_from_documents(["C:/t/OC.pdf", "C:/t/VENTA.pdf"])
        assert m["FacturasIndividuales"] == [] and not m.get("FacturasSinNumero")
        assert [p["tipo"] for ps in m["PaginasPorOC"].values() for p in ps] == ["OC", "UNK"]

    def test_junto_a_la_factura_del_proveedor_solo_se_cobra_la_del_proveedor(self, bd, monkeypatch):
        paginas = {"OC.pdf": [TestCuidareFacturaConOtraOculta.OC], "FAC.pdf": [TestCuidareFacturaConOtraOculta.FACTURA],
                   "VENTA.pdf": [self.VENTA, self.VENTA_ESCANEADA]}
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        m = ocr.extract_metadata_from_documents(["C:/t/OC.pdf", "C:/t/FAC.pdf", "C:/t/VENTA.pdf"])
        assert [f["referencia"] for f in m["FacturasIndividuales"]] == ["2615232144"]


class TestGerenteDePersona:
    MAPEO = [SimpleNamespace(persona="Laura Gomar", gerente="JUAN PEREZ - COMPRAS"),
             SimpleNamespace(persona="Melisa Rubio", gerente="ANA LOPEZ - REPUESTOS"),
             SimpleNamespace(persona="Ana", gerente="OTRO - UNIDAD")]

    def test_nombre_exacto_sin_acentos_ni_mayusculas(self):
        texto = "OC realizada por: COMPRAS - LAURA GÓMAR"
        assert ocr.gerente_de_persona(texto, "", self.MAPEO) == "JUAN PEREZ - COMPRAS"

    def test_nombre_aproximado(self):
        assert ocr.gerente_de_persona("sin coincidencia", "REPUESTOS - Melissa Rubio", self.MAPEO) == "ANA LOPEZ - REPUESTOS"

    def test_un_solo_nombre_no_se_aproxima(self):
        assert ocr.gerente_de_persona("sin coincidencia", "Anna Torres", self.MAPEO) is None

    def test_persona_no_registrada(self):
        assert ocr.gerente_de_persona("OC realizada por: PEDRO SOLIS", "PEDRO SOLIS", self.MAPEO) is None


class TestPersonaConVariosGerentes:
    """Excel de Tesorería: una persona puede tener dos gerentes (Ingrid Velasquez: Dist. Canon y Ventas Retail)."""
    MAPEO = [SimpleNamespace(persona="Ingrid Velasquez", gerente="Jorge Muralles - DIST. CANON"),
             SimpleNamespace(persona="Ingrid Velasquez", gerente="Jose Miguel Garcia - VENTAS RETAIL"),
             SimpleNamespace(persona="Laura Gomar", gerente="JUAN PEREZ - COMPRAS")]

    def test_devuelve_todos_sus_gerentes(self):
        assert ocr.gerentes_de_persona("OC realizada por: VENTAS - Ingrid Velasquez", "VENTAS - Ingrid Velasquez",
                                       self.MAPEO) == ["Jorge Muralles - DIST. CANON", "Jose Miguel Garcia - VENTAS RETAIL"]

    def test_elige_por_el_nombre_del_gerente_en_la_oc(self):
        texto = "OC realizada por: Ingrid Velasquez ... Comentarios: AUTORIZA: JOSÉ MIGUEL GARCÍA"
        assert ocr.elegir_gerente(ocr.gerentes_de_persona(texto, "Ingrid Velasquez", self.MAPEO), texto) == \
            ("Jose Miguel Garcia - VENTAS RETAIL", False)

    def test_elige_por_el_departamento_de_la_oc(self):
        texto = "Departamento: DIST. CANON OC realizada por: Ingrid Velasquez"
        assert ocr.gerente_de_persona(texto, "Ingrid Velasquez", self.MAPEO) == "Jorge Muralles - DIST. CANON"

    def test_sin_pista_queda_dudoso(self):
        texto = "OC realizada por: Ingrid Velasquez"
        assert ocr.elegir_gerente(ocr.gerentes_de_persona(texto, "Ingrid Velasquez", self.MAPEO), texto) == \
            ("Jorge Muralles - DIST. CANON", True)

    DEPARTAMENTOS = [SimpleNamespace(departamento="TIENDAS HOME OFFICE", gerente="Jose Miguel Garcia - VENTAS RETAIL"),
                     SimpleNamespace(departamento="CANON PERIFERICOS Y DJI", gerente="Jorge Muralles - DIST. CANON"),
                     SimpleNamespace(departamento="TALLER YAMAHA", gerente="OTRO GERENTE - TALLER")]

    @pytest.mark.parametrize("departamento, gerente", [
        ("TIENDAS HOME OFFICE", "Jose Miguel Garcia - VENTAS RETAIL"),
        ("CANON PERIFERICOS Y DJI", "Jorge Muralles - DIST. CANON"),
        ("TIENDAS HOME OFICE", "Jose Miguel Garcia - VENTAS RETAIL"),          # una letra de menos
        ("CAN0N PERIFERCOS Y DJl", "Jorge Muralles - DIST. CANON"),            # letras mal leídas
        ("tiendas home office", "Jose Miguel Garcia - VENTAS RETAIL"),
    ])
    def test_elige_por_la_tabla_de_departamentos(self, departamento, gerente):
        texto = (f"Fecha:12/1/2026 Hora:10:45:35 Numero de Identificacion:1107- Departamento: {departamento} "
                 "OC realizada por: CANON - DIS - Ingrid Velasquez")
        gerentes = ocr.gerentes_de_persona(texto, "CANON - DIS - Ingrid Velasquez", self.MAPEO)
        assert ocr.elegir_gerente(gerentes, texto, self.DEPARTAMENTOS) == (gerente, False)

    def test_departamento_desconocido_o_de_otro_gerente_queda_dudoso(self):
        for departamento in ("BODEGA CENTRAL", "TALLER YAMAHA"):   # el de TALLER no es gerente de Ingrid
            texto = f"Departamento: {departamento} OC realizada por: Ingrid Velasquez"
            gerentes = ocr.gerentes_de_persona(texto, "Ingrid Velasquez", self.MAPEO)
            assert ocr.elegir_gerente(gerentes, texto, self.DEPARTAMENTOS)[1] is True

    def test_lee_el_departamento_de_la_oc(self):
        from app.modulos.contrasenas import reglas
        assert reglas.departamento_de_oc("Numero de Identificacion:1105- Departamento: CANON PERIFERICOS Y DJI "
                                         "OC realizada por: CANON - DIS") == "CANON PERIFERICOS Y DJI"
        assert reglas.departamento_de_oc("Departamento : YAMAHA DISTRIBUIDORES ZONA 4 OC realizada por : X") ==             "YAMAHA DISTRIBUIDORES ZONA 4"
        assert reglas.departamento_de_oc("sin ese campo") is None

    def test_un_solo_gerente_no_es_dudoso(self):
        assert ocr.elegir_gerente(["JUAN PEREZ - COMPRAS"], "") == ("JUAN PEREZ - COMPRAS", False)

    def test_prefiere_a_quien_realizo_la_oc(self):
        # "Laura Gomar" aparece en el texto (p. ej. como solicitante), pero la OC la realizó Ingrid
        texto = "OC realizada por: Ingrid Velasquez SOLICITA: LAURA GOMAR Departamento: DIST. CANON"
        assert ocr.gerente_de_persona(texto, "Ingrid Velasquez", self.MAPEO) == "Jorge Muralles - DIST. CANON"


class TestPersonaEscritaDistintoEnElPanel:
    """#7587 (Tezo y Asociados, OC 37001413): el panel tenía a «RRHH-Licet Esquivel» con Auditoría y a «RRHHLicet
    Esquivel» con Recursos Humanos. Al no verse como la misma persona el robot emitió con un solo gerente, y
    Tesorería usó el otro."""
    MAPEO = [SimpleNamespace(persona="RRHH-Licet Esquivel", gerente="HENRI DAVID RUIZ AMBELIS - AUDITORIA"),
             SimpleNamespace(persona="RRHHLicet Esquivel", gerente="NICOLLE MARTINEZ DE DARDON - RECURSOS HUMANOS"),
             SimpleNamespace(persona="Laura Gomar", gerente="JUAN PEREZ - COMPRAS")]
    AMBOS = ["HENRI DAVID RUIZ AMBELIS - AUDITORIA", "NICOLLE MARTINEZ DE DARDON - RECURSOS HUMANOS"]

    @pytest.mark.parametrize("realizada_por", ["RRHH-Licet Esquivel", "RRHHLicet Esquivel", "RRHH - Licet Esquivel"])
    def test_son_la_misma_persona_con_sus_dos_gerentes(self, realizada_por):
        assert ocr.gerentes_de_persona(realizada_por, realizada_por, self.MAPEO) == self.AMBOS

    def test_sin_pista_en_la_oc_queda_en_revision(self):
        texto = "OC realizada por: RRHH-Licet Esquivel Solicitada por Lilian Díaz Autorizada por Nicolle Ardón."
        assert ocr.elegir_gerente(ocr.gerentes_de_persona(texto, "RRHH-Licet Esquivel", self.MAPEO), texto)[1] is True

    def test_panel_con_una_sola_forma_de_escribirla(self):
        mapeo = [SimpleNamespace(persona="RRHH-Licet Esquivel", gerente="HENRI DAVID RUIZ AMBELIS - AUDITORIA")]
        assert ocr.gerentes_de_persona("RRHHLicet Esquivel", "RRHHLicet Esquivel", mapeo) == \
            ["HENRI DAVID RUIZ AMBELIS - AUDITORIA"]

    @pytest.mark.parametrize("persona_panel, realizada_por", [
        ("Ana Lopez", "Juana Lopez"),          # juntar letras no debe volver a nadie parte de otro nombre
        ("Licet Esquivel", "RRHHLicet Esquivel"),
    ])
    def test_no_confunde_a_otra_persona(self, persona_panel, realizada_por):
        mapeo = [SimpleNamespace(persona=persona_panel, gerente="OTRO - UNIDAD")]
        assert ocr.gerentes_de_persona("sin coincidencia", realizada_por, mapeo) == []


class TestNumeroPegado:
    """El número de la factura escrito pegado a otro dato: se confirma con su Número de Autorización FEL."""

    @pytest.mark.parametrize("texto, numero", [
        # #5346: pegado al NIT del emisor; la descripción cita otra factura
        ("6F6893B3-FEDD-43E5-A1E6-950AF0E7761F NIT: 78809954275913701Serie:6F6893B3 FACTURA NO. 2604876034", "4275913701"),
        # #9: pegado a la hora de certificación
        ("2026-08-19T15:20:16-06:00367415071Serie:E09D3162 E09D3162-15E6-4F1F-ADAE-F325F9FC519D", "367415071"),
        # #1319: pegado a la fecha
        ("SERIE: 11713653 NÚMERO: 175035549212/11/2026 Autorización: 11713653-6854-4E24-97F6-66166802CE9C", "1750355492"),
        # #5347: año delante del número y autorización pegada a una palabra
        ("16 NOVIEMBRE 20263431485355Serie:3124C02F desde tu celular3124C02F-CC88-4FAB-9709-0BF400694DDB", "3431485355"),
    ])
    def test_numero_segun_autorizacion(self, texto, numero):
        assert ocr._numero_de_autorizacion(texto) == numero

    def test_numero_corto_pegado_no_se_acepta(self):
        # Menos de 8 dígitos: pegado a otros dígitos puede ser casualidad
        assert ocr._escrito_en("123458210897", "8210897") is False
        assert ocr._escrito_en("No. 8210897 ", "8210897") is True

    def test_autorizacion_mal_leida_no_inventa_numero(self):
        # Globustek #5343: un bloque mal leído da otro número que no está escrito en la factura
        assert ocr._numero_de_autorizacion("No. 1689864546 Autorización: 0A1B2C3D-6489-4E62-8B11-123456789ABC") is None

    def test_serie_pegada_al_numero(self):
        texto = "20263431485355Serie:3124C02F ... celular3124C02F-CC88-4FAB-9709-0BF400694DDB ... Serie 1A417246"
        assert ocr._leer_serie_dte(texto, "3431485355") == ("3124C02F", True)


class TestSegundaLecturaFel:
    def test_se_relee_si_el_numero_no_se_confirma(self):
        # EEGSA #6007: la autorización leída (41B9 como 4189) no da el número escrito
        texto = "Factura FEL Serie:98B2C4C9 No.3397403065 Autorización:98B2C4C9-CA80-4189-8854-ECED7588B3D3"
        assert ocr._necesita_relectura(texto)

    def test_no_se_relee_si_todo_cuadra(self):
        texto = "Factura FEL Serie:9BB2C4C9 No.3397403065 Autorización:9BB2C4C9-CA80-41B9-8854-ECED7588B3D3"
        assert not ocr._necesita_relectura(texto)

    def test_no_se_relee_una_pagina_sin_fel(self):
        assert not ocr._necesita_relectura("Orden de compra número: 44021677 Autorizado. TOTAL 16,000.00")

    def test_la_segunda_lectura_confirma_la_serie(self):
        original = "Serie:98B2C4C9 No.3397403065 Autorización:98B2C4C9-CA80-4189-8854-ECED7588B3D3"
        relectura = "Serie 9BB2C4C9 No.3397403065 Autorizacion 9BB2C4C9-CA80 41B9-8854-ECED7588B303"
        assert ocr._leer_serie_dte(f"{original} {relectura}", "3397403065") == ("9BB2C4C9", True)


class TestParejasOcFacturaIntercaladas:
    """Accesorios Ilimitados manda un solo PDF con las parejas OC, factura, OC, factura… y sus facturas no nombran
    la OC. Varias OC tienen el mismo total, así que tampoco se pueden unir por monto: manda el orden de las hojas."""
    PAREJAS = [("44021927", "4,500.00", "3F4B3E06-2A90-43F2-B80B-A06A698B0ECF", "714097650"),
               ("44022249", "2,200.00", "1AB66907-EA69-4C2D-A498-75D8925E8D56", "3932769325"),
               ("44022335", "4,500.00", "B43A9F60-71F6-416F-A0B3-B6EB607BA28D", "1911964015")]

    @staticmethod
    def _oc(oc, total):
        return (f"Canella, S.A. Orden de compra número: {oc} Código de Proveedor: P000007 NIT: 4002935-2 "
                f"Nombre: ACCESORIOS ILIMITADOS SA TOTAL GTQ {total}")

    @staticmethod
    def _factura(autorizacion, numero, total):
        return (f"DATOS DEL COMPRADOR Factura Cambiaria Documento Tributario Electrónico CANELLA, S.A. ZONA 4{autorizacion} "
                f"Fecha Certificación:2026-12-04T10:12:10-06:00 {numero}{autorizacion[:8]} 325619NIT: 40029352 No.:Serie: "
                f"TOTAL: Q. {total} FEL PATENTE DE COMERCIO NO. 81299-487.79")

    def test_cada_factura_va_con_la_oc_de_la_hoja_anterior(self, bd, monkeypatch):
        hojas = []
        for oc, total, autorizacion, numero in self.PAREJAS:
            hojas += [self._oc(oc, total), self._factura(autorizacion, numero, total)]
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: hojas)
        metadata = ocr.extract_metadata_from_documents(["C:/t/FACTURAS 04-12.pdf"])
        asignadas = {f["referencia"]: f["orden_compra"] for f in metadata["FacturasIndividuales"]}
        assert asignadas == {numero: oc for oc, _, _, numero in self.PAREJAS}

    def test_sin_parejas_completas_no_se_usa_el_orden(self, bd, monkeypatch):
        # Dos OC y una sola factura: el orden de las hojas no prueba nada y ambas OC tienen el mismo total
        oc1, _, aut1, num1 = self.PAREJAS[0]
        oc3 = self.PAREJAS[2][0]
        hojas = [self._oc(oc3, "4,500.00"), self._oc(oc1, "4,500.00"), self._factura(aut1, num1, "4,500.00")]
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: hojas)
        metadata = ocr.extract_metadata_from_documents(["C:/t/FACTURAS.pdf"])
        assert [f["vinculo"] for f in metadata["FacturasIndividuales"]] == ["global"]

    def test_si_el_pdf_empieza_con_factura_va_con_la_oc_vecina_de_su_monto(self, bd, monkeypatch):
        # Claro, rechazada N.º 124 del 22/12/2026: factura, OC, factura, OC… y cada factura quedaba con la OC de la
        # factura anterior
        hojas = []
        for oc, total, autorizacion, numero in self.PAREJAS:
            hojas += [self._factura(autorizacion, numero, total), self._oc(oc, total)]
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: hojas)
        metadata = ocr.extract_metadata_from_documents(["C:/t/OC-44021927 y 2 más.pdf"])
        asignadas = {f["referencia"]: f["orden_compra"] for f in metadata["FacturasIndividuales"]}
        assert asignadas == {numero: oc for oc, _, _, numero in self.PAREJAS}

    def test_si_las_oc_vecinas_tienen_el_mismo_total_manda_el_orden_del_pdf(self, bd, monkeypatch):
        hojas = []
        for oc, _, autorizacion, numero in self.PAREJAS:
            hojas += [self._factura(autorizacion, numero, "4,500.00"), self._oc(oc, "4,500.00")]
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: hojas)
        metadata = ocr.extract_metadata_from_documents(["C:/t/OC-44021927 y 2 más.pdf"])
        asignadas = {f["referencia"]: f["orden_compra"] for f in metadata["FacturasIndividuales"]}
        assert asignadas == {numero: oc for oc, _, _, numero in self.PAREJAS}


class TestRechazosPorLectura:
    """Rechazos del 03 y 04/12/2026 que venían con OC y factura y se debían a la lectura, no al documento."""

    def test_oc_de_canella_con_la_factura_en_comentarios_es_oc(self):
        # #7024: la OC copia en Comentarios la serie y el número de DTE; se clasificaba como factura y el trámite
        # quedaba sin OC ("No se pudo leer el TOTAL de la Orden de Compra")
        texto = ("Canella, S.A. Numero de Identificacion: 1154 - Departamento : RECURSOS HUMANOS OC realizada por : "
                 "RRHH - Orden de compra número : 37001401 Código de Proveedor : P000675 Sub Total Sin IVA IVA TOTAL "
                 "96,387.94 11,566.55 107,954.49 Comentarios: Serie:C9EDB8A1 Número de DTE: 3193914581")
        assert ocr._classify_page(texto) == "OC"

    def test_numero_pegado_a_la_fecha_y_a_su_serie(self):
        # #7080 (INFILE escaneada): "2026-12-03" + "1955087753" + serie "0C4FDC2A"
        texto = ("Fecha Emisión:Serie: No.: 325619 CANELLA, S.A. 2026-12-0319550877530C4FDC2ACAEXSA Nit:79811825 "
                 "Número de Autorización.TIPO DE CAMBIO: 0C4FDC2A-7488-4589-9830-2ABFF56B20DEDIECISEIS MIL")
        assert ocr._numero_de_autorizacion(texto) == "1955087753"

    # El Ébano (INFILE), 14/12/2026: «No.» seguido del número y de su serie, que empieza con dígitos
    FACTURA_EBANO = ("SEGURIDAD Y VIGILANCIA EL EBANO S.A. NIT: 1430599 FEL DOCUMENTO TRIBUTARIO ELECTRÓNICO FACTURA "
                     "CAMBIARIA Serie: No.3031780333408B1841 FECHA DE EMISIÓN: 14-12-2026 CANELLA SOCIEDAD ANONIMA "
                     "42 Uni SE-8001 EVENTOS ESPECIALES Q 450.00 Q 18,900.00 TOTALTOTAL Q 18,900.00 CERTIFICADOR: "
                     "INFILE, S.A. 14-12-2026, 10:04:45Autorización: Fecha Certificación:"
                     "408B1841-B4B5-4BED-97F2-AE9756E46789")

    # Regla DEFAULT de CONTRASENAS_PROVEEDORES_CONFIG (pruebas, 14/12/2026): la del «No.» es la que tomó 3031780333408
    REGLAS_DEFAULT = {"factura_regex": [
        r"(?<!compra\s)(?<!\w)N[A-Za-z/\\\\]{0,6}(?:M)?ERO(?:[\s]*(?:DE\s+DTE))?[\s:]*([0-9]{5,20})",
        r"(?:Factura\s+)?N[uú]mero\s+de\s+Factura[\s:]*([0-9]{5,20})",
        r"\b([0-9]{8,15})(?:SERIE|N.?MERO)",
        r"(?:Factura\s+Electr.?nica|Factura\s+No\.?|Factura\s*#|No\.\s*(?!\s*\d{1,3}\s*/)|N[oº]\.\s*)[\s:]*([0-9]{5,20})",
        r"\bN.?MERO(?:[\s]*(?:DE\s+DTE))?[\s:]*([0-9]{5,20})"]}

    def test_numero_pegado_al_inicio_numerico_de_su_serie(self, bd, monkeypatch):
        import json
        from app.modulos.contrasenas.models import ReglaProveedor
        bd.session.add(ReglaProveedor(nit_proveedor="DEFAULT", nombre_proveedor="Regla Estandar",
                                      reglas_json=json.dumps(self.REGLAS_DEFAULT)))
        bd.session.commit()
        oc = "Canella, S.A. Orden de compra número: 34015654 Código de Proveedor: P000001 TOTAL GTQ 18,900.00"
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: [oc, self.FACTURA_EBANO])
        metadata = ocr.extract_metadata_from_documents(["C:/t/FACTURA.pdf"])
        assert [f["referencia"] for f in metadata["FacturasIndividuales"]] == ["3031780333"]

    # Megaprint (Moto Importaciones Cofal, #7585, 14/12/2026): subtotal, descuento del 15 % y total en una línea
    FACTURA_COFAL = ("FACTURA D628824B 1303267017 08/Dic/2,026 10:13:26MOTO IMPORTACIONES COFAL, SOCIEDAD ANONIMA "
                     "NITDPI: 6446815-1 CANELLA, SOCIEDAD ANONIMA NITDPI : 32561-9 CANTIDAD CODIGO DESCRIPCION PRECIO "
                     "UNIT. TOTAL 10.00 UN16542H33000H000 GEH TAPADERA FILTRO DE ACEITE 15.0% 19.00 190.00 "
                     "*OCHOCIENTOS NOVENTA Y SEIS CON 67/100 QUETZALES* Observaciones: SOLICITADO POR HECTOR OC "
                     "43004384 Cajero (a): Marlon Castrillo37AF 00347138Sub-total 1,054.93 Descuento 15.0% 158.26 "
                     "TOTAL 896.67 Certificador: MEGAPRINT, S.A. NIT: 5051023-1 Número de Autorización: "
                     "D628824B-4DAE-46C9-ABA9-2D2E5C7D9488")
    # La misma plantilla escaneada (Autocom, #7580): el OCR mete «Observaciones» entre el descuento y el total
    PIE_AUTOCOM_OCR = ("DEPOSITO AUXILIAR DE RADIADOR 25.09 66.66 66.66 \"CxñRWÑT7VÑUEVE CON99/1@0 QUETZALES? "
                       "Sub-total 66.66 Descuento 16.67 Observaciones: FREZI TOTAL 49.99 00023465")

    @pytest.mark.parametrize("texto, total", [
        (FACTURA_COFAL, 896.67),
        (PIE_AUTOCOM_OCR, 49.99),
        ("Sub-total 1,805.89 Descuento 15.0% 270.62 TOTAL 1,535.27", 1535.27),
        ("Sub-total 1,054.93 Descuento 15.0% 158.26 TOTAL 1,054.93", None),   # la resta no da el total
        ("Sub Total Sin IVA GTQ 4,136.79 IVA 496.41 TOTAL GTQ 4,633.20", None),   # sin descuento
    ])
    def test_total_despues_del_descuento(self, texto, total):
        assert ocr._total_con_descuento(texto) == total

    # Las reglas de total de la DEFAULT de pruebas (14/12/2026)
    REGLAS_TOTAL = {"total_regex": r"(?<!SUB-)(?<!SUB)(?<!SUB )\bTOTAL(?:ES)?\b",
                    "total_valor_regex": r"(?<![0-9.,])([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})\b"}

    def _leer_factura(self, bd, monkeypatch, reglas, oc, factura):
        import json
        from app.modulos.contrasenas.models import ReglaProveedor
        bd.session.add(ReglaProveedor(nit_proveedor="DEFAULT", nombre_proveedor="Regla Estandar",
                                      reglas_json=json.dumps(reglas)))
        bd.session.commit()
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: [oc, factura])
        metadata = ocr.extract_metadata_from_documents(["C:/t/FACTURA.pdf"])
        return [(f["referencia"], f["total"]) for f in metadata["FacturasIndividuales"]]

    def test_factura_con_descuento_toma_el_total_y_no_el_subtotal(self, bd, monkeypatch):
        oc = "Canella, S.A. Orden de compra número: 43004384 Código de Proveedor: P000001 TOTAL GTQ 896.67"
        assert self._leer_factura(bd, monkeypatch, {**self.REGLAS_DEFAULT, **self.REGLAS_TOTAL}, oc,
                                  self.FACTURA_COFAL) == [("1303267017", "896.67")]

    def test_regla_sin_expresion_de_total_usa_la_de_respaldo(self, bd, monkeypatch):
        # La de respaldo tenía caracteres de retroceso en lugar de \b y no encontraba ningún total
        oc = "Canella, S.A. Orden de compra número: 34015654 Código de Proveedor: P000001 TOTAL GTQ 18,900.00"
        factura = self.FACTURA_EBANO.replace("TOTALTOTAL", "TOTAL")
        assert self._leer_factura(bd, monkeypatch, self.REGLAS_DEFAULT, oc, factura) == [("3031780333", "18,900.00")]

    @pytest.mark.parametrize("leido, numero, esperado", [
        ("3031780333408", "3031780333", True),     # número + «408» de su serie 408B1841
        ("3031780333", "3031780333", False),       # ya es el mismo
        ("3031780333999", "3031780333", False),    # lo pegado no es el inicio de su serie
        ("9931780333408", "3031780333", False),    # no empieza con el número FEL
    ])
    def test_solo_se_quita_el_inicio_de_su_propia_serie(self, leido, numero, esperado):
        assert ocr._pegado_a_su_serie(self.FACTURA_EBANO, leido, numero) is esperado

    def test_texto_con_letras_espaciadas(self):
        # #7059 (DIGIFACT): el PDF trae cada carácter separado por un espacio
        espaciado = " ".join("UUID:7A401F7A-78F0-487F-A76A-8151C65F9BED") + " " + " ".join("SERIE:7A401F7A") + " " \
            + " ".join("NÚMERO:2029013119") + " " + " ".join("FECHA:01-12-2026")
        texto = ocr._juntar_letras_espaciadas("FACTURA ELECTRONICA " + espaciado + " TOTAL EN LETRAS: TRES MIL")
        assert "NÚMERO:2029013119" in texto and "7A401F7A-78F0-487F-A76A-8151C65F9BED" in texto
        assert ocr._numero_de_autorizacion(texto) == "2029013119"
        assert texto.startswith("FACTURA ELECTRONICA ") and texto.endswith(" TOTAL EN LETRAS: TRES MIL")

    def test_palabras_cortas_no_se_juntan(self):
        assert ocr._juntar_letras_espaciadas("Q 1 Y 2 A B") == "Q 1 Y 2 A B"

    @pytest.mark.parametrize("texto, total", [
        ("Total en Letras DOCE MIL SETECIENTOS TRECE QUETZALES 68/100 QUETZALES", 12713.68),   # #6986, sin "CON"
        ("CIUDAD DIECIOCHO MIL TRESCIENTOS NOVENTA Y DOS QUETZALES CON 23 Referencia administrativa", 18392.23),  # #7021
    ])
    def test_centavos_del_total_en_letras(self, texto, total):
        assert ocr._total_en_letras(texto) == total

    def test_total_de_la_oc_pegado_al_iva(self):
        # #7062: "IVA TOTAL GTQ 3,196.00342.43" (TOTAL 3,196.00 e IVA 342.43 pegados) se leía 319,600,342.43
        texto = "Sub Total Sin IVA GTQ 2,853.57 IVA TOTAL GTQ 3,196.00342.43 Autorizado."
        assert ocr._total_estructurado(texto) == (3196.0, 3196.0)
        # Con el subtotal mal leído se reconoce por el IVA del 12 %
        assert ocr._total_estructurado('Sub Total Sin IVA GTQ 2,853"57 IVA TOTAL GTQ 3,196.00342.43') == (3196.0, 3196.0)


class TestGuionesUnicode:
    """#7185 (Intcomex): la autorización FEL viene con guiones suaves (U+00AD) y no se reconocía."""

    TEXTO = ("FACTURA CAMBIARIA Serie: DEB2E32A No.: 3833282817 Fecha Certificación: 04/12/2026 "
             "No. Autorización: DEB2E32A\u00adE47B\u00ad4101\u00ad99A1\u00adB0985822BC64 FEL Documento Tributario")

    def test_la_autorizacion_con_guiones_suaves_da_el_numero(self):
        assert ocr._numero_de_autorizacion(ocr._guiones_normales(self.TEXTO)) == "3833282817"

    def test_sin_normalizar_no_se_reconocia(self):
        assert ocr._numero_de_autorizacion(self.TEXTO) is None

    def test_el_guion_suave_dentro_de_una_palabra_se_quita(self):
        assert ocr._guiones_normales("Certi\u00adficación Autoriza\u00adción") == "Certificación Autorización"

    def test_otros_guiones_unicode_pasan_a_guion(self):
        texto = "No. Autorización: DEB2E32A\u2010E47B\u20134101\u201499A1\u2212B0985822BC64 No. 3833282817"
        assert ocr._numero_de_autorizacion(ocr._guiones_normales(texto)) == "3833282817"


class TestAutorizacionPartidaConEspacio:
    """#7391 (Rosmo/DINSA): el texto del PDF parte la autorización FEL con un espacio dentro de un bloque y la
    factura quedaba sin serie y con «FEL no legible». Textos tal como salen del PDF."""

    CASOS = [
        ("BE1A006A-6E95-45D0-BA 11-D28DE5EEDC7 D NIT: 44029101BE1A006A 1855276496SERIE", "BE1A006A", "1855276496"),
        ("A8671ADC-10CD-4682-BEAB-65 FA9239486 0 NIT: 44029101A8671ADC 281888386SERIE", "A8671ADC", "281888386"),
        ("54E8E7D7-2E 11-4F6C-AE22-CAB8C3F8202 1 NIT: 4402910154E8E7D7 772886380SERIE", "54E8E7D7", "772886380"),
    ]

    @pytest.mark.parametrize("texto, serie, numero", CASOS)
    def test_se_junta_y_da_serie_y_numero(self, texto, serie, numero):
        assert not ocr._numero_verificado_fel(texto, numero)
        junto = ocr._juntar_autorizacion_partida(texto)
        assert ocr._numero_verificado_fel(junto, numero)
        assert ocr._leer_serie_dte(junto, numero) == (serie, True)

    def test_el_ultimo_caracter_en_la_linea_siguiente_se_junta(self):
        texto = "3D0C58D4-EDEA-42B8-A1CD-19E1A87A750 B NIT: 440291013D0C58D4"
        assert ocr._juntar_autorizacion_partida(texto).startswith("3D0C58D4-EDEA-42B8-A1CD-19E1A87A750B NIT")

    def test_texto_que_no_es_autorizacion_no_cambia(self):
        texto = "Fecha 2026-12-09 SERIE A 1 NIT: 4402910-1 TOTAL Q 19,051.00 ABCD 1234"
        assert ocr._juntar_autorizacion_partida(texto) == texto

    def test_el_numero_sigue_exigiendo_estar_escrito(self):
        junto = ocr._juntar_autorizacion_partida("BE1A006A-6E95-45D0-BA 11-D28DE5EEDC7 D NIT: 1111111111SERIE")
        assert not ocr._numero_verificado_fel(junto, "1111111111")


class TestCuidareFacturaConOtraOculta:
    """#7201: la OC trae "NIT: 11009303 -8" y el PDF de la factura (CUIDARE, certificada por MEGAPRINT) trae en su
    texto otra factura de 2021. Se leía NIT 11009303, la factura vieja y el NIT del certificador como emisor."""
    OC = ("Canella, S.A. NIT: 32561-9 PBX: 2338-5900 OC realizada por : COMPRAS YAMAHA - Nicolle Orden de compra "
          "número : 42017731 Código de Proveedor : P006261 NIT: 11009303 -8Nombre :INVERSIONES LEMORA, SOCIEDAD "
          "ANÓNIMA Sub Total Sin IVA IVA TOTAL 10,000.00 1,200.00 11,200.00 Comentarios: SERVICIO DE AMBULANCIA "
          "//FAC. 2615232144 Autorizado.")
    FACTURA = ("Fecha : TOTAL: Serie: No.: CERTIFICADOR TOTAL EN LETRAS : NIT: Nombre: NIT: Servicio de Enfermería "
               "1.00 400.00 0.00 400.00 42.86 INV 09175B22F4 3732228655 CF Paciente CUATROCIENTOS QUETZALES CON "
               "00/100Q.400.00 175B22F4-DE75-4A2F-88F6-F122C9551258 MEGAPRINT, S.A. NIT: 50510231Inversiones Lemora "
               "S.A. No. AUTORIZACIÓN: 29/09/2021 Sujeto a retención definitiva ISR110093038 Traslado de Ambulancia "
               "1.00 11,200.00 0.00 11,200.00 1,200.00 INV 12AE4A7DC8 2615232144 325619 CANELLA, S.A. ONCE MIL "
               "DOSCIENTOS QUETZALES CON 00/100Q.11,200.00 AE4A7DC8-9BE1-4690-8CF1-308274313192 MEGAPRINT, S.A. "
               "NIT: 50510231INVERSIONES LEMORA, SOCIEDAD ANONIMA No. AUTORIZACIÓN: 03/12/2026 Sujeto a pagos "
               "trimestrales ISR110093038FACTURA")

    def test_todas_las_autorizaciones_confirmadas_de_la_hoja(self):
        assert ocr._numeros_de_autorizacion(self.FACTURA) == ["3732228655", "2615232144"]

    def test_megaprint_no_es_el_emisor(self):
        assert ocr._verificar_nit_emisor(self.FACTURA, "11009303-8") == ("COINCIDE", "110093038")

    def test_se_toma_la_factura_que_nombra_la_oc(self, bd, monkeypatch):
        paginas = {"OC.pdf": [self.OC], "FAC.pdf": [self.FACTURA]}
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        m = ocr.extract_metadata_from_documents(["C:/t/OC.pdf", "C:/t/FAC.pdf"])
        f = m["FacturasIndividuales"][0]
        assert m["NIT"] == "11009303-8"
        assert (f["referencia"], f["serie"], f["nit_emisor"]) == ("2615232144", "AE4A7DC8", "COINCIDE")
        # La vieja se descartó con una razón clara: ya no cuenta como «2 facturas FEL» (solo se informa)
        assert f["documentos_fel"] == 1 and f["fel_descartadas"] == [
            {"numero": "3732228655", "fecha": "2021-09-29", "razon": "la OC nombra otra factura"}]

    def test_sin_que_la_oc_la_nombre_se_toma_la_certificada_mas_reciente(self, bd, monkeypatch):
        oc = self.OC.replace("//FAC. 2615232144 ", "")
        paginas = {"OC.pdf": [oc], "FAC.pdf": [self.FACTURA]}
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        f = ocr.extract_metadata_from_documents(["C:/t/OC.pdf", "C:/t/FAC.pdf"])["FacturasIndividuales"][0]
        assert (f["referencia"], f["serie"]) == ("2615232144", "AE4A7DC8")
        assert f["documentos_fel"] == 1 and f["fel_descartadas"][0]["razon"] == "certificada mucho antes"

    def test_fechas_de_cada_autorizacion(self):
        from datetime import date
        assert ocr._fechas_de_autorizaciones(self.FACTURA) == {"3732228655": date(2021, 9, 29),
                                                                "2615232144": date(2026, 12, 3)}

    def test_dos_facturas_de_fechas_cercanas_no_se_tocan(self):
        texto = (self.FACTURA.replace("29/09/2021", "01/12/2026"))
        assert ocr._fel_vigente_por_fecha(texto, ["3732228655", "2615232144"]) is None

    def test_sin_fecha_en_alguna_no_se_elige(self):
        texto = self.FACTURA.replace("29/09/2021", "")
        assert ocr._fel_vigente_por_fecha(texto, ["3732228655", "2615232144"]) is None


class TestConfusionesDelEscaneoEnLaAutorizacion:
    """El escaneo confunde caracteres que sí son hexadecimales (B↔8, D↔0): la autorización leída da otro número.
    Casos reales del 07/12/2026: #7239, #7137, #7167, #6007 y #6015."""

    @pytest.mark.parametrize("autorizacion, numero", [
        ("O6FEIOFE-BBD7-43FB-89E1-5D48082757C2", "3101115387"),   # #7239: B8D7 leído BBD7
        ("1A2B3C4D-8006-4F60-89E1-5D48082757C2", "2366000992"),   # #7137: 8D06 leído 8006
        ("1A2B3C4D-8389-4922-89E1-5D48082757C2", "2209958178"),   # #7167: 83B9 leído 8389
        ("1A2B3C4D-CA80-4189-89E1-5D48082757C2", "3397403065"),   # #6007: 41B9 leído 4189
    ])
    def test_cuadra_al_corregir_la_confusion(self, autorizacion, numero):
        texto = f"FACTURA No. {numero} Autorización: {autorizacion}"
        assert ocr._numero_verificado_fel(texto, numero) is True
        assert ocr._numero_segun_autorizacion(texto, numero) is None

    def test_un_numero_realmente_distinto_sigue_alertando(self):
        texto = "FACTURA No. 3101115388 Autorización: O6FEIOFE-BBD7-43FB-89E1-5D48082757C2"
        assert ocr._numero_verificado_fel(texto, "3101115388") is False
        assert ocr._numero_segun_autorizacion(texto, "3101115388") == 3151447035


class TestPdfQuePopplerNoAbre:
    """10/12/2026, correo de Compro: Poppler dio "Unable to get page count" en 16 de 20 PDF (después abrían bien) y
    el correo pasó con 4 facturas de 16. Se reintenta, se dibuja con pdfium y, si nada funciona, no se procesa a medias."""

    @staticmethod
    def _pdf_en_blanco(tmp_path):
        from pypdf import PdfWriter
        escritor = PdfWriter()
        escritor.add_blank_page(width=612, height=792)
        ruta = tmp_path / "136074.pdf"
        with open(ruta, "wb") as f:
            escritor.write(f)
        return str(ruta)

    def _poppler_falla(self, monkeypatch, veces):
        llamadas = []

        def poppler(pdf_path, **kwargs):
            llamadas.append(pdf_path)
            if len(llamadas) <= veces:
                raise RuntimeError("Unable to get page count.")
            return ["imagen de poppler"]
        monkeypatch.setattr(ocr, "_convertir_con_poppler", poppler)
        monkeypatch.setattr("time.sleep", lambda s: None)
        return llamadas

    def test_un_fallo_pasajero_se_reintenta(self, monkeypatch, tmp_path):
        llamadas = self._poppler_falla(monkeypatch, 1)
        assert ocr.convert_from_path(self._pdf_en_blanco(tmp_path), dpi=200) == ["imagen de poppler"]
        assert len(llamadas) == 2

    def test_si_poppler_sigue_fallando_dibuja_con_pdfium(self, monkeypatch, tmp_path):
        self._poppler_falla(monkeypatch, 99)
        imagenes = ocr.convert_from_path(self._pdf_en_blanco(tmp_path), dpi=100, first_page=1, last_page=1,
                                         poppler_path=None)
        assert len(imagenes) == 1 and imagenes[0].mode == "RGB" and imagenes[0].size[0] > 100

    def test_si_nada_lo_abre_el_correo_no_se_procesa_a_medias(self, monkeypatch, tmp_path):
        self._poppler_falla(monkeypatch, 99)
        monkeypatch.setattr(ocr, "_convertir_con_pdfium", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("roto")))
        monkeypatch.setattr(ocr, "reader", SimpleNamespace(readtext=lambda *a, **k: []))
        with pytest.raises(ocr.PdfNoLeido):
            ocr._extract_pages_from_pdf(self._pdf_en_blanco(tmp_path), [])

    def test_hoja_con_texto_de_glifos_ilegibles_se_lee_con_ocr(self, monkeypatch, tmp_path):
        # Autoselect (#7590, 14/12/2026): la OC trae una capa de texto de 2,100 caracteres de uso privado
        # (U+F020…), sin una sola letra. Contaba como texto digital, no se leía con OCR y la OC no aparecía.
        import PyPDF2
        glifos = "".join(chr(0xF020 + i % 60) for i in range(2100))
        monkeypatch.setattr(PyPDF2, "PdfReader", lambda ruta: SimpleNamespace(
            pages=[SimpleNamespace(extract_text=lambda: glifos)]))
        monkeypatch.setattr(ocr, "convert_from_path", lambda *a, **k: [[[0]]])
        monkeypatch.setattr(ocr, "reader", SimpleNamespace())   # en CI no está EasyOCR: sin esto no se usa el OCR
        leido ="Canella, S.A. Orden de compra número: 44022723 Código de Proveedor: P000089 TOTAL GTQ 4,633.20"
        monkeypatch.setattr(ocr, "_ocr_de_imagen", lambda imagen: (leido, 0.9))
        monkeypatch.setattr(ocr, "_necesita_relectura", lambda texto: False)
        assert ocr._extract_pages_from_pdf(str(tmp_path / "23057684-chs.pdf"), []) == [leido]

    def test_hoja_con_texto_de_signos_sin_palabras_se_lee_con_ocr(self, monkeypatch, tmp_path):
        # Trans Express (rechazada N.º 174, 30/12/2026): la fuente de la factura da cada glifo como un signo común
        # («!"#$ %%" &'()*%+,»). Más de 100 caracteres y ninguna palabra: contaba como texto digital y la factura no
        # aparecía («Faltan documentos base: Factura»).
        import PyPDF2
        signos = '!"#$#$ %%" &\'()*%+,+"+- +-%% ++- .-%% /)*%+,+"" .+ ) 01 0/2 00334 )5"+65 -780) "%9+9+%+6%)6). ' * 6
        monkeypatch.setattr(PyPDF2, "PdfReader", lambda ruta: SimpleNamespace(
            pages=[SimpleNamespace(extract_text=lambda: signos)]))
        monkeypatch.setattr(ocr, "convert_from_path", lambda *a, **k: [[[0]]])
        monkeypatch.setattr(ocr, "reader", SimpleNamespace())
        leido = ("Factura Cambiaria FEL Documento Tributario Electrónico Serie: E2F9D407 Número de DTE: 845695560 "
                 "TELEFACSIMIL, SOCIEDAD ANÓNIMA NIT:432564-8 TOTAL CANCELAR Q.7,498.36")
        monkeypatch.setattr(ocr, "_ocr_de_imagen", lambda imagen: (leido, 0.8))
        monkeypatch.setattr(ocr, "_necesita_relectura", lambda texto: False)
        assert ocr._extract_pages_from_pdf(str(tmp_path / "DAWB34260 fa.pdf"), []) == [leido]

    def test_un_indice_con_pocas_letras_sigue_siendo_digital(self, monkeypatch, tmp_path):
        # Los puntos de un índice bajan la proporción de letras (16 % en una OC real), pero trae palabras
        import PyPDF2
        texto = ("Formato Nuevos Contratos DATOS DE LA SOLICITUD DEL CAMBIO " + "." * 120 + " 2 CATEGORÍA DE CAMBIO "
                 + "." * 120 + " 2")
        monkeypatch.setattr(PyPDF2, "PdfReader", lambda ruta: SimpleNamespace(
            pages=[SimpleNamespace(extract_text=lambda: texto)]))
        monkeypatch.setattr(ocr, "convert_from_path", lambda *a, **k: pytest.fail("no debía leerse con OCR"))
        assert "CATEGORÍA DE CAMBIO" in ocr._extract_pages_from_pdf(str(tmp_path / "oc.pdf"), [])[0]

    def test_una_hoja_digital_con_algunos_glifos_sigue_siendo_digital(self, monkeypatch, tmp_path):
        import PyPDF2
        texto = "Canella, S.A. Orden de compra número: 44022723 " * 4 + ""
        monkeypatch.setattr(PyPDF2, "PdfReader", lambda ruta: SimpleNamespace(
            pages=[SimpleNamespace(extract_text=lambda: texto)]))
        monkeypatch.setattr(ocr, "convert_from_path", lambda *a, **k: pytest.fail("no debía leerse con OCR"))
        assert "44022723" in ocr._extract_pages_from_pdf(str(tmp_path / "oc.pdf"), [])[0]

    def test_otros_errores_de_un_adjunto_siguen_sin_detener_el_correo(self, tmp_path):
        # Los XML de la factura FEL llegan con los PDF y PyPDF2 no los abre ("EOF marker not found"): se omiten
        xml = tmp_path / "7E0B6FE0.xml"
        xml.write_text("<dte/>")
        assert ocr._extract_pages_from_pdf(str(xml), []) == []


class TestTextoTapado:
    """Gastech (OC 26014306, rechazada N.º 158 del 28/12/2026): su PDF trae una factura vieja tapada con rectángulos
    blancos y la nueva escrita encima. Solo se lee lo que se ve."""

    VIEJA = ("BT /F1 10 Tf 72 700 Td (Factura 1688813965 Puma Energy Guatemala 01/04/2022 Clearing fee segun contrato "
             "anexo B Marzo 2022 TOTAL Q.17,904.69) Tj ET ")
    NUEVA = ("BT /F1 10 Tf 72 700 Td (Factura 1289962364 CANELLA, S.A. 01/12/2026 TOTAL Q.43.79) Tj "
             "0 -14 Td (Renta Puma Control Basico 01/12/2026 al 31/12/2026 Certificador Megaprint) Tj ET ")

    @staticmethod
    def _pdf(tmp_path, contenido, transparente=False):
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, FloatObject, NameObject
        escritor = PdfWriter()
        hoja = escritor.add_blank_page(width=612, height=792)
        flujo = DecodedStreamObject()
        flujo.set_data(contenido.encode("latin-1"))
        hoja[NameObject("/Contents")] = escritor._add_object(flujo)
        fuente = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                                   NameObject("/BaseFont"): NameObject("/Helvetica")})
        recursos = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): fuente})})
        if transparente:
            recursos[NameObject("/ExtGState")] = DictionaryObject(
                {NameObject("/GS1"): DictionaryObject({NameObject("/ca"): FloatObject(0.5)})})
        hoja[NameObject("/Resources")] = recursos
        ruta = tmp_path / "factura.pdf"
        with open(ruta, "wb") as f:
            escritor.write(f)
        return str(ruta)

    @pytest.mark.parametrize("tapa", [
        "1 1 1 rg 60 690 480 30 re f 0 0 0 rg ",
        # Revtec (OC 32001871, 18/12/2026): el rectángulo trazado con líneas
        "1 1 1 rg 60 720 m 540 720 l 540 690 l 60 690 l 60 720 l h f* 0 0 0 rg ",
    ])
    def test_la_factura_tapada_con_blanco_no_se_lee(self, tmp_path, tapa):
        ruta = self._pdf(tmp_path, self.VIEJA + tapa + self.NUEVA)
        texto = ocr._extract_pages_from_pdf(ruta, [])[0]
        assert "1289962364" in texto and "Q.43.79" in texto
        assert "1688813965" not in texto and "17,904.69" not in texto and "Puma Energy" not in texto

    @pytest.mark.parametrize("dibujo", [
        "1 1 1 rg 60 690 480 30 re f 0 0 0 rg " + VIEJA,                                  # fondo blanco antes del texto
        "1 g " + VIEJA + "72 699.5 400 0.75 re f 0 g",                                    # subrayado blanco
        VIEJA + "0.9 g 60 690 480 30 re f 0 g",                                           # rectángulo gris
        VIEJA + "/DeviceRGB cs 1 1 1 sc 60 690 480 30 re S 0 0 0 sc",                     # solo el borde
        VIEJA + "q /GS1 gs 1 1 1 rg 60 690 480 30 re f Q",                               # blanco semitransparente
        VIEJA + "1 1 1 rg 60 690 m 540 690 l 300 760 l h f 0 g",                          # figura blanca que no es rectángulo
        VIEJA + "1 1 1 rg 60 690 m 540 690 l 540 720 l 60 720 l h S 0 g",                 # trazo de rectángulo sin relleno
    ])
    def test_lo_que_se_ve_se_sigue_leyendo(self, tmp_path, dibujo):
        ruta = self._pdf(tmp_path, dibujo, transparente="/GS1" in dibujo)
        assert ocr._pdf_sin_texto_tapado(ruta) is None
        assert "1688813965" in ocr._extract_pages_from_pdf(ruta, [])[0]


class TestVincularPorMonto:
    """Planes C y D: facturas que no dicen su OC se unen a la OC de su mismo total."""

    def test_plan_c_factura_sin_oc_va_a_la_oc_de_su_monto(self):
        facturas = [{"referencia": "F1", "total": "7,740.00", "orden_compra": "100", "vinculo": "global"}]
        movidas = ocr.vincular_por_monto(facturas, {"100": 6582.09, "200": 7740.0})
        assert facturas[0]["orden_compra"] == "200" and facturas[0]["vinculo"] == "monto"
        assert [(f["referencia"], antes, despues) for f, antes, despues in movidas] == [("F1", "100", "200")]

    def test_plan_c_no_mueve_la_factura_que_dice_su_oc(self):
        facturas = [{"referencia": "F1", "total": "7,740.00", "orden_compra": "100", "vinculo": "documento"}]
        assert ocr.vincular_por_monto(facturas, {"100": 7740.0, "200": 7740.0}) == []
        assert facturas[0]["orden_compra"] == "100"

    def test_plan_d_oc_excedida_suelta_la_factura_que_cuadra_con_otra_oc(self):
        facturas = [{"referencia": "F1", "total": "500.00", "orden_compra": "100", "vinculo": "documento"},
                    {"referencia": "F2", "total": "300.00", "orden_compra": "100", "vinculo": "documento"}]
        ocr.vincular_por_monto(facturas, {"100": 500.0, "200": 300.0})
        assert [f["orden_compra"] for f in facturas] == ["100", "200"]
        assert "indica la OC 100" in facturas[1]["nota"]

    def test_dos_oc_libres_con_el_mismo_total_no_se_adivina(self):
        facturas = [{"referencia": "F1", "total": "6,582.09", "orden_compra": "100", "vinculo": "global"},
                    {"referencia": "F2", "total": "300.00", "orden_compra": "100", "vinculo": "global"}]
        ocr.vincular_por_monto(facturas, {"100": 6582.09, "200": 300.0, "201": 300.0})
        assert [f["orden_compra"] for f in facturas] == ["100", "100"]


class TestRepartoEnGrupos:
    """Plan E (Lanforita, #7829, 17/12/2026): las facturas de comisión no dicen su OC y tres de ellas son de una OC de
    tres líneas; ninguna iguala sola un total y caían en la primera OC del correo (sobremonto en una, la otra sin
    factura). Se reparten en grupos si hay una sola forma de que todas las OC del correo cuadren exacto."""

    TOTALES = {"44018455": 10995.0, "44017875": 9500.0, "44018252": 39785.0}

    def lanforita(self):
        return [{"referencia": ref, "total": total, "orden_compra": "44018455", "vinculo": "global"}
                for ref, total in (("105138553", "10,995.00"), ("2505329326", "6,795.00"), ("1621312096", "16,495.00"),
                                   ("943801556", "16,495.00"), ("3020702274", "9,500.00"))]

    def test_las_facturas_sin_oc_se_reparten_en_grupos_que_cuadran_exacto(self):
        facturas, hojas = self.lanforita(), []
        movidas = ocr.vincular_por_monto(facturas, dict(self.TOTALES), lambda fac, oc: hojas.append((fac["referencia"], oc)))
        assert {f["referencia"]: f["orden_compra"] for f in facturas} == {
            "105138553": "44018455", "3020702274": "44017875",
            "2505329326": "44018252", "1621312096": "44018252", "943801556": "44018252"}
        assert sorted((f["referencia"], antes, despues) for f, antes, despues in movidas) == [
            ("1621312096", "44018455", "44018252"), ("2505329326", "44018455", "44018252"),
            ("3020702274", "44018455", "44017875"), ("943801556", "44018455", "44018252")]
        assert all(f["vinculo"] == "monto" for f, _, _ in movidas)
        # Sus hojas también pasan a su OC, para que el PDF vaya a la carpeta de su contraseña
        assert sorted(hojas) == sorted((f["referencia"], despues) for f, _, despues in movidas)

    def test_si_hay_dos_repartos_posibles_no_se_adivina(self):
        facturas = [{"referencia": r, "total": t, "orden_compra": "100", "vinculo": "global"}
                    for r, t in (("F1", "200.00"), ("F2", "300.00"), ("F3", "200.00"), ("F4", "300.00"))]
        assert ocr.vincular_por_monto(facturas, {"100": 500.0, "200": 500.0}) == []
        assert {f["orden_compra"] for f in facturas} == {"100"}

    def test_las_facturas_que_dicen_su_oc_no_se_mueven(self):
        # El único reparto exacto movería F1 y F2, que nombran la OC 100: no se tocan
        facturas = [{"referencia": "F1", "total": "50.00", "orden_compra": "100", "vinculo": "documento"},
                    {"referencia": "F2", "total": "20.00", "orden_compra": "100", "vinculo": "documento"},
                    {"referencia": "F3", "total": "100.00", "orden_compra": "100", "vinculo": "global"}]
        assert ocr.vincular_por_monto(facturas, {"100": 100.0, "200": 70.0}) == []
        assert {f["orden_compra"] for f in facturas} == {"100"}

    def test_si_alguna_oc_no_quedaria_exacta_no_se_reparte(self):
        # Falta la factura de la OC 300: no hay forma de que las tres cuadren y no se adivina con las otras dos
        facturas = [{"referencia": r, "total": t, "orden_compra": "100", "vinculo": "global"}
                    for r, t in (("F1", "100.00"), ("F2", "120.00"), ("F3", "80.00"))]
        assert ocr.vincular_por_monto(facturas, {"100": 100.0, "200": 200.0, "300": 50.0}) == []
        assert {f["orden_compra"] for f in facturas} == {"100"}

    def test_una_factura_sin_numero_o_sin_monto_no_entra_al_reparto(self):
        for cambio in ({"referencia": "Desconocida"}, {"total": "0.00"}):
            facturas = self.lanforita()
            facturas[2].update(cambio)
            ocr.vincular_por_monto(facturas, dict(self.TOTALES))
            assert [f["orden_compra"] for f in facturas if f["referencia"] != "3020702274"] == ["44018455"] * 4

    def test_con_muchas_facturas_sin_reparto_posible_termina_pronto(self):
        import time
        facturas = [{"referencia": f"F{i}", "total": "2.00", "orden_compra": "100", "vinculo": "global"}
                    for i in range(24)]
        inicio = time.perf_counter()
        assert ocr.vincular_por_monto(facturas, {"100": 15.0, "200": 15.0, "300": 18.0}) == []
        assert time.perf_counter() - inicio < 5


class TestNumeroDteEnTabla:
    """#7736 (Autoselect): «Serie / No. de DTE» en una fila y los valores debajo."""

    TABLA = ("   AUTOSELECT, S.A.                         Serie                   No. de DTE\n"
             "   www.autoselect.com.gt                 23EEA42D                       402148585\n"
             "   Forma de Pago: CONTADO                       No. Interno:  24025445\n")
    PLANO = "No. de DTE 23EEA42D Serie No. Interno: 24025445 ... 402148585 TOTAL 4,633.20"

    def _pdf(self, monkeypatch, texto_por_columnas):
        import pypdf
        pagina = SimpleNamespace(extract_text=lambda extraction_mode=None: texto_por_columnas)
        monkeypatch.setattr(pypdf, "PdfReader", lambda ruta: SimpleNamespace(pages=[pagina]))

    def test_toma_el_numero_que_esta_debajo_de_su_etiqueta(self, monkeypatch):
        self._pdf(monkeypatch, self.TABLA)
        assert ocr._numero_dte_de_tabla("f.pdf", 0, self.PLANO) == " Serie: 23EEA42D Número de DTE: 402148585"

    def test_con_las_columnas_al_reves_tambien(self, monkeypatch):
        self._pdf(monkeypatch, "        No. de DTE        Serie\n        402148585      23EEA42D\n")
        assert ocr._numero_dte_de_tabla("f.pdf", 0, self.PLANO) == " Serie: 23EEA42D Número de DTE: 402148585"

    def test_si_el_numero_ya_esta_junto_a_su_etiqueta_no_se_lee_otra_vez(self, monkeypatch):
        self._pdf(monkeypatch, self.TABLA)
        assert ocr._numero_dte_de_tabla("f.pdf", 0, "Serie: 7D41F188 Número de DTE: 3873195927") == ""

    def test_debajo_no_hay_serie_ni_numero(self, monkeypatch):
        self._pdf(monkeypatch, "  Serie    No. de DTE\n  Fecha    Página 1 de 1\n")
        assert ocr._numero_dte_de_tabla("f.pdf", 0, self.PLANO) == ""


class TestTotalSoloEnLetras:
    """#7883 (TBWA, rechazada N.º 46 del 18/12): las etiquetas de la factura van todas arriba y los montos aparte
    («Q.4,471.88»), así que ninguna línea con TOTAL trae el monto y la factura quedaba en Q0. El total en letras se
    descartaba porque no cuadraba con el total de la OC escaneada, mal leído (4,452.00 en lugar de 4,471.88)."""
    OC = ("Canella, S.A. NIT: 32561-9 PBX: 2338-5900 OC realizada por: PERSONAL Luis Cardenas Orden de compra "
          "número: 34015666 Código de Proveedor: P001936 NIT: 4518817-3 Nombre: PUBLICISTAS ASOCIADOS, S.A. "
          "Sub Total Sin IVA GTQ 3,975.00 IVA 477.00 TOTAL GTQ 4,452.00 Comentarios: Convivio CANELLA 2026")
    FACTURA = ("FACTURA CAMBIARIA\nNo.Serie\nFecha:GUATEMALA, GUATEMALALibre de protesto\n"
               "Megaprint S. A.  NIT: 50510231Certificador:Esta factura no es comprobante de pago\n"
               "Código de Autorización:TOTALTotal en letras:\nSujeto a Pagos Trimestrales ISRCANTIDAD TOTALIMPUESTOS\n"
               "DESCUENTOS\nIVA\nTDPIVA\nTDPNIT: 45188173RIOT TBWA GUATEMALA\nPUBLICISTAS ASOCIADOS, SOCIEDAD ANONIMA\n"
               "PRECIO U.(CON IVA)\n1Valor por Adaptación de materiales digitales para Pantallas Convivio\n"
               "CANELLA 2026Q.4,452.00 Q.4,471.88 Q.477.00 Q.19.88\nQ.0.00 Q.0.00EAB8E649\n18-12-2026669862689\n"
               "CANELLA, S.A.\n7 AVENIDA 8-65 ZONA 4325619\nQ.4,471.88CUATRO MIL CUATROCIENTOS SETENTA Y UNO QUETZALES\n"
               "CON 88/100\nEAB8E649-27ED-4B21-90EB-6417E4ED5558ABONO MONTO\n1 Q.4,471.88FECHA DE VENCIMIENTO\n"
               "17-01-2027Q.19.88Q.477.00")

    def _factura(self, monkeypatch, factura):
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: [factura, self.OC])
        return ocr.extract_metadata_from_documents(["C:/t/OC-34015666.pdf"])["FacturasIndividuales"][0]

    def test_sin_total_en_numeros_vale_el_de_letras_si_la_factura_lo_escribe(self, bd, monkeypatch):
        f = self._factura(monkeypatch, self.FACTURA)
        assert (f["referencia"], f["total"], f["orden_compra"]) == ("669862689", "4,471.88", "34015666")

    def test_si_la_factura_no_escribe_ese_monto_en_numeros_no_se_usa(self, bd, monkeypatch):
        f = self._factura(monkeypatch, self.FACTURA.replace("Q.4,471.88", "Q.4,471.00"))
        assert f["total"] == "0.00"

    def test_con_total_menor_en_numeros_vale_el_de_letras_si_la_factura_lo_escribe(self, bd, monkeypatch):
        # #8010 (Universal de Motos, rechazada N.º 111 del 21/12): se tomó una línea por total y la factura escribe
        # en números el total en letras, que es mayor: vale el de letras aunque no cuadre con la OC
        f = self._factura(monkeypatch, self.FACTURA.replace("ISRCANTIDAD TOTALIMPUESTOS", "ISR\nTOTAL 500.00"))
        assert f["total"] == "4,471.88"

    def test_con_total_menor_en_numeros_y_letras_sin_escribir_no_cambia_nada(self, bd, monkeypatch):
        factura = self.FACTURA.replace("Q.4,471.88", "Q.4,471.00")
        f = self._factura(monkeypatch, factura.replace("ISRCANTIDAD TOTALIMPUESTOS", "ISR\nTOTAL 500.00"))
        assert f["total"] == "500.00"

    def test_con_total_mayor_en_numeros_no_cambia_nada(self, bd, monkeypatch):
        f = self._factura(monkeypatch, self.FACTURA.replace("ISRCANTIDAD TOTALIMPUESTOS", "ISR\nTOTAL 9,000.00"))
        assert f["total"] == "9,000.00"


def _boleta(numero, monto, codigo="SAT-2311", nombre="VEHÍCULOS TRASPASOS IVA"):
    """Hoja de una boleta Declaraguate como la lee el robot (PyPDF2): la boleta viene dos veces en la hoja."""
    una = ("SATSuperintendencia de\nAdministración TributariaBOLETA DECLARAGUATE\n"
           "Presentar vía ventanilla bancaria o banca electrónicaCódigo de formulario\nSAT-2000\n"
           "Fecha máxima en que el banco aceptará esta boleta:\nCuando se presenta en ventanilla bancaria,Monto a pagar\n"
           f"Q {monto}Número de contingencia\n300 004 639 800 791 290\n {numero}Número de formulario\n"
           "Por medio de esta boleta presento el formulario llenado en el sistema Declaraguate con los datos:\n"
           f"Código:........................... {codigo}\nNombre:.........................  {nombre}\n"
           f"Número:......................... {numero}\nPeríodo de imposición:...\n"
           "Nombre o razón social del contribuyente:.LEMUS,RIVAS,,TULIO,RENÉ\nNIT del contribuyente:.... 11776013\n")
    return una + una


class TestBoletasDeclaraguate:
    """#7896 (rechazada N.º 54 del 18/12): el gestor de traspasos cobra con la OC 42017948 (Q5,580) sus honorarios
    (factura 3125692496, Q2,700) y los impuestos que pagó por Canella con 18 boletas Declaraguate (Q2,880). Tesorería
    graba la factura por el total de la OC y SAP la registra igual; el robot ignoraba las boletas: «faltan Q2,880»."""
    OC = ("Canella, S.A. NIT: 32561-9 PBX: 2338-5900 Fecha:18/12/2026 OC realizada por : YAMAHA VTAS - Sandra "
          "Orden de compra número : 42017948 Código de Proveedor : P002423 NIT: 2841671-6Nombre :ERNA ALEJANDRA "
          "GONZALEZ RODAS HONORARIOS POR SERVICIOS DE 6 TRASPASOS 2,700.00 PAGO DE 6 PRIVATIVOS DE Q120.00C/U 720.00 "
          "PAGO DE 6 PRIVATIVOS DE Q60.00C/U 360.00 PAGO DE IVA 1,800.00 Total de Articulos :4 Sub Total Sin IVA\nIVA\n"
          "TOTAL 5,290.71\n 289.29\n 5,580.00\nComentarios:HONORARIOS POR 6 TRASPASOS DE MOTOCICLETAS YAMAHA")
    FACTURA = ("Factura\nERNA ALEJANDRA , GONZÁLEZ RODAS NÚMERO DE AUTORIZACIÓN:\nNit Emisor: 28416716 "
               "7CA27811-BA4E-4850-9AE8-B45D60419BEB\nGRODAS Serie: 7CA27811 Número de DTE: 3125692496\n"
               "NIT Receptor: 325619 Fecha y hora de emision: 17-dic-2026 17:13:26\nMoneda: GTQ\n"
               "1 Servicio 1 ENDOSO Y HONORARIOS POR TRAMITE DE TRASPASOS\n2,700.00 0.00 0.00 2,700.00 IVA 289.285714\n"
               "TOTALES: 0.00 0.00 2,700.00 IVA 289.285714\n")
    BOLETAS = {f"{c}-{placa}.pdf": [_boleta(f"53 887 {n:03d} {i:03d}", m, c)]
               for n, (c, m) in enumerate((("SAT-2311", "300.00"), ("SAT-8028", "60.00"), ("SAT-8611", "120.00")))
               for i, placa in enumerate(("M400LHP", "M450LHP", "M469LHP", "M531LHP", "M539LHP", "M542LHP"))}

    def _leer(self, monkeypatch, paginas):
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        return ocr.extract_metadata_from_documents([f"C:/t/{p}" for p in paginas])

    def test_lee_la_boleta_una_vez_aunque_venga_dos_veces_en_la_hoja(self):
        texto = _boleta("53 887 889 753", "300.00")
        assert ocr._classify_page(texto) == "BOLETA"
        assert ocr._boleta_declaraguate(texto) == {"numero": "53887889753", "monto": 300.0, "codigo": "SAT-2311",
                                                   "concepto": "VEHÍCULOS TRASPASOS IVA"}
        assert ocr._boleta_declaraguate(self.FACTURA) is None

    def test_las_boletas_completan_la_factura_de_su_oc(self, bd, monkeypatch):
        m = self._leer(monkeypatch, {"OC-42017948.pdf": [self.OC], "FAC-3125692496.pdf": [self.FACTURA], **self.BOLETAS})
        [f] = m["FacturasIndividuales"]
        assert (f["referencia"], f["total"], f["orden_compra"]) == ("3125692496", "5,580.00", "42017948")
        assert (f["total_factura"], f["boletas_monto"], len(f["boletas"])) == ("2,700.00", 2880.0, 18)

    def test_la_misma_boleta_en_dos_archivos_cuenta_una_vez(self, bd, monkeypatch):
        boletas = dict(self.BOLETAS, **{"copia.pdf": self.BOLETAS["SAT-2311-M400LHP.pdf"]})
        m = self._leer(monkeypatch, {"OC-42017948.pdf": [self.OC], "FAC-3125692496.pdf": [self.FACTURA], **boletas})
        assert m["FacturasIndividuales"][0]["total"] == "5,580.00"

    def test_si_no_completan_la_oc_no_se_suman(self, bd, monkeypatch):
        boletas = {k: v for k, v in self.BOLETAS.items() if not k.startswith("SAT-8611")}
        m = self._leer(monkeypatch, {"OC-42017948.pdf": [self.OC], "FAC-3125692496.pdf": [self.FACTURA], **boletas})
        [f] = m["FacturasIndividuales"]
        assert f["total"] == "2,700.00" and "boletas_monto" not in f

    def test_boleta_sin_monto_legible_no_se_suma(self, bd, monkeypatch):
        boletas = dict(self.BOLETAS, **{"SAT-2311-M400LHP.pdf": [
            self.BOLETAS["SAT-2311-M400LHP.pdf"][0].replace("Monto a pagar", "Monto a pa")]})
        m = self._leer(monkeypatch, {"OC-42017948.pdf": [self.OC], "FAC-3125692496.pdf": [self.FACTURA], **boletas})
        assert m["FacturasIndividuales"][0]["total"] == "2,700.00"

    def test_sin_factura_la_boleta_no_se_toma_como_factura(self, bd, monkeypatch):
        m = self._leer(monkeypatch, {"OC-42017948.pdf": [self.OC], **self.BOLETAS})
        assert m["FacturasIndividuales"] == []

    def test_varias_oc_cuadran_con_un_reparto_de_las_boletas(self):
        f1 = {"referencia": "F1", "total": "450.00", "orden_compra": "1"}
        f2 = {"referencia": "F2", "total": "900.00", "orden_compra": "2"}
        boletas = [{"numero": str(i), "monto": m, "codigo": "SAT-2311"} for i, m in enumerate((300.0, 300.0, 60.0, 120.0))]
        sumadas = ocr._sumar_boletas([f1, f2], {"1": 930.0, "2": 1200.0}, boletas)
        assert {f["referencia"]: m for f, m in sumadas} == {"F1": 480.0, "F2": 300.0}
        assert (f1["total"], f2["total"]) == ("930.00", "1,200.00")

    def test_varias_oc_sin_reparto_posible_no_se_toca(self):
        f1 = {"referencia": "F1", "total": "450.00", "orden_compra": "1"}
        f2 = {"referencia": "F2", "total": "900.00", "orden_compra": "2"}
        boletas = [{"numero": "1", "monto": 300.0}, {"numero": "2", "monto": 300.0}]
        assert ocr._sumar_boletas([f1, f2], {"1": 550.0, "2": 1400.0}, boletas) == []
        assert (f1["total"], f2["total"]) == ("450.00", "900.00")

class TestCuentaAjena:
    """Transexpress (rechazada N.º 66 del 18/12/2026): el FEL es el servicio del agente aduanal y el IVA de la
    importación va como cuenta ajena. Se paga la suma, que es el total de la OC, y el valor CIF de la póliza, mayor,
    no es el total."""
    FACTURA = ("NIT: 325619 CANELLA, S.A. **CIENTO CUATRO QUETZALES CON 02/100**ImporteNombre: Doctos. TOTAL FACTURA"
               "Dirección: ConceptoFactura Electrónica 128401902Serie:2CAE2B92 No.:FEL Documento Tributario Electrónico "
               "Q 104.02INFILE, S.A. 12521337NIT:CERTIFICADOR: 2CAE2B92-07A7-41EE-972F-1034B9601A72 Número de "
               "Autorización: NIT: 4325648TELEFACSIMIL, SOCIEDAD ANÓNIMA.TRANS EXPRESS Peso Total Q 128.98 TOTAL "
               "CANCELARIVA Sobre el valor CIF de Q207.98 según poliza OEA-6412931 Q 24.96 **CIENTO VEINTIOCHO CON "
               "98/100**TOTAL CUENTA AJENA Q 24.96 Gestion y Desconsolidacion S/Mov.# 1692311049 Q 57.42 Q 57.42 "
               "Q 0.00 Peso Contado S/Mov.# 1692311049 Costo Lb. $5.30 Q 46.60 Q 46.60 Q 0.00")
    OC = ("Canella, S.A. NIT: 32561-9 PBX: 2338-5900 Orden de compra número: 21003424 Código de Proveedor: P000883 "
          "NIT: 432564-8 Nombre:TELEFACSIMIL S. A. 1.00 - Gestión y Desconsolidación S/Mov.# 1692311049 - 1801 "
          "21010107-00-00 Gastos de Importacion por liquidar 57.42 57.42 1.00 - Peso Contado 0.600 Lbs. "
          "S/Mov.#1692311049 Costo Lb. $5.30 - 1801 21010107-00-00 Gastos de Importacion por liquidar 46.60 46.60 "
          "1.00 - IVA Sobre el valor CIF de Q207.98 según póliza OEA-6412931 - 1801 11040101-00-00 Iva Pagado por "
          "cobrar 24.96 24.96 Total de Articulos:3 Sub Total Sin IVA IVA TOTAL 117.84 11.14 128.98 "
          "Comentarios:CLU26/23892 CANON Autorizado.")

    def test_total_es_la_factura_mas_la_cuenta_ajena(self):
        assert ocr._total_con_cuenta_ajena(self.FACTURA) == 128.98

    def test_si_la_suma_no_esta_escrita_no_se_usa(self):
        assert ocr._total_con_cuenta_ajena(self.FACTURA.replace("Q 128.98", "Q 128.99")) is None

    def test_sin_cuenta_ajena_no_aplica(self):
        assert ocr._total_con_cuenta_ajena("TOTAL Q 104.02 CIENTO CUATRO QUETZALES CON 02/100") is None

    def test_la_factura_y_su_oc_por_el_total_a_cancelar(self, bd, monkeypatch):
        paginas = {"OC.pdf": [self.OC], "FAC.pdf": [self.FACTURA]}
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        m = ocr.extract_metadata_from_documents(["C:/t/OC.pdf", "C:/t/FAC.pdf"])
        assert m["OCTotales"] == {"21003424": 128.98}
        f = m["FacturasIndividuales"][0]
        assert (f["referencia"], f["total"], f["orden_compra"]) == ("128401902", "128.98", "21003424")


class TestChasisEnOcYFactura:
    """Auto Select (rechazada N.º 69 del 18/12/2026): tres OC iguales de tapicería, cada una con el chasís de su
    vehículo en Comentarios. Las facturas no dicen su OC pero traen el chasís."""
    VINS = {"44022605": "MPATFS87JVT001829", "44022610": "MPATFS87JVG001561", "44022721": "MPATFS87JVG001573"}
    FACTURAS = {"2022654253": ("B1C263B4", "MPATFS87JVT001829"), "3119005985": ("C3CBC3ED", "MPATFS87JVG001561"),
                "2427340860": ("2A16618C", "MPATFS87JVG001573")}

    @staticmethod
    def _oc(numero, vin):
        escaneado = vin[:11] + "OO" + vin[13:]   # el escaneo lee O en lugar de 0
        return ("Canella, S.A. NIT: 32561-9 Orden de compra número: " + numero + " Código de Proveedor: P000089 "
                "Nombre:AUTOSELECT S. A- NIT: 758452-0 1.00 ADV-055007 Tapicería de cuero Pick Up Isuzu Accesorios "
                "1102 11080702-00-00 Accesorios AutomovileslCamiones 4,633.20 4,633.20 Total de Articulos:1 Sub Total "
                "Sin IVA GTQ 4,136.79 IVA 496.41 TOTAL GTQ 4,633.20 Comentarios:" + escaneado +
                " CUERO NEGRO, LOGO ISUZU REPUJADO Autorizado.")

    @staticmethod
    def _factura(numero, serie, vin):
        return ("Documento Tributario Electrónico Factura AUTOSELECT, S.A. NIT: 758452-0 CANELLA, S.A. 32561-9 "
                f"Serie: {serie} NUMERO: {numero} 17-27-DMAX-02-P-N TAPICERIA P 2F NEGRO ISUZU DMAX 1 4,633.20 "
                "4,633.20 CUATRO MIL SEISCIENTOS TREINTA Y TRES CON 20/100 QUETZALES TOTAL EN LETRAS: Sub-Total Total: "
                f"4,633.20 4,633.20{vin} GRISSiNo. CHASIS: DATOS DEL VEHICULO")

    def _leer(self, monkeypatch, vins):
        paginas = {f"OC-{oc}.pdf": [self._oc(oc, vin)] for oc, vin in vins.items()}
        paginas.update({f"FAC-{n}.pdf": [self._factura(n, s, v)] for n, (s, v) in self.FACTURAS.items()})
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        m = ocr.extract_metadata_from_documents([f"C:/t/{n}" for n in paginas])
        return {f["referencia"]: (f["orden_compra"], f["vinculo"]) for f in m["FacturasIndividuales"]}

    def test_chasis_de_la_oc_aunque_el_escaneo_lea_o_por_cero(self):
        assert ocr._chasis_de_oc(self._oc("44022605", self.VINS["44022605"])) == {"MPATFS87JVT001829"}
        assert ocr._chasis_de_oc("Comentarios: ACCESORIOSVARIOSX PICKUP2026ISUZUDMAX") == set()

    def test_cada_factura_va_a_la_oc_de_su_chasis(self, bd, monkeypatch):
        assert self._leer(monkeypatch, self.VINS) == {"2022654253": ("44022605", "documento"),
                                                      "3119005985": ("44022610", "documento"),
                                                      "2427340860": ("44022721", "documento")}

    def test_un_chasis_que_esta_en_dos_oc_no_decide(self, bd, monkeypatch):
        vins = dict(self.VINS, **{"44022610": self.VINS["44022605"]})
        leidas = self._leer(monkeypatch, vins)
        assert leidas["2427340860"] == ("44022721", "documento")
        assert leidas["2022654253"][1] != "documento"


class TestEtiquetaNoDte:
    """Perinola (rechazadas N.º 65 y 70 del 18/12/2026): factura escaneada de ecofactura con el número en «No. DTE:».
    Ninguna regla lo leía y el escaneo cambió dos letras de la autorización (4→A, B→8): sin número, se pidió la
    factura al proveedor dos veces."""
    FACTURA = ("PERINOLA PERINOLA, SOCIEDAD ANONIMA perinola 15 AVENIDA VISTA HERMOSA III, 05-50, OFICINA 510, ZONA 15 "
               "E-mail: hola@grupoperinola.com NIT. 5150723-4 NOMBRE Y DIRECCION DEL CLIENTE NIT  325619 FACTURA CANELLA "
               "SOCIEDAD ANONIMA FECHA: 17/12/2026 03.35,03 NUMERO DE AUTORIZACIÓN FF74AEAC-78E3-4578-9F15-181268015289 "
               "7 AVENIDA 8-65 ZONA 4 GUATEMALA, GUATEMALA SERIE: FF74AE4C TEL : No. DTE: 2028160379 Sujeto a pago directo "
               "ISR MONEDA: GTQ UNIDAD DE VALOR CANTIDAD DESCRIPCION MEDIDA UNITARIO TOTAL 1.00 Consultoría de "
               "Arquitectura Funcional y Acompañamiento Funcional, Unidades 10,740 21 10,740.21 Sistema CRM Canella "
               "TOTAL EN LETRAS: DIEZ MIL SETECIENTOS CUARENTA QUETZALES CON VEINTIUN CENTAVOS TOTAL 10,740.21 "
               "DATOS DEL CERTIFICADOR OPERADORA ECONOMICA, $. A. NIT.: 6428116-7")
    OC = ("Canella Numero de Identificacion: 1158 - Canella; S.A- Departamento: FINANZAS OC realizada por: SERV COMPART "
          "Carmen Lucia NIT: 32561-9 PBX: 2338-5900 Orden de compra número: 38000235 Código de Proveedor: P003417 "
          "Nombre:PERINOLA, SOCIEDAD ANONIMA NIT: 5150723-4 1 00 Consultoría de Arquitectura 1158 61060101-09-00 "
          "Honoranos y Servicios, 10,740 21 10,740 21 Total de Articulos:1 Sub Total Sin IVA GTQ 9,589.47 IVA 1,150.74 "
          "TOTAL GTQ 10,740.21 Comentarios;Consultoría de Arquitectura Funcional Condiciones de Pago:15 días")

    def _leer(self, monkeypatch, factura):
        paginas = {"OC.pdf": [self.OC], "FAC.pdf": [factura]}
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        return ocr.extract_metadata_from_documents(["C:/t/OC.pdf", "C:/t/FAC.pdf"])

    def test_la_factura_se_lee_por_su_no_dte(self, bd, monkeypatch):
        m = self._leer(monkeypatch, self.FACTURA)
        assert m["FacturasSinNumero"] == []
        f = m["FacturasIndividuales"][0]
        assert (f["referencia"], f["total"], f["orden_compra"]) == ("2028160379", "10,740.21", "38000235")
        # La autorización mal leída (457B leído 4578) confirma el número al corregir la confusión B↔8
        assert f["numero_verificado"] is True and f["numero_autorizacion"] is None

    @pytest.mark.parametrize("etiqueta", ["No. DTE: ", "No.DTE:", "N° DTE ", "No. de DTE: "])
    def test_variantes_de_la_etiqueta(self, etiqueta):
        assert ocr.re.search(ocr.RE_FACTURA_NO_DTE, f"SERIE: FF74AE4C {etiqueta}2028160379", ocr.re.IGNORECASE).group(1) \
            == "2028160379"

    def test_si_la_autorizacion_da_otro_numero_se_alerta(self, bd, monkeypatch):
        m = self._leer(monkeypatch, self.FACTURA.replace("No. DTE: 2028160379", "No. DTE: 2028160397"))
        f = m["FacturasIndividuales"][0]
        assert f["referencia"] == "2028160397"
        assert f["numero_verificado"] is False and f["numero_autorizacion"] == 2028160376


class TestTotalEnLetrasConRuido:
    """Globustek (rechazada N.º 71 del 18/12/2026): facturas escaneadas con el total en cursiva. El escaneo partió
    una palabra con una coma («CUARE,NTA») y destrozó otra («SEISC/E/VIOS»); sin total en letras se tomó un monto
    de línea como total y se rechazaron 6 OC."""
    FAC_2946 = ("E@Globustek GLOBUSTEK, SOCI EDAD ANONIMA NlT.: 99837897 DMH-AP665OBT HF.476GM9 ISUZUlO INSTlRECEPTOR "
                "MULTIMEDTA 9\" [CH/ MPATFS87JW001785] FRENTE 9' ISUZU DMAX 2020+ lOC440227811 ADAPTADOR DE ANTENA "
                "TNSTALACTON SOLO RADIO [E.H.]1 1 1 1Q2,761.00 Q90.00 Q35.00 Q60.00Q2,761.00 Q90.00 Q35.00 Q60.00 SUJETO "
                "A PAGOS TRIMESTRALES AGENTE DE RETENCTóN OCI TVI TOTAL EN LETRAS: DOS MIL NOVECIENTOS CUARE,NTA Y SEIS "
                "CON O/1OO Q2,946.40SERIE: 32D5DBEC FECHA: 1711212026 NOMBRE: CANELLA, S.A. NO.: 1594182859")
    FAC_3651 = ("Globustek GLOBUSTEK, SOCIEDAD ANON IMA NlT.:99837897 REPRODUCTOR DE MEDIOS 9' ISUST/DMHAP665OBT] FRENTE "
                "ISUZU MUX 1OC440227921 CAMARA DE REVERSA MATERIALES PARA INSTALACION IHARNESS] ADAPTADOR DE ANTENA "
                "INSTATACION SOLO RADIO [E.H.]Q2,76L.00 Q42s.00 Q2s0.00 Q120.00 Q3s.00 Q60.ooQ2,761.00 Q425.00 Q2s0.00 "
                "Q120,00 Q35.00 Q60.oo SUJETO A PAGOS TRIMESTRALES AGENTE DE RETENCTóN OEI ¡VN TOTAL EN LETRAS: TRES MIL "
                "SEISC/E/VIOS CINCUENTA Y UNO CON O/1OO@t§[[ Q3,os1.ooSERIE:47882877 FECHA: 1711212026 NO.: 1015366506")

    def test_palabra_destrozada_que_se_parece_a_la_que_da_el_monto_de_sap(self):
        # FERCA, rechazada N.º 125 del 22/12/2026: TREINTA gana por 0.13 a TREINTA Y UN, menos que el margen para deducir
        texto = "Total en letras: UN MIL CIENTO IRIINTA Y SEIS QUETZALES EXACTOS TOTAL Q: 1.136 {0"
        assert ocr.total_en_letras_confirma(texto, 1136.0) is True
        assert ocr.total_en_letras_confirma(texto, 1131.0) is False
        assert ocr._palabras_parecidas("IRIINTA") is None

    def test_palabra_partida_por_el_escaneo(self):
        assert ocr._total_en_letras(self.FAC_2946) == 2946.0
        assert ocr._total_en_letras("TOTAL EN LETRAS: CUARE NTA QUETZALES CON 00/100") == 40.0

    def test_pedazos_que_no_forman_una_palabra_se_ignoran_como_antes(self):
        assert ocr._total_en_letras("TOTAL EN LETRAS: DOS MIL NOVECIENTOS CUA,RTO Y SEIS CON 00/100") == 2906.0

    def test_la_palabra_destrozada_confirma_el_monto_de_sap(self):
        assert ocr.total_en_letras_confirma(self.FAC_3651, 3651.0) is True

    @pytest.mark.parametrize("otro", [3751.0, 3652.0, 3651.5, 3051.0])
    def test_no_confirma_otro_monto(self, otro):
        assert ocr.total_en_letras_confirma(self.FAC_3651, otro) is False

    def test_una_palabra_legible_distinta_no_se_cambia(self):
        texto = self.FAC_3651.replace("SEISC/E/VIOS CINCUENTA Y UNO", "SEISC/E/VIOS CINCUENTA Y DOS")
        assert ocr.total_en_letras_confirma(texto, 3651.0) is False

    def test_un_tramo_dudoso_no_se_salta(self):
        # Finiquito del caché de producción: «SEIENIA» queda entre SESENTA y SETENTA; sin él daría 1,404.12
        texto = "LA CANTIDAD DE: UN MIL CUATROCIENTOS SEIENIA Y CUAIRO QUETZALES CON 12/100"
        assert not any(ocr.total_en_letras_confirma(texto, v) for v in (1404.12, 1464.12, 1474.12))

    def test_decena_pegada_a_su_unidad_no_se_toma_por_otra_palabra(self):
        # Finiquito del caché de producción: «IREINIA YCINCO» es TREINTA Y CINCO; sola, la palabra más parecida
        # sería VEINTICINCO
        texto = "TOTAL EN LETRAS: CIENTO IREINIA YCINCO QUETZALES CON 00/100"
        assert ocr.total_en_letras_confirma(texto, 125.0) is False
        assert ocr.total_en_letras_confirma("TOTAL EN LETRAS: CIENTO TREINTAYCINCO QUETZALES CON 00/100", 135.0) is True

    def test_un_tramo_que_se_parece_a_dos_palabras_no_decide(self):
        texto = self.FAC_3651.replace("TRES MIL SEISC/E/VIOS CINCUENTA Y UNO", "TRES MIL SEISCIENTOS SE7ENTA Y UNO")
        assert ocr.total_en_letras_confirma(texto, 3671.0) is False
        assert ocr.total_en_letras_confirma(texto, 3661.0) is False


class TestFechaEmisionFactura:
    """Fecha de emisión con la que se rechaza la factura de un mes anterior (Tesorería, 21/12/2026). Textos de
    facturas aceptadas de oct-dic 2026."""

    @pytest.mark.parametrize("texto, esperada", [
        ("FECHA Y HORA DE EMISION: 02-NOV-2026 15:14:43 NOMBRE RECEPTOR: CANELLA SOCIEDAD", "2026-11-02"),
        ("FECHA DE EMISIÓN: 09/11/2026 SERVICIO DE TRANSPORTE DE SOBRES Y PAQUETES", "2026-11-09"),
        ("FECHA DE EMISIÓN: 2026-11-20 FECHA DE CERTIFICACIÓN : 2026-11-20T16:15:19-06:00", "2026-11-20"),
        ("FECHA EMISION: 02/11/2026 09:56:35 AM CLIENTE: CAN FECHA CERTIFIC.: 2026-11-02T10:42:23-06:00", "2026-11-02"),
        ("NÚMERO: 1763593951 DBM1015930435 FECHA DE EMISIÓN: 04.11.2026 ID SAP: 20262808475780", "2026-11-04"),
        ("NIT Receptor: 325619 Fecha y hora de emision: 12-may-2026 08:51:41 Nombre Receptor", "2026-05-12"),
        ("Inforum Consulting, S.A. 43430775 Fecha/hora certificacion:2026-11-03T16:46:10-06:00", "2026-11-03"),
        ("FECHA CERTIFICACIÓN: 3/11/2026 10:15:17 ESTABL: 1 - TROPIGAS DE GUATEMALA", "2026-11-03"),
        ("ALL MARKETING, SOCIEDAD ANONIMA ALL MARKETING 2026-11-10T09:09:16-06:00 NIT: 7756", "2026-11-10"),
        ("Autorización: 22E683E9-6712-4D91-B7C7-950553B0379A 32561-9 22E683E9 30/11/2026 19:56 1729252753", "2026-11-30"),
        ("GUATEMALA Fecha de emisión: 12 de diciembre de 2026 NOMBRE: CANELLA", "2026-12-12"),
        ("FACTURA CAMBIARIA GUATEMALA Fecha y Hora: 11/nov/2026 10:46:23 A.", "2026-11-11"),
    ])
    def test_formatos_de_los_certificadores(self, texto, esperada):
        assert ocr.fecha_emision_factura(texto).isoformat() == esperada

    def test_el_vencimiento_no_es_la_emision(self):
        # La fecha más cercana a la autorización era el vencimiento (+30 días): no se usa
        texto = ("FECHA DE VENCIMIENTO: 2027-01-03 Q 13,500.00 Número de Autorización: 7767BF5B-4428-45FF-9E06-1856E74B5803 "
                 "INFILE, S.A. 2026-12-04T10:40:40-06:00")
        assert ocr.fecha_emision_factura(texto).isoformat() == "2026-12-04"

    def test_la_fecha_del_documento_origen_no_es_la_emision(self):
        texto = "FECHA EMISIÓN DOC ORIGEN: 01/10/2026 MOTIVO AJUSTE: FECHA DE CERTIFICACIÓN: 2026-12-02T11:00:00-06:00"
        assert ocr.fecha_emision_factura(texto).isoformat() == "2026-12-02"

    def test_emision_que_no_cuadra_con_la_certificacion_toma_la_mas_reciente(self):
        # Un escaneo que lee mal el mes no debe dar una fecha más antigua que la real y rechazar la factura
        texto = "Fecha de emisión: 20/11/2026 Fecha de certificación: 2026-12-20T09:00:00-06:00"
        assert ocr.fecha_emision_factura(texto).isoformat() == "2026-12-20"

    def test_otra_factura_vieja_dentro_del_pdf_no_cuenta(self):
        # #7201: un PDF de 2026 armado sobre uno de 2021 conservaba la factura vieja en su texto
        texto = "Fecha de emisión: 15/03/2021 ... Fecha de emisión: 14/12/2026"
        assert ocr.fecha_emision_factura(texto).isoformat() == "2026-12-14"

    @pytest.mark.parametrize("texto, esperada", [
        # Facturas del 22/12/2026 que se marcaron «sin fecha de emisión»: casillas DÍA MES AÑO, con el NIT del emisor
        # o del cliente en medio
        ("PLONA ZONA 13 DIA MES ANO NIT: 93549059 22 DICIEMBRE 2026 Nombre: CANELLA SOCIEDAD ANONIMA", "2026-12-22"),
        ("DIA MES AÑO NIT: 101887361 15 12 2026 Nombre: CANELLA, S.A. Dirección: 7A. AVENIDA 8-65", "2026-12-15"),
        ("GUATEMALA, 21 12 2026 NIT 325619 Nombre: CANELLA, S.A.", "2026-12-21"),
        ("DHL GUATEMALA 325619 09 12 2026 PATENTE DE COMERCIO No. 19297", "2026-12-09"),
        # Sello de certificación con la T y los dos puntos mal escaneados
        ("Serie: 4D1B110F1 Fecha de Certificación: 2026-12-10715.21.49-06:00 CERTIFICADOR: INFILE", "2026-12-10"),
        # Etiqueta en un encabezado de tabla y la fecha más adelante (N.º 136 aceptada del 22/12)
        ("NIT: 54729319 FACTURA CAMBIARIASerie: No. DTE: Fecha Emisión: FEL - DOCUMENTO TRIBUTARIO ELECTRÓNICO 0CD44FDD "
         "1885096922 21/12/2026, 09:19:00 Nombre: Dirección: Nit: CANELLA, S.A.", "2026-12-21"),
        # «FECHA:» sola (Disatel)
        ("FACTURA ELECTRÓNICA UUID: SERIE: FECHA:9A173826-3C8E-4EDC-8B57-F5C51394C392 9A173826 22/12/2026NÚMERO "
         "MONEDA:1015959260 GTQ certificado por DIGIFACT SERVICIOS en fecha 2026-12-22T12:12:52.", "2026-12-22"),
        # Encabezado de Claro con tres fechas: la emisión es la segunda
        ("PERIODO FACTURADO AL Fecha DE EmisiÓn FECHA Limite dE PAGO 01/DIC/2026 08/DIC/2026 31/DIC/2026 AJUSTE", "2026-12-08"),
    ])
    def test_formatos_del_22_de_diciembre(self, texto, esperada):
        assert ocr.fecha_emision_factura(texto).isoformat() == esperada

    def test_una_fecha_posterior_a_la_llegada_no_es_la_emision(self):
        # Galma, rechazada N.º 128 del 22/12/2026: el vencimiento (08/01/2027) se tomaba por emisión
        from datetime import date
        texto = ("FACTURA CAMBIARIA Fecha de Emisión: Sujeto a Pagos Trimestrales ISR CIENTO CINCUENTA CON 0 CTS. TOTAL "
                 "8/01/2027 09:53:01 Fecha Vencimien 2EB6E280-997B-4180-AD24-1E1BFCBF290B 9/12/2026 09:53:01 Número de "
                 "Autorización")
        assert ocr.fecha_emision_factura(texto, date(2026, 12, 22)).isoformat() == "2026-12-09"

    def test_la_fecha_lejos_de_su_etiqueta_no_se_impone_a_la_certificacion(self):
        texto = "FACTURA FECHA: SERIE ABC 19/12/2026 VENDEDOR ... Fecha de Certificación: 2026-11-19T10:20:00-06:00"
        assert ocr.fecha_emision_factura(texto).isoformat() == "2026-11-19"

    @pytest.mark.parametrize("texto, esperada", [
        # Año con coma de miles (Megaprint: Isuzu y Cofiño Stahl, 17/12/2026)
        ("Nombre cliente: Dirección:Fecha: 14/12/2,026 Nit:EF0B956C 105138553 No. factura:Serie:", "2026-12-14"),
        ("FACTURA E3A6FC61 1056917138 17/Dic/2,026 16:54:33COFIÑO STAHL Y COMPAÑIA, SOCIEDAD ANONIMA", "2026-12-17"),
        # Cemaco (Infile), 16/12/2026: la certificación «12/1/2026» es mes/día, el 1 de diciembre
        ("Vive tu hogar 01/12/2026  09:40 FECHA: FACTURA ELECTRÓNICA Folio: 1 de 1 PEDIDO CERTIFICADOR: INFILE, S.A. "
         "Autorización: DBF72306-4653-455A-985B-40B770F5675F Fecha Certificación:  12/1/2026   9:40:42AM", "2026-12-01"),
    ])
    def test_formatos_del_28_de_diciembre(self, texto, esperada):
        assert ocr.fecha_emision_factura(texto, date(2026, 12, 28)).isoformat() == esperada

    def test_una_fecha_ambigua_no_se_lee_al_reves_hacia_atras(self):
        # Al revés sería el 11 de mayo, otra fecha de la hoja: así se rechazaría la factura, por eso no se voltea
        texto = "Fecha de emisión: 05/11/2026 Pedido del 11/05/2026"
        assert ocr.fecha_emision_factura(texto, date(2026, 12, 28)).isoformat() == "2026-11-05"

    @pytest.mark.parametrize("texto, esperada", [
        ("MOSTRADORCANELLA SOCIEDAD ANONIMA 23/12/2026LIBRE DE PROTESTO Moneda: GTQ", "2026-12-23"),            # Baco
        ("ESCANEA EL CÓDIGO QR17 de Diciembre de 2026DIAGONAL 6 12-42 FECHA: Mantenimiento y Soporte", "2026-12-17"),
        ("Despacho 10-dic-2026 Recibido 18/12/2026 Vence 17/01/2027", "2026-12-18"),
    ])
    def test_fecha_sin_etiqueta_del_mes_del_correo(self, texto, esperada):
        assert ocr.fecha_emision_factura(texto, date(2026, 12, 28)).isoformat() == esperada

    @pytest.mark.parametrize("texto", [
        "MOSTRADORCANELLA SOCIEDAD ANONIMA 23/11/2026LIBRE DE PROTESTO",       # de otro mes: no basta para rechazar
        "Pedido 23/11/2026 Despacho 02/12/2026",                               # no se sabe cuál es la emisión
        "FECHA DE VENCIMIENTO 17-01-2027",                                     # posterior a la llegada
    ])
    def test_fecha_sin_etiqueta_que_no_se_toma(self, texto):
        assert ocr.fecha_emision_factura(texto, date(2026, 12, 28)) is None

    def test_sin_el_dia_del_correo_no_se_toma_la_fecha_sin_etiqueta(self):
        assert ocr.fecha_emision_factura("MOSTRADORCANELLA 23/12/2026LIBRE DE PROTESTO") is None

    @pytest.mark.parametrize("texto", [
        "",
        "FECHA INSTALACION 29-10-2026. PROXIMO SERVICIO 29-11-2026. GARANTIA CADUCA: 29-10-2027.",
        "Fecha Emision: 211X2O26 Serie: A01385F8 Fecha Certificación: 211'U2426 11:56123",
    ])
    def test_sin_fecha_de_la_factura(self, texto):
        assert ocr.fecha_emision_factura(texto) is None


class TestNumeroConUnDigitoMalLeido:
    """FERCA (rechazada N.º 125 del 22/12/2026): el escaneo leyó «No 4136549683» y la autorización da 4136649683. La
    factura se descartaba por no tener número y faltaban Q1,136.00."""
    FERCA = ("Folio de FERCA, SOCIEDAD ANÓNIMA Factura Cambiaria Electrónica SERIE 923F028A NIT: 7269595 f@( No 4136549683 "
             "CONECTIVIDAD Fecha de Emision 17/12/2026 UUID: 923F028A-F690-43D3-AA9A-C3EF526F01/37 Serie Interna: Numero "
             "Inlerno: 923F028A 17-167547 Nombre CANELLA SOCIEDAD ANONIMA NIT 325619 Total en letras: UN MIL CIENTO "
             "IRIINTA Y SEIS QUETZALES EXACTOS TOTAL Q: 1.136 {0 Fecha de Certificación: 2026-12-17716.51.52-06.00")

    def test_usa_el_numero_de_la_autorizacion(self):
        assert ocr._numero_fel_con_un_digito_mal_leido(self.FERCA) == ("4136649683", "4136549683")

    def test_no_se_acepta_si_el_digito_distinto_esta_en_las_unidades_o_decenas(self):
        # Una letra mal leída en la autorización cambia las últimas cifras del número: no se sabe cuál es el bueno
        assert ocr._numero_fel_con_un_digito_mal_leido(self.FERCA.replace("4136549683", "4136649603")) is None

    def test_no_se_acepta_sin_la_serie_escrita_aparte(self):
        texto = self.FERCA.replace("SERIE 923F028A", "SERIE").replace("Inlerno: 923F028A", "Inlerno:")
        assert ocr._numero_fel_con_un_digito_mal_leido(texto) is None

    def test_la_factura_queda_con_el_numero_de_la_autorizacion_y_una_nota(self, bd, monkeypatch):
        oc = ("Canella, S.A. NIT: 32561-9 Orden de compra número : 47006905 Código de Proveedor : P000321 NIT: 726959-5 "
              "Nombre :FERCA SOCIEDAD ANONIMA BATERIA 12 VOLTIOS 9 AMPERIOS 1,136.00 TOTAL 1,136.00")
        paginas = {"OC-47006905.pdf": [oc], "1255_001.pdf": [self.FERCA]}
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        metadata = ocr.extract_metadata_from_documents([f"C:/t/{p}" for p in paginas])
        factura, = metadata["FacturasIndividuales"]
        assert factura["referencia"] == "4136649683"
        assert "se leyó 4136549683" in factura["nota"]
        assert metadata["FacturasSinNumero"] == []


class TestHojaDeContinuacion:
    """Disatel (rechazada N.º 126 del 22/12/2026): la factura de 3 hojas trae el total solo en la última, que repite
    la autorización pero no el número. Esa hoja se descartaba como «factura sin número» y el total quedaba en 0."""
    OC = ("Canella, S.A. NIT: 32561-9 Orden de compra número : 26014302 Código de Proveedor : P000123 NIT: 2981388-3 "
          "Nombre :CORPORACION DISATEL SA SERVICIO DE MONITOREO GPS 10,430.00 TOTAL 10,430.00")
    HOJAS = [("CORPORACIÓN DISATEL S.A. NIT: 2981388-321 FACTURA ELECTRÓNICA DOCUMENTO TRIBUTARIO ELECTRÓNICO UUID: "
              "SERIE: FECHA:9A173826-3C8E-4EDC-8B57-F5C51394C392 9A173826 22/12/2026NÚMERO MONEDA:1015959260 GTQ NIT: "
              "NOMBRE DEL CLIENTE: 325619 CANELLA, S.A. Cantidad Descripción Precio Unitario 1 MONITOREO GPS 250.00"),
             "1 MONITOREO GPS UNIDAD C172BLV GTQ 250.00 1 MONITOREO GPS UNIDAD C173BLV GTQ 250.00",
             ("No. transporte: C171BLVGTQ 250.00 GTQ 26.79 GTQ 250.00 Valor en Letras: DIEZ MIL CUATROCIENTOS TREINTA "
              "00/100 QUETZALES Tasa Referencia: 7.80 GTQ 1,117.50 GTQ 10,430.00 NO ACEPTAMOS CAMBIOS NI DEVOLUCIONES DE "
              "ESTA FACTURA DESPUES DE 5 DIAS DE RECIBIDA SUJETO A PAGOS TRIMESTRALES ISR página 1/1El presente "
              "documento tributario electrónico fue certificado por DIGIFACT SERVICIOS, SOCIEDAD ANONIMA (NIT 77454820) "
              "en fecha 2026-12-22T12:12:52. https://www.fegora.com/dtes/9A173826-3C8E-4EDC-8B57-F5C51394C392")]

    def test_la_ultima_hoja_completa_la_factura(self, bd, monkeypatch):
        paginas = {"OC-26014302.pdf": [self.OC], "FAC-1015959260.pdf": self.HOJAS}
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        metadata = ocr.extract_metadata_from_documents([f"C:/t/{p}" for p in paginas])
        factura, = metadata["FacturasIndividuales"]
        assert (factura["referencia"], factura["total_letras"]) == ("1015959260", 10430.0)
        assert "DIEZ MIL CUATROCIENTOS TREINTA" in ocr.texto_completo(factura)
        assert metadata["FacturasSinNumero"] == []

    def test_una_hoja_de_otro_pdf_no_es_continuacion(self, bd, monkeypatch):
        paginas = {"OC-26014302.pdf": [self.OC], "FAC-1015959260.pdf": self.HOJAS[:1], "OTRA.pdf": self.HOJAS[2:]}
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        metadata = ocr.extract_metadata_from_documents([f"C:/t/{p}" for p in paginas])
        assert "texto_continuacion" not in metadata["FacturasIndividuales"][0]

    # Disatel escaneada (rechazada N.º 169 del 28/12/2026): la última hoja no trae el número y su autorización salió
    # ilegible
    ESCANEADA = HOJAS[2].replace("https://www.fegora.com/dtes/9A173826-3C8E-4EDC-8B57-F5C51394C392",
                                 "https Ilrara fegora comldies/9A173826-3CBe <EDC *857-F5cS1394c392")

    def _leer(self, monkeypatch, paginas):
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        return ocr.extract_metadata_from_documents([f"C:/t/{p}" for p in paginas])

    def test_la_hoja_sin_numero_ni_autorizacion_sirve_para_confirmar_el_monto(self, bd, monkeypatch):
        metadata = self._leer(monkeypatch, {"OC-26014302.pdf": [self.OC],
                                            "FAC-1015959260.pdf": self.HOJAS[:2] + [self.ESCANEADA]})
        factura, = metadata["FacturasIndividuales"]
        assert "GTQ 10,430.00" in factura["texto_hoja_siguiente"]
        # No es seguro que sea la misma factura: no se le suma a su texto (receptor, fecha, total en letras)
        assert "texto_continuacion" not in factura and not factura.get("total_letras")
        assert metadata["FacturasSinNumero"] == []

    def test_con_una_oc_en_medio_la_hoja_no_sigue_a_la_factura(self, bd, monkeypatch):
        metadata = self._leer(monkeypatch, {"ESCANEO.pdf": [self.HOJAS[0], self.OC, self.ESCANEADA]})
        assert "texto_hoja_siguiente" not in metadata["FacturasIndividuales"][0]


class TestTotalConIva:
    """La factura trae escritos el monto que falta en la OC según SAP y su IVA (12/112)."""
    @pytest.mark.parametrize("texto, esperado", [
        ("Reterencia 7 80 GT01,117.50 GTQ 10,430.00 Nota:", True),     # Disatel, rechazada N.º 169 del 28/12/2026
        ("IVA 1117.50 TOTAL 10430.00", True),
        ("GTQ 10,430.00", False),                                       # sin su IVA
        ("GT01,117.50 GTQ 10,480.00", False),                           # el IVA junto a otro monto
        ("GT01,117.50 GTQ 10,430", False),                              # sin centavos
        ("IVA 1,123.39 TOTAL 10,430.00", False),                        # el IVA de otro monto
        ("", False),
    ])
    def test_monto_y_su_iva(self, texto, esperado):
        assert ocr.total_con_iva_confirma(texto, 10430.0) is esperado

    def test_sin_monto_esperado_no_confirma(self):
        assert ocr.total_con_iva_confirma("GT01,117.50 GTQ 10,430.00", 0) is False


class TestFacturaANombreDeOtro:
    """La factura debe estar a nombre de Canella. Tesorería hace la de otra empresa del grupo en esa empresa de STOD
    (MQ-1125, D-207…) y no la rechaza: dos a nombre de terceros tienen contraseña de Canella (A-96149, A-96213),
    pero el proveedor mandó después otra a nombre de Canella, que es la que SAP registró y pagó. Por eso el robot
    no la rechaza: la marca para que la contraseña no se cree sola (23/12/2026)."""
    # Water System Management a INVERCA (10/12/2026), como la de Claro del N.º 124 rechazado del 22/12/2026
    INVERCA = ("Factura WATER SYSTEM MANAGEMENT, SOCIEDAD ANONIMA NÚMERO DE AUTORIZACIÓN: Nit Emisor: 100005942 "
               "98DA8F09-636C-433B-B85A-DBCBADD4A97D WATER SYSTEM MANAGEMENT Serie: 98DA8F09 Número de DTE: 1668039483 "
               "17 AVENIDA B 0-66 COLONIA EL MAESTRO, zona 15, GUATEMALA Numero Acceso: NIT Receptor: 574872 Fecha y hora "
               "de emision: 10-dic-2026 14:12:06 Nombre Receptor: INVERCA, SOCIEDAD ANONIMA Moneda: GTQ")
    # El mismo trabajo facturado a otra empresa (Solución Técnica Industrial, factura 2520989952 del 23/11/2026)
    GRUPO_LOS_TRES = ("SOLUCION TECNICA INDUSTRIAL VICTOR MANUEL, IVOY CHICAS NIT: 29366836 Factura Cambiaria Electrónica "
                      "Serie: 470EC556 No.: 2520989952 NOMBRE: GRUPO LOS TRES GUATEMALA SOCIEDAD ANONIMA DIRECCIÓN: "
                      "Boulevard Liberacion 1-87 zona 9 NIT: 46516581 TOTAL Q 24,450.00 NÚMERO DE AUTORIZACIÓN: "
                      "470EC556-9643-4100-BB90-2DD92CBA3DB4 FECHA DE CERTIFICACIÓN. 2026-11-23T15:48:18-06:00")
    MAQUIPOS = ("Nombre: Dirección: NIT: Guatemala Serie: No.: Factura Electrónica D76CC91A 2006076171 MAQUINARIA Y "
                "EQUIPOS, S.A. 7 AVENIDA 8-86 ZONA 9 GUATEMALA, GUATEMALA 335924 DOCUMENTO TRIBUTARIO ELECTRÓNICO "
                "Autorización: D76CC91A-7794-4E5B-9C0A-1F2E3D4C5B6A")

    def test_receptor_etiquetado_de_otra_empresa_del_grupo(self):
        assert ocr.receptor_de_otro(self.INVERCA) == {"nit": "57487-2", "empresa_stod": "INVERCA",
                                                      "nombre": "Inverca, S.A."}

    def test_receptor_etiquetado_de_otro_nit(self):
        texto = self.INVERCA.replace("NIT Receptor: 574872", "NIT Receptor: 46516581")
        assert ocr.receptor_de_otro(texto) == {"nit": "4651658-1", "empresa_stod": None, "nombre": None}

    def test_sin_receptor_etiquetado_ni_canella_en_la_factura(self):
        assert ocr.receptor_de_otro(self.GRUPO_LOS_TRES) == {"nit": None, "empresa_stod": None, "nombre": None}
        assert ocr.receptor_de_otro(self.MAQUIPOS) == {"nit": "33592-4", "empresa_stod": "MAQUIPOS",
                                                       "nombre": "Maquinaria y Equipos, S.A."}

    @pytest.mark.parametrize("texto", [
        "Nit Emisor: 28416716 7CA27811-BA4E-4850-9AE8-B45D60419BEB NIT Receptor: 325619 Fecha y hora de emision",
        # El OCR leyó mal el último dígito
        "Nit Emisor: 28416716 7CA27811-BA4E-4850-9AE8-B45D60419BEB NIT Receptor: 32561-g Fecha y hora de emision",
        GRUPO_LOS_TRES.replace("GRUPO LOS TRES GUATEMALA SOCIEDAD ANONIMA", "CANELLA SOCIEDAD ANONIMA"),
        GRUPO_LOS_TRES.replace("NIT: 46516581", "NIT: 325619"),
        # Sin autorización FEL legible no se puede decir que no nombra a Canella: puede ser un escaneo malo
        "FACTURA No. 12345 NOMBRE: GRUPO LOS TRES GUATEMALA TOTAL Q 100.00",
    ])
    def test_factura_a_nombre_de_canella(self, texto):
        assert ocr.receptor_de_otro(texto) is None

    def test_la_lectura_marca_la_factura(self, bd, monkeypatch):
        oc = ("Canella, S.A. NIT: 32561-9 Orden de compra número : 26013992 Código de Proveedor : P002423 NIT: "
              "2936683-6 Nombre :VICTOR MANUEL IVOY CHICAS HERRAMIENTAS 24,450.00 TOTAL 24,450.00")
        paginas = {"OC-26013992.pdf": [oc], "FAC-2520989952.pdf": [self.GRUPO_LOS_TRES]}
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        metadata = ocr.extract_metadata_from_documents([f"C:/t/{p}" for p in paginas])
        factura, = metadata["FacturasIndividuales"]
        assert factura["referencia"] == "2520989952" and factura["receptor_otro"]["nit"] is None

    def test_en_la_oc_de_otra_empresa_no_se_compara_con_canella(self, bd, monkeypatch):
        oc = ("VESA Vehículos Económicos, S.A. Orden de compra número : 26013992 Código de Proveedor : P002423 NIT: "
              "2936683-6 Nombre :VICTOR MANUEL IVOY CHICAS HERRAMIENTAS 24,450.00 TOTAL 24,450.00")
        paginas = {"OC-26013992.pdf": [oc], "FAC-2520989952.pdf": [self.GRUPO_LOS_TRES]}
        monkeypatch.setattr(ocr, "_extract_pages_from_pdf", lambda ruta, ilegibles=None: paginas[ruta.split("/")[-1]])
        metadata = ocr.extract_metadata_from_documents([f"C:/t/{p}" for p in paginas])
        assert "receptor_otro" not in metadata["FacturasIndividuales"][0]
