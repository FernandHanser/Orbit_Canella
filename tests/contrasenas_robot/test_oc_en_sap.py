"""Número de OC confirmado con SAP. #7435 (APYP): la capa de texto del escáner decía 26414154 y la OC es la 26014154;
ORBIT siguió con la leída y solo avisó que faltaba la condición de pago. Ahora la OC se corrige con SAP si hay una
sola posible, se bloquea si no está vigente en SAP y se vuelve a comprobar justo antes de grabar."""
from types import SimpleNamespace

import pytest

from app.modulos.contrasenas import consulta, reglas
from app.modulos.contrasenas.robot import correo as es

from .test_contrasena_propuesta import armar, factura, tipos

LEIDA, CORRECTA = "26414154", "26014154"


def _md():
    return {"Empresa": "CANELLA, S.A.", "NIT": "5027087-7", "OrdenCompra": LEIDA, "OCTotales": {LEIDA: 560.0},
            "OCsSinTotal": [], "AutorizadorPorOC": {LEIDA: "Jose Luis Nuñez - REPUESTOS"},
            "RealizadoPorOC": {LEIDA: "REPUESTOS - Jocelin Celeste Mejia"},
            "PaginasPorOC": {LEIDA: [{"idx": 0, "tipo": "FAC", "ref": "1200440730"}, {"idx": 1, "tipo": "OC", "ref": None}]},
            "FacturasIndividuales": [{"referencia": "1200440730", "total": "560.00", "orden_compra": LEIDA}]}


def _sap(abiertas, existentes=None, estado=None):
    """SAP simulado: OC vigentes (datos_ocs_sap), OC que existen aunque estén anuladas y OC abiertas del proveedor."""
    existentes = existentes or {CORRECTA: {"total": 560.0, "realizada_por": "REPUESTOS - Jocelin Celeste Mejia",
                                           "centros": {}, "nit_proveedor": "5027087-7", "condicion_pago": "30 dias"}}
    llamadas = []

    def abiertas_de(nit, id_empresa):
        llamadas.append(nit)
        return abiertas
    return SimpleNamespace(empresa_stod=lambda empresa: {"Id_Empresa": 1},
                           datos_ocs_sap=lambda ocs, id_empresa: {oc: d for oc, d in existentes.items() if oc in ocs},
                           estado_ocs_sap=lambda ocs, id_empresa: {oc: d for oc, d in (estado or {}).items() if oc in ocs},
                           ocs_abiertas_de_proveedor_sap=abiertas_de, autorizador_sugerido=lambda ocs, e: None,
                           llamadas=llamadas)


class TestCorreccionConSap:
    def test_oc_mal_leida_se_corrige_con_la_unica_posible(self, bd):
        md = _md()
        es._completar_con_sap(md, _sap([{"oc": CORRECTA, "total": 560.0}, {"oc": "26014155", "total": 100.0},
                                        {"oc": "26099999", "total": 560.0}]))
        assert md["OrdenCompra"] == CORRECTA and md["OCsCorregidasSAP"] == {CORRECTA: LEIDA}
        assert set(md["OCTotales"]) == set(md["AutorizadorPorOC"]) == set(md["PaginasPorOC"]) == {CORRECTA}
        assert md["FacturasIndividuales"][0]["orden_compra"] == CORRECTA
        assert md["OCsNoEnSAP"] == {} and CORRECTA in md["DatosSAP"]
        assert md["RealizadoPorOC"][CORRECTA] == "REPUESTOS - Jocelin Celeste Mejia"   # ya de SAP

    @pytest.mark.parametrize("abiertas", [
        [{"oc": CORRECTA, "total": 560.0}, {"oc": "26414155", "total": 560.0}],   # dos posibles: no se adivina
        [{"oc": CORRECTA, "total": 561.0}],                                       # otro total
        [{"oc": "26014157", "total": 560.0}],                                     # dos dígitos distintos
        [],
    ])
    def test_sin_una_sola_posible_no_se_corrige_y_queda_bloqueada(self, bd, abiertas):
        md = _md()
        es._completar_con_sap(md, _sap(abiertas))
        assert md["OrdenCompra"] == LEIDA and "OCsCorregidasSAP" not in md
        assert md["OCsNoEnSAP"] == {LEIDA: "no existe"}

    def test_oc_anulada_no_se_corrige(self, bd):
        # #6954: la OC 37001397 se leyó bien pero está anulada en SAP
        md = _md()
        sap = _sap([{"oc": CORRECTA, "total": 560.0}], estado={LEIDA: {"anulada": True, "nit_proveedor": "5027087-7"}})
        es._completar_con_sap(md, sap)
        assert md["OCsNoEnSAP"] == {LEIDA: "anulada"} and md["OrdenCompra"] == LEIDA and sap.llamadas == []

    def test_sin_total_leido_usa_el_de_sus_facturas(self, bd):
        md = _md()
        md["OCTotales"], md["OCsSinTotal"] = {}, [LEIDA]
        es._completar_con_sap(md, _sap([{"oc": CORRECTA, "total": 560.0}]))
        assert md["OCsCorregidasSAP"] == {CORRECTA: LEIDA} and md["OCsSinTotal"] == [CORRECTA]
        assert md["OCTotales"] == {CORRECTA: 560.0}   # el total de SAP para la OC sin total leído

    def test_si_sap_no_responde_la_busqueda_sigue_como_antes(self, bd):
        md = _md()
        sap = _sap([])
        sap.estado_ocs_sap = lambda ocs, e: (_ for _ in ()).throw(RuntimeError("SAP caído"))
        es._completar_con_sap(md, sap)
        assert md["OrdenCompra"] == LEIDA and md["OCsNoEnSAP"] == {LEIDA: "no existe"}

    def test_oc_que_si_esta_en_sap_no_cambia(self, bd):
        md = _md()
        es._renombrar_oc(md, LEIDA, CORRECTA)
        sap = _sap([{"oc": "26014155", "total": 560.0}])
        es._completar_con_sap(md, sap)
        assert md["OCsNoEnSAP"] == {} and "OCsCorregidasSAP" not in md and sap.llamadas == []


