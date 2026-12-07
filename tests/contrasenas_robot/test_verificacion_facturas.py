"""Verificación del número de cada factura antes de crear la contraseña: Número de Autorización FEL, registro en
SAP, hojas con dos facturas FEL, facturas emparejadas por monto y lo grabado en STOD. STOD/SAP simulados."""
import pytest

from app.modulos.contrasenas import consulta, reglas
from app.modulos.contrasenas.robot import propuesta as cs
from app.modulos.contrasenas.robot import ocr
from tests.contrasenas_robot.test_contrasena_propuesta import armar, factura, tipos

# E1E694B4-4063-49B4-... -> bloques 2 y 3 = 0x406349B4 = 1080248756
FEL_A = "Número de Autorización: E1E694B4-4063-49B4-A1B2-C3D4E5F6A7B8"
FEL_B = "Número de Autorización: 6F6893B3-FEDD-43E5-A1E6-950AF0E7761F"


class TestNumeroVerificadoFel:
    def test_la_autorizacion_da_el_mismo_numero(self):
        assert ocr._numero_verificado_fel(f"Serie E1E694B4 Número 1080248756 {FEL_A}", "1080248756")

    def test_la_autorizacion_da_otro_numero(self):
        # Globustek #5343: una letra mal leída da otro número; no se da por comprobado
        assert not ocr._numero_verificado_fel(FEL_A, "1080248757")

    def test_sin_autorizacion_no_se_comprueba(self):
        assert not ocr._numero_verificado_fel("FACTURA Número 1080248756", "1080248756")
        assert not ocr._numero_verificado_fel(FEL_A, None)

    def test_letras_imposibles_del_escaneo(self):
        # El escaneo lee O por 0 en el bloque 2: "4O63" se corrige a 4063
        assert ocr._numero_verificado_fel("E1E694B4-4O63-49B4-A1B2-C3D4E5F6A7B8", "1080248756")

    def test_numero_con_el_anio_adelante(self):
        assert ocr._numero_verificado_fel(FEL_A, "20261080248756")


class TestDocumentosFel:
    def test_una_autorizacion_leida_dos_veces_es_un_documento(self):
        # Texto del PDF + segunda lectura de la línea FEL con dos letras distintas
        texto = FEL_A + " relectura E1E694B4-4063-49B4-A1B2-C3D4E5F6A7B8 E1E694B4-4063-4984-A1B2-C3D4E5F6A7B8"
        assert len(ocr._documentos_fel(texto)) == 1

    def test_dos_facturas_en_la_hoja(self):
        assert len(ocr._documentos_fel(FEL_A + " ... " + FEL_B)) == 2

    def test_sin_autorizacion(self):
        assert ocr._documentos_fel("FACTURA 123") == []


class TestPropuesta:
    def test_factura_comprobada_por_fel(self, stod_falso):
        p = armar(stod_falso(), facturas=[factura(numero_verificado=True)])
        assert p["lineas"][0]["verificacion"] == "FEL"

    def test_hoja_con_dos_facturas_fel(self, stod_falso):
        p = armar(stod_falso(), facturas=[factura(documentos_fel=2)])
        assert "documentos" in tipos(p, "revisar")

    def test_factura_descartada_con_razon_solo_informa(self, stod_falso):
        # #7201: la factura vieja escondida en el PDF se descartó porque la OC nombra la correcta
        descartada = [{"numero": "3732228655", "fecha": "2021-09-29", "razon": "la OC nombra otra factura"}]
        p = armar(stod_falso(), facturas=[factura(numero_verificado=True, documentos_fel=1, fel_descartadas=descartada)])
        assert "documentos" not in tipos(p, "revisar") and "documentos" in tipos(p, "info")
        info = next(a["mensaje"] for a in p["alertas"] if a["tipo"] == "documentos")
        assert "3732228655 del 29/09/2021" in info and "la OC nombra otra factura" in info

    def test_sin_autorizacion_legible_y_sin_sap(self, stod_falso):
        p = armar(stod_falso(), facturas=[factura(autorizacion_legible=False)])
        assert "fel" in tipos(p, "revisar") and p["lineas"][0]["verificacion"] is None

    def test_facturas_anteriores_al_cambio_no_se_marcan(self, stod_falso):
        p = armar(stod_falso(), facturas=[factura()])
        assert "fel" not in tipos(p)

    def _stod_con_sap(self, stod_falso, registradas):
        stod = stod_falso()
        stod.facturas_sap = {"42017333": registradas}
        return stod

    def test_sap_con_el_mismo_numero_y_monto_la_verifica(self, stod_falso):
        stod = self._stod_con_sap(stod_falso, [{"numero": "123456", "serie": None, "total": 1120.0, "texto": "A-123456"}])
        p = armar(stod, facturas=[factura(autorizacion_legible=False)])
        assert p["lineas"][0]["verificacion"] == "SAP" and "fel" not in tipos(p) and "sap" not in tipos(p)
        p = armar(stod, facturas=[factura(numero_verificado=True)])
        assert p["lineas"][0]["verificacion"] == "FEL y SAP"

    def test_sap_con_otro_numero_por_el_mismo_monto(self, stod_falso):
        # #398 / #5836: en SAP la factura de esa OC y monto tiene otro número
        stod = self._stod_con_sap(stod_falso, [{"numero": "3587063870", "serie": None, "total": 1120.0,
                                                "texto": "2F704045-3587063870"}])
        p = armar(stod, facturas=[factura(numero_verificado=True)])
        alerta = next(a for a in p["alertas"] if a["tipo"] == "sap")
        assert alerta["nivel"] == "revisar" and "3587063870" in alerta["mensaje"]
        assert p["lineas"][0]["verificacion"] == "FEL"

    def test_sap_con_el_mismo_numero_y_otro_monto(self, stod_falso):
        stod = self._stod_con_sap(stod_falso, [{"numero": "123456", "serie": None, "total": 1000.0, "texto": "123456"}])
        p = armar(stod, facturas=[factura()])
        assert "sap" in tipos(p, "revisar") and p["lineas"][0]["verificacion"] is None

    def test_sin_factura_en_sap_no_dice_nada(self, stod_falso):
        stod = self._stod_con_sap(stod_falso, [{"numero": "999", "serie": None, "total": 50.0, "texto": "999"}])
        assert "sap" not in tipos(armar(stod, facturas=[factura()]))

    def test_si_sap_no_responde_sigue(self, stod_falso):
        stod = stod_falso()

        def falla(ocs, id_empresa):
            raise RuntimeError("SAP no responde")
        stod.facturas_sap_de_ocs = falla
        p = armar(stod, facturas=[factura(numero_verificado=True)])
        assert p["lineas"][0]["verificacion"] == "FEL" and "stod" not in tipos(p)


