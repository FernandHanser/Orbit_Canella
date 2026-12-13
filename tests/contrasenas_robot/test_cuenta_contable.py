"""Cuenta contable de la OC (Tesorería, 11/12/2026): 1 y 5 se crean solas todo el mes; 2 la revisa siempre Tesorería;
6 se crea sola hasta el último día de emisión automática del mes; las demás se rechazan en el panel sin aviso.
BD temporal; STOD y SAP simulados."""
from datetime import date
from types import SimpleNamespace

import pytest

import app.modulos.contrasenas.robot.correo as es
from app.modulos.contrasenas import reglas
from app.modulos.contrasenas.robot import propuesta as cs


@pytest.mark.parametrize("dia, limite", [
    (date(2026, 11, 30), None),                  # antes de diciembre de 2026 no hay límite
    (date(2026, 12, 1), date(2026, 12, 18)),     # diciembre de 2026: el 18
    (date(2026, 12, 31), date(2026, 12, 18)),
    (date(2027, 1, 5), date(2027, 1, 22)),       # el 23 es sábado: viernes 22
    (date(2027, 5, 2), date(2027, 5, 21)),       # el 23 es domingo: viernes 21
    (date(2027, 2, 10), date(2027, 2, 23)),      # el 23 es martes
    (date(2027, 4, 30), date(2027, 4, 23)),      # el 23 es viernes
    (date(2027, 12, 1), date(2027, 12, 23)),     # desde 2027, diciembre sigue la regla del 23
])
def test_ultimo_dia_automatico_cuenta_6(dia, limite):
    assert reglas.ultimo_dia_automatico_cuenta_6(dia) == limite


class TestMotivoPorCuenta:
    @pytest.mark.parametrize("digito", ["1", "5"])
    @pytest.mark.parametrize("recibido", ["2026-12-01", "2026-12-31", "2027-01-30"])
    def test_1_y_5_todo_el_mes(self, digito, recibido):
        assert reglas.motivo_por_cuenta([["100", [digito]]], recibido) is None

    @pytest.mark.parametrize("recibido", ["2026-12-01", "2027-01-02"])
    def test_2_siempre_la_revisa_tesoreria(self, recibido):
        motivo = reglas.motivo_por_cuenta([["100", ["2"]]], recibido)
        assert "OC 100" in motivo and "empieza con 2" in motivo and "todo el mes" in motivo

    @pytest.mark.parametrize("recibido, automatica", [
        ("2026-12-18", True), ("2026-12-19", False), ("2026-12-31", False),
        ("2027-01-22", True), ("2027-01-23", False),     # el 23 es sábado
        ("2027-02-23", True), ("2027-02-24", False),
        ("2027-05-21", True), ("2027-05-22", False),     # el 23 es domingo
    ])
    def test_6_hasta_el_ultimo_dia_automatico(self, recibido, automatica):
        motivo = reglas.motivo_por_cuenta([["100", ["6"]]], recibido)
        assert (motivo is None) == automatica
        if not automatica:
            assert "empieza con 6" in motivo and "Tesorería la revisa" in motivo

    def test_6_sin_fecha_del_correo_no_se_crea_sola(self):
        assert "no se sabe cuándo llegó el correo" in reglas.motivo_por_cuenta([["100", ["6"]]], None)

    @pytest.mark.parametrize("digitos", [["3"], ["4"], ["7"], ["8"], [""], []])
    def test_cuenta_no_admitida(self, digitos):
        assert "no es 1, 2, 5 ni 6" in reglas.motivo_por_cuenta([["100", digitos]], "2026-12-01")

    def test_oc_con_varias_cuentas_manda_la_mas_estricta(self):
        """Telefacsimil: una OC con líneas de cuenta 1 y 2 no se parte; la revisa Tesorería."""
        assert "empieza con 2" in reglas.motivo_por_cuenta([["100", ["1", "2"]]], "2026-12-01")
        assert "empieza con 6" in reglas.motivo_por_cuenta([["100", ["1", "6"]]], "2026-12-20")
        assert reglas.motivo_por_cuenta([["100", ["1", "6"]]], "2026-12-10") is None

    def test_una_oc_estricta_hace_manual_toda_la_contrasena(self):
        motivo = reglas.motivo_por_cuenta([["100", ["1"]], ["200", ["2"]]], "2026-12-01")
        assert "OC 200" in motivo and "OC 100" not in motivo


class TestTipoEmision:
    def propuesta(self, cuentas, recibido="2026-12-10", ocs=("100",)):
        e = {"condiciones_ocs": [[oc, "30 dias"] for oc in ocs], "fecha_recepcion": recibido}
        if cuentas is not None:
            e["cuentas_ocs"] = cuentas
        return {"estado": "LISTA", "encabezado": e,
                "lineas": [{"orden_compra": oc, "referencia": f"F{oc}", "verificacion": "FEL"} for oc in ocs]}

    def test_cuenta_6_dentro_del_plazo_es_automatica(self):
        assert reglas.tipo_emision(self.propuesta([["100", ["6"]]]))[0] == "AUTOMATICA"

    def test_cuenta_6_despues_del_plazo_queda_pendiente(self):
        tipo, motivo = reglas.tipo_emision(self.propuesta([["100", ["6"]]], recibido="2026-12-19"))
        assert tipo == "MANUAL" and "18/12/2026" in motivo

    def test_cuenta_2_queda_pendiente(self):
        assert reglas.tipo_emision(self.propuesta([["100", ["2"]]]))[0] == "MANUAL"

    def test_propuesta_sin_cuentas_pide_recalcular(self):
        tipo, motivo = reglas.tipo_emision(self.propuesta(None))
        assert tipo == "MANUAL" and "Recalcular" in motivo

    def test_oc_sin_cuenta_en_sap_queda_pendiente(self):
        p = self.propuesta([["100", ["1"]]], ocs=("100", "200"))
        assert reglas.tipo_emision(p) == ("MANUAL", "No se encontró en SAP la cuenta contable de la OC 200.")

    def test_las_condiciones_de_pago_se_revisan_antes(self):
        p = self.propuesta([["100", ["1"]]])
        p["encabezado"]["condiciones_ocs"] = [["100", "CONTADO"]]
        assert reglas.tipo_emision(p) == ("MANUAL", "Condición de pago OC 100: CONTADO.")