def _rearmar(stod, extra):
    """Propuesta de la OC leída (si quedó sin SAP) o de la corregida, con la fecha de cheque provisional de STOD."""
    from app.modulos.contrasenas.robot import propuesta as cs
    oc = LEIDA if extra.get("OCsNoEnSAP") or not extra else CORRECTA
    registro = {"estado": "Aceptada", "ocs": [oc], "facturas": [factura(oc=oc)], "autorizador": "JUAN PEREZ - COMPRAS"}
    metadata = {"Empresa": "CANELLA, S.A.", "NIT": "5596357-9", **extra}
    datos = {"nit": "5596357-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123",
             "fecha_cheque": "2026-12-11", "condiciones_pago": 30, "forma_pago": "BI-TRANSF-GTQ",
             "origen_condiciones": "stod", "fecha_recibido": "2026-12-10"}
    return cs.armar_contrasena_propuesta(registro, metadata, datos, stod)


class TestPropuesta:
    @pytest.mark.parametrize("motivo, texto", [("no existe", "no existe en SAP"), ("anulada", "anulada en SAP")])
    def test_oc_que_no_esta_vigente_en_sap_bloquea_con_el_motivo_real(self, stod_falso, motivo, texto):
        p = _rearmar(stod_falso(), {"OCsNoEnSAP": {LEIDA: motivo}, "DatosSAP": {}})
        assert p["estado"] == "BLOQUEADA" and "oc_sap" in tipos(p, "bloqueo")
        assert any(texto in a["mensaje"] and LEIDA in a["mensaje"] for a in p["alertas"])
        assert not any("condición de pago" in a["mensaje"] for a in p["alertas"])   # ya no es lo que falta

    def test_oc_corregida_queda_solo_como_aviso(self, stod_falso):
        p = _rearmar(stod_falso(), {"OCsNoEnSAP": {}, "OCsCorregidasSAP": {CORRECTA: LEIDA},
                                    "DatosSAP": {CORRECTA: {"condicion_pago": "30 dias"}}})
        assert p["estado"] == "LISTA" and tipos(p) == ["oc_corregida"] and tipos(p, "info") == ["oc_corregida"]
        assert [l["orden_compra"] for l in p["lineas"]] == [CORRECTA]
        assert p["encabezado"]["condiciones_ocs"] == [[CORRECTA, "30 dias"]]

    def test_sin_consulta_a_sap_sigue_la_alerta_de_condicion(self, stod_falso):
        # SAP no respondió al leer el correo: no se sabe si la OC existe; se revisa la fecha de cheque como antes
        p = _rearmar(stod_falso(), {})
        assert "oc_sap" not in tipos(p) and any("condición de pago" in a["mensaje"] for a in p["alertas"])


class TestCandadoAntesDeGrabar:
    @pytest.mark.parametrize("ocs_sap, texto", [
        ({}, "no existe en SAP"),
        ({"42017333": {"anulada": True, "nit_proveedor": "5596357-9"}}, "anulada en SAP"),
        ({"42017333": {"anulada": False, "nit_proveedor": "9383257-5"}}, "otro proveedor"),
    ])
    def test_oc_no_vigente_o_de_otro_proveedor_bloquea(self, stod_falso, ocs_sap, texto):
        p = armar(stod_falso())
        stod = stod_falso()
        stod.ocs_sap = ocs_sap
        vigente = consulta.revalidar_en_stod(p, stod)
        assert vigente["estado"] == "BLOQUEADA" and any(texto in a["mensaje"] for a in vigente["alertas"])

    @pytest.mark.parametrize("nit", ["5596357-9", "55963579", ""])
    def test_oc_vigente_del_proveedor_pasa(self, stod_falso, nit):
        stod = stod_falso()
        stod.ocs_sap = {"42017333": {"anulada": False, "nit_proveedor": nit}}
        assert consulta.revalidar_en_stod(armar(stod_falso()), stod)["estado"] == "LISTA"

    def test_revalidar_no_duplica_el_bloqueo(self, stod_falso):
        stod = stod_falso()
        stod.ocs_sap = {}
        una = consulta.revalidar_en_stod(armar(stod_falso()), stod)
        assert tipos(consulta.revalidar_en_stod(una, stod)).count("oc_sap") == 1


@pytest.mark.parametrize("a, b, esperado", [
    ("26414154", "26014154", True), ("26414154", "26414154", False), ("26414154", "26014155", False),
    ("2641415", "26414154", False),
])
def test_un_digito_distinto(a, b, esperado):
    assert es._un_digito_distinto(a, b) is esperado


def test_alertas_oc_en_sap_sin_nit_no_compara_proveedor():
    estado = {"1": {"anulada": False, "nit_proveedor": "9383257-5"}}
    assert reglas.alertas_oc_en_sap(["1"], estado) == []