class TestEmparejamiento:
    def test_factura_por_monto_con_otra_oc_del_mismo_total(self):
        # #980 / #1868: dos OC por el mismo total y facturas que no dicen de cuál son
        facturas = [factura("111", "1,928.57", "46003186", vinculo="monto"),
                    factura("222", "1,928.57", "46003187", vinculo="documento")]
        alertas = cs._alertas_de_emparejamiento(facturas, {"OCTotales": {"46003186": 1928.57, "46003187": 1928.57}})
        assert [a["referencia"] for a in alertas] == ["111"] and "46003187" in alertas[0]["mensaje"]

    def test_factura_que_nombra_su_oc_no_se_marca(self):
        facturas = [factura("111", "100", "1", vinculo="documento")]
        assert cs._alertas_de_emparejamiento(facturas, {"OCTotales": {"1": 100.0, "2": 100.0}}) == []

    def test_por_monto_sin_otra_oc_igual(self):
        facturas = [factura("111", "100", "1", vinculo="monto")]
        assert cs._alertas_de_emparejamiento(facturas, {"OCTotales": {"1": 100.0, "2": 250.0}}) == []


class TestGrabadoEnStod:
    @pytest.mark.parametrize("grabado, validado, igual", [
        (("A1B2C3D4-123", 100, 42017333), (" a1b2c3d4-123 ", "100.00", "42017333"), True),
        (("123", 100.004, 1), ("123", 100, 1), True),
        (("123", 100, 1), ("124", 100, 1), False),
        (("123", 100, 1), ("123", 100.01, 1), False),
        (("123", 100, 1), ("123", 100, 2), False),
    ])
    def test_linea_comparable(self, grabado, validado, igual):
        from app.modulos.contrasenas.stod_escritura import _linea_comparable
        assert (_linea_comparable(*grabado) == _linea_comparable(*validado)) == igual