class TestPropuestaGuardaLasCuentas:
    def armar(self, stod, datos_sap, recibido="2026-12-19"):
        registro = {"estado": "Aceptada", "ocs": ["100"], "autorizador": "JUAN PEREZ - COMPRAS",
                    "facturas": [{"referencia": "123456", "total": "1,000.00", "orden_compra": "100", "moneda": "Q",
                                  "nit_emisor": "COINCIDE"}]}
        metadata = {"Empresa": "CANELLA, S.A.", "NIT": "5596357-9", "DatosSAP": datos_sap}
        datos = {"nit": "5596357-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123",
                 "forma_pago": "BI-TRANSF-GTQ", "fecha_cheque": "2026-12-25", "condiciones_pago": "30 dias",
                 "fecha_recibido": recibido, "origen_condiciones": "stod"}
        return cs.armar_contrasena_propuesta(registro, metadata, datos, stod)

    def test_guarda_cuentas_y_fecha_del_correo(self, stod_falso):
        p = self.armar(stod_falso(), {"100": {"condicion_pago": "30 dias", "cuentas": {"6": 900.0, "1": 100.0}}})
        assert p["encabezado"]["cuentas_ocs"] == [["100", ["1", "6"]]]
        assert p["encabezado"]["fecha_recepcion"] == "2026-12-19"

    def test_oc_sin_datos_de_sap_no_inventa_cuenta(self, stod_falso):
        p = self.armar(stod_falso(), {})
        assert p["encabezado"]["cuentas_ocs"] == []


def _stod(cuentas):
    return SimpleNamespace(
        empresa_stod=lambda empresa: {"Id_Empresa": 1},
        datos_ocs_sap=lambda ocs, id_empresa: {"100": {"total": 50.0, "realizada_por": "", "centros": {},
                                                       "cuentas": cuentas}},
        autorizador_sugerido=lambda ocs, id_empresa: None)


FACTURAS = [{"referencia": "F1", "total": "50", "orden_compra": "100", "nit_emisor": "COINCIDE"}]


class TestCuentaNoAdmitida:
    def _md(self):
        return {"Empresa": "CANELLA, S.A.", "NIT": "1", "OrdenCompra": "100", "OCTotales": {"100": 50.0}}

    @pytest.mark.parametrize("cuentas, no_admitidas", [
        ({"3": 50.0}, ["3"]), ({"1": 40.0, "7": 10.0}, ["7"]), ({"": 50.0}, [""]),
        ({"1": 50.0}, None), ({"2": 20.0, "5": 20.0, "6": 10.0}, None),
    ])
    def test_sap_marca_las_cuentas_que_no_tramita_tesoreria(self, bd, cuentas, no_admitidas):
        md = self._md()
        es._completar_con_sap(md, _stod(cuentas))
        assert md["CuentaNoAdmitidaPorOC"].get("100") == no_admitidas

    def test_se_rechaza_en_el_panel_sin_avisar_al_proveedor(self, bd):
        md = self._md()
        es._completar_con_sap(md, _stod({"4": 50.0}))
        por_oc = es._conciliar_por_oc(md, FACTURAS, "PROV", "Q", simular=True)
        assert por_oc["100"]["resultado"].estado == "CUENTA_NO_ADMITIDA"
        r = es._armar_registro_grupo(["100"], por_oc, "Q")
        assert r["estado"] == "Rechazada" and r["estado_final"] == "CUENTA_NO_ADMITIDA"
        assert r["tipo_notificacion"] is None and "CUENTA CONTABLE NO ADMITIDA (que empieza con 4)" in r["missing_str"]
        assert es._avisos_del_registro(dict(r, ocs=["100"]), por_oc, md) == []

    def test_una_oc_no_admitida_rechaza_la_contrasena(self, bd):
        md = {"NIT": "1", "OrdenCompra": "100", "OCTotales": {"100": 50.0, "200": 10.0},
              "CuentaNoAdmitidaPorOC": {"200": ["8"]}}
        fac = FACTURAS + [{"referencia": "F2", "total": "10", "orden_compra": "200", "nit_emisor": "COINCIDE"}]
        por_oc = es._conciliar_por_oc(md, fac, "PROV", "Q", simular=True)
        assert por_oc["100"]["resultado"].estado == "COMPLETO_ACEPTADO"
        r = es._armar_registro_grupo(["100", "200"], por_oc, "Q")
        assert r["estado"] == "Rechazada" and r["estado_final"] == "CUENTA_NO_ADMITIDA" and r["tipo_notificacion"] is None
