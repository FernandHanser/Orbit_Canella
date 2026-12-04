"""Fecha de cheque: días de crédito de la condición de pago de la OC en SAP (consulta, no OCR), viernes de pago y feriados."""
from datetime import date

import pytest

from app.modulos.contrasenas.robot import propuesta as cs


@pytest.mark.parametrize("texto, dias", [
    ("30 DÍAS", 30), ("30 dias", 30), ("15 días", 15), ("8 días", 8), ("120 días", 120), ("60 DIAS", 60),
    ("0", 0), ("CONTADO", 0),
    ("ANTICIPO CONTADO", 0), ("ANULACION-CONTADO", 0),
    ("tramite de cheque", None), ("Contrato Mantenimiento", None), ("", None), (None, None),
])
def test_dias_de_condicion(texto, dias):
    assert cs.dias_de_condicion(texto) == dias


@pytest.mark.parametrize("recibido, dias, esperado", [
    (date(2026, 11, 19), 30, date(2026, 12, 25)),   # sábado 19/12 -> viernes 25/12
    (date(2026, 11, 20), 0, date(2026, 11, 20)),    # contado un viernes: ese mismo viernes
    (date(2026, 11, 21), 0, date(2026, 11, 27)),
    (date(2026, 11, 9), 15, date(2026, 11, 27)),
])
def test_viernes_de_pago(recibido, dias, esperado):
    assert cs.viernes_de_pago(recibido, dias) == esperado


@pytest.mark.parametrize("fecha, nombre", [
    (date(2026, 12, 25), "Navidad"), (date(2026, 4, 3), "Semana Santa"), (date(2027, 3, 26), "Semana Santa"),
    (date(2026, 9, 15), "Día de la Independencia"), (date(2026, 12, 18), None),
    (date(2031, 8, 15), "Virgen de la Asunción (Ciudad de Guatemala)"),   # viernes

])
def test_feriados(fecha, nombre):
    assert cs.feriado(fecha) == nombre


def armar(stod, datos_sap=None, ocs=("34015401",), **comprobante):
    registro = {"estado": "Aceptada", "ocs": list(ocs), "autorizador": "JUAN PEREZ - COMPRAS",
                "facturas": [{"referencia": "3434692805", "total": "1,100.00", "orden_compra": ocs[0], "moneda": "Q",
                              "nit_emisor": "COINCIDE"}]}
    metadata = {"Empresa": "CANELLA, S.A.", "NIT": "5596357-9", "DatosSAP": datos_sap or {}}
    datos = {"nit": "5596357-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123", "forma_pago": "BI-TRANSF-GTQ",
             "fecha_cheque": "2026-11-20", "condiciones_pago": "CONTADO", "forma_pago": "BI-TRANSF-GTQ",
             "fecha_recibido": "2026-11-19", "origen_condiciones": "stod", **comprobante}
    return cs.armar_contrasena_propuesta(registro, metadata, datos, stod)


def alertas_fecha(p):
    return [a["mensaje"] for a in p["alertas"] if a["tipo"] == "fecha_cheque"]


class TestFechaSegunSAP:
    def test_caso_34015401_usa_los_30_dias_de_sap_y_avisa_navidad(self, stod_falso):
        # La OC es de 30 días en SAP y el proveedor en STOD es CONTADO: antes salió el viernes 20/11
        p = armar(stod_falso(), {"34015401": {"condicion_pago": "30 DÍAS"}})
        assert p["encabezado"]["fecha_cheque"] == "2026-12-25" and p["encabezado"]["condiciones_pago"] == "30 DÍAS"
        assert any("Navidad" in m for m in alertas_fecha(p)) and p["estado"] == "REVISAR"

    def test_sin_sap_y_con_stod_pide_confirmar(self, stod_falso):
        p = armar(stod_falso())
        assert p["encabezado"]["fecha_cheque"] == "2026-11-20"
        assert any("No se encontró la condición de pago de la OC en SAP" in m for m in alertas_fecha(p))

    def test_condiciones_distintas_usa_la_de_mas_dias(self, stod_falso):
        p = armar(stod_falso(), {"1": {"condicion_pago": "15 días"}, "2": {"condicion_pago": "30 dias"}}, ocs=("1", "2"),
                  fecha_recibido="2026-11-16")
        assert p["encabezado"]["fecha_cheque"] == "2026-12-18" and p["encabezado"]["condiciones_pago"] == "30 dias"
        assert any("distintas" in m for m in alertas_fecha(p))

    def test_condicion_sin_dias_pide_confirmar(self, stod_falso):
        p = armar(stod_falso(), {"34015401": {"condicion_pago": "tramite de cheque"}})
        assert any("no indica días" in m for m in alertas_fecha(p))

    def test_contado_en_sap(self, stod_falso):
        p = armar(stod_falso(), {"34015401": {"condicion_pago": "CONTADO"}}, fecha_recibido="2026-11-16")
        assert p["encabezado"]["fecha_cheque"] == "2026-11-20" and alertas_fecha(p) == []
