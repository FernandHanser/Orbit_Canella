"""Cartera de Tesorería: solo se hacen contraseñas de los gerentes del panel de Autorizadores (Excel de
Tesorería). OC de gerentes fuera de la cartera se rechazan sin aviso; empleados nuevos se asignan desde el panel (esas pruebas están en tests/test_contrasenas.py).
BD temporal; STOD y SAP simulados."""
import json
from datetime import datetime
from types import SimpleNamespace

import pytest

import app.modulos.contrasenas.robot.correo as es

CARTERA = "JUAN PEREZ - COMPRAS"
OTRO = "DOUGLAS MALDONADO - TALLER CENTRAL - SANTA FE"


def _mapear(bd, persona, gerente=CARTERA):
    from app.modulos.contrasenas.models import Autorizador
    bd.session.add(Autorizador(persona=persona, gerente=gerente))
    bd.session.commit()


def _stod(realizada_por, sugerido):
    """SAP dice quién hizo la OC 100; STOD sugiere `sugerido` (o None) por su historial."""
    llamadas = []

    def autorizador_sugerido(ocs, id_empresa):
        llamadas.append(list(ocs))
        return sugerido
    return SimpleNamespace(
        empresa_stod=lambda empresa: {"Id_Empresa": 1},
        datos_ocs_sap=lambda ocs, id_empresa: {"100": {"total": 50.0, "realizada_por": realizada_por, "centros": {}}},
        autorizador_sugerido=autorizador_sugerido, llamadas=llamadas)


def _historial(nombre, veces=9, total=10):
    return {"codigo": 155, "nombre": nombre, "fuente": "historial", "realizador": "x", "veces": veces, "total": total}


def _md():
    return {"Empresa": "CANELLA, S.A.", "NIT": "1", "OrdenCompra": "100", "OCTotales": {"100": 50.0}}


FACTURAS = [{"referencia": "F1", "total": "50", "orden_compra": "100", "nit_emisor": "COINCIDE"}]


class TestFueraDeCartera:
    def test_gerente_del_historial_fuera_de_la_cartera_se_rechaza_sin_aviso(self, bd):
        _mapear(bd, "Ursula Morales")
        md = _md()
        es._completar_con_sap(md, _stod("Compras - Bryan Carrera", _historial(OTRO, 997, 1000)))
        assert md["FueraDeCarteraPorOC"]["100"]["gerente"] == OTRO
        por_oc = es._conciliar_por_oc(md, FACTURAS, "PROV", "Q", simular=True)
        assert por_oc["100"]["resultado"].estado == "FUERA_DE_CARTERA"
        r = es._armar_registro_grupo(["100"], por_oc, "Q")
        assert r["estado"] == "Rechazada" and r["tipo_notificacion"] is None and "FUERA DE CARTERA" in r["missing_str"]
        assert es._avisos_del_registro(dict(r, ocs=["100"]), por_oc, md) == []

    def test_gerente_del_historial_en_la_cartera_no_se_rechaza(self, bd):
        _mapear(bd, "Ursula Morales")
        md = _md()
        es._completar_con_sap(md, _stod("Compras - Julissa Gomez", _historial("Juan Perez - Compras")))
        assert md["FueraDeCarteraPorOC"] == {}
        assert es._conciliar_por_oc(md, FACTURAS, "PROV", "Q", simular=True)["100"]["resultado"].estado == "COMPLETO_ACEPTADO"

    def test_historial_repartido_no_se_rechaza(self, bd):
        """Ha usado varios gerentes (menos del 80% con uno): lo decide quien valida."""
        _mapear(bd, "Ursula Morales")
        md = _md()
        es._completar_con_sap(md, _stod("Compras - Julissa Gomez", _historial(OTRO, 6, 10)))
        assert md["FueraDeCarteraPorOC"] == {}

    def test_sin_historial_no_se_rechaza(self, bd):
        _mapear(bd, "Ursula Morales")
        md = _md()
        es._completar_con_sap(md, _stod("Compras - Julissa Gomez", None))
        assert md["FueraDeCarteraPorOC"] == {}

    def test_empleado_del_panel_no_consulta_el_historial(self, bd):
        _mapear(bd, "Ursula Morales")
        md, stod = _md(), _stod("COMPRAS - Ursula Morales", _historial(OTRO))
        es._completar_con_sap(md, stod)
        assert md["FueraDeCarteraPorOC"] == {} and stod.llamadas == []

    def test_unidad_de_stod_fuera_de_la_cartera_se_rechaza(self, bd):
        _mapear(bd, "Ursula Morales")
        md = _md()
        sugerido = {"codigo": 155, "nombre": OTRO, "fuente": "unidad", "realizador": "x",
                    "departamento": "Taller", "unidad": "TALLER CENTRAL - SANTA FE"}
        es._completar_con_sap(md, _stod("TALLER - Kevin Soto", sugerido))
        assert "TALLER CENTRAL" in md["FueraDeCarteraPorOC"]["100"]["detalle"]

    def test_panel_vacio_no_rechaza_nada(self, bd):
        md = _md()
        es._completar_con_sap(md, _stod("Compras - Bryan Carrera", _historial(OTRO, 10, 10)))
        assert md["FueraDeCarteraPorOC"] == {}

    def test_varias_oc_una_fuera_rechaza_la_contrasena(self, bd):
        md = {"NIT": "1", "OrdenCompra": "100", "OCTotales": {"100": 50.0, "200": 10.0},
              "FueraDeCarteraPorOC": {"200": {"gerente": OTRO, "realizador": "x", "detalle": "historial"}}}
        fac = FACTURAS + [{"referencia": "F2", "total": "10", "orden_compra": "200", "nit_emisor": "COINCIDE"}]
        por_oc = es._conciliar_por_oc(md, fac, "PROV", "Q", simular=True)
        r = es._armar_registro_grupo(["100", "200"], por_oc, "Q")
        assert r["estado"] == "Rechazada" and r["estado_final"] == "FUERA_DE_CARTERA" and r["tipo_notificacion"] is None


class TestEmisionAutomatica:
    def test_gerente_que_no_salio_del_panel_queda_manual(self):
        from app.modulos.contrasenas.reglas import tipo_emision
        propuesta = {"estado": "LISTA", "lineas": [{"orden_compra": "1", "referencia": "F1", "verificacion": "FEL"}],
                     "encabezado": {"condiciones_ocs": [["1", "30 dias"]], "cuentas_ocs": [["1", ["1"]]],
                                    "realizado_por": "Compras - Julissa Gomez"}}
        tipo, motivo = tipo_emision(propuesta)
        assert tipo == "MANUAL" and "Julissa Gomez" in motivo
        propuesta["encabezado"].pop("realizado_por")
        assert tipo_emision(propuesta)[0] == "AUTOMATICA"