class TestFacturasCruzadas:
    """#980 / #1009: números bien leídos, pero cada factura quedó con la OC de la otra. SAP dice cuál es de cuál."""

    def _armar(self, stod, facturas, ocs, oc_totales):
        registro = {"estado": "Aceptada", "ocs": list(ocs), "facturas": facturas, "autorizador": "JUAN PEREZ - COMPRAS"}
        metadata = {"Empresa": "CANELLA, S.A.", "NIT": "5596357-9", "OCTotales": oc_totales}
        datos = {"nit": "5596357-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123", "forma_pago": "BI-TRANSF-GTQ",
                 "fecha_cheque": "2026-12-11"}
        return cs.armar_contrasena_propuesta(registro, metadata, datos, stod)

    def _sap(self, stod_falso, registradas):
        stod = stod_falso()
        stod.facturas_sap = registradas
        return stod

    def test_cruzadas_en_la_misma_contrasena_se_corrigen_con_sap(self, stod_falso):
        stod = self._sap(stod_falso, {
            "17000379": [{"numero": "3137555082", "serie": None, "total": 500.0, "texto": "897C0760-3137555082"}],
            "17000380": [{"numero": "691028537", "serie": None, "total": 500.0, "texto": "170B4B6B-691028537"}]})
        facturas = [factura("3137555082", "500.00", "17000380", numero_verificado=True),
                    factura("691028537", "500.00", "17000379", numero_verificado=True)]
        p = self._armar(stod, facturas, ["17000379", "17000380"], {"17000379": 500.0, "17000380": 500.0})
        assert {l["referencia"]: l["orden_compra"] for l in p["lineas"]} == {"3137555082": "17000379",
                                                                              "691028537": "17000380"}
        assert all(l["verificacion"] == "FEL y SAP" for l in p["lineas"])
        cruzadas = [a for a in p["alertas"] if a["tipo"] == "sap"]
        assert len(cruzadas) == 2 and all(a["nivel"] == "revisar" and "se pasó a la OC" in a["mensaje"] for a in cruzadas)
        # No se confunde con "otro número por el mismo monto"
        assert not any("está registrada con el número" in a["mensaje"] for a in p["alertas"])
        assert reglas.parametros_stod(p, "ROBOT")["p2"][0]["@OrdenCompra"] in (17000379, 17000380)

    def test_oc_de_otra_contrasena_del_correo_solo_avisa(self, stod_falso):
        stod = self._sap(stod_falso, {
            "20005021": [{"numero": "1441941273", "serie": None, "total": 800.0, "texto": "379FF53A-1441941273"}]})
        facturas = [factura("1441941273", "800.00", "20005024", numero_verificado=True)]
        p = self._armar(stod, facturas, ["20005024"], {"20005024": 800.0, "20005021": 800.0})
        assert p["lineas"][0]["orden_compra"] == "20005024"
        alerta = next(a for a in p["alertas"] if a["tipo"] == "sap")
        assert "otra contraseña" in alerta["mensaje"] and "20005021" in alerta["mensaje"]


class TestAutorizacionPartida:
    """#6066 (Kemik): el PDF parte la autorización en dos renglones: "C75A399C-6454-48B8-9293- 1038C355838E"."""
    TEXTO = ("No. Autorización:C75A399C 1683245240 2026-12-01T09:55:24.823-06:00 2026-12-01T09:55:25.042 "
             "C75A399C-6454-48B8-9293- 1038C355838E Datos del emisor")

    def test_se_reconoce_y_comprueba_el_numero(self):
        assert ocr._tiene_autorizacion_fel(self.TEXTO)
        assert ocr._numero_verificado_fel(self.TEXTO, "1683245240")
        assert ocr._numero_de_autorizacion(self.TEXTO) == "1683245240"
        assert len(ocr._documentos_fel(self.TEXTO)) == 1

    def test_la_serie_se_confirma(self):
        assert ocr._leer_serie_dte("Serie: C75A399C " + self.TEXTO, "1683245240") == ("C75A399C", True)


class TestNitEmisorEnImagen:
    """#6057 (Eco Tecnología Ambiental): el encabezado con el NIT del emisor es una imagen dentro del PDF digital."""
    TEXTO = "Canella S.A. 7a ave 8-65 zona 4 32561-9 INFILE, SOCIEDAD ANONIMA NIT: 12521337 Verificar DTE en SAT"

    def test_el_ocr_de_la_hoja_confirma_el_nit(self, monkeypatch):
        monkeypatch.setattr(ocr, "_ocr_de_pagina", lambda pdf, idx: "ECO TECNOLOGIA AMBIENTAL NIT Emisor: 5690058-9")
        assert ocr._nit_emisor_de_la_hoja(self.TEXTO, "5690058-9", "f.pdf", 0)[0] == "COINCIDE"

    def test_otro_nit_leido_por_ocr_no_cambia_nada(self, monkeypatch):
        monkeypatch.setattr(ocr, "_ocr_de_pagina", lambda pdf, idx: "NIT Emisor: 7777777-7")
        assert ocr._nit_emisor_de_la_hoja(self.TEXTO, "5690058-9", "f.pdf", 0)[0] == "ILEGIBLE"

    def test_si_el_texto_ya_trae_el_nit_no_se_hace_ocr(self, monkeypatch):
        def no_llamar(pdf, idx):
            raise AssertionError("no debe hacer OCR")
        monkeypatch.setattr(ocr, "_ocr_de_pagina", no_llamar)
        assert ocr._nit_emisor_de_la_hoja("NIT: 5690058-9 " + self.TEXTO, "5690058-9", "f.pdf", 0)[0] == "COINCIDE"

    def test_si_falla_el_ocr_queda_como_estaba(self, monkeypatch):
        def falla(pdf, idx):
            raise RuntimeError("poppler")
        monkeypatch.setattr(ocr, "_ocr_de_pagina", falla)
        assert ocr._nit_emisor_de_la_hoja(self.TEXTO, "5690058-9", "f.pdf", 0)[0] == "ILEGIBLE"
