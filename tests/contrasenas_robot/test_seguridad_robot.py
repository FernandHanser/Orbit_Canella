"""Candados del robot (de tests/unitarias/test_seguridad.py del prototipo): sin correos ni cambios en el buzón
mientras estén apagados, avisos al proveedor y OC ya pagadas. Los candados de STOD (solo SELECT y grabación solo en
pruebas) están en tests/test_contrasenas.py."""
import pytest


@pytest.mark.parametrize("valor, esperado", [("log", "log"), ("", "log"), ("PRODUCCION ", "produccion"),
                                             ("produción", "log"), ("otro", "log"), ("prueba", "prueba")])
def test_modo_desconocido_cuenta_como_log(monkeypatch, valor, esperado):
    from app.modulos.contrasenas import configuracion
    monkeypatch.setenv("CONTRASENAS_NOTIFICACIONES_MODO", valor)
    assert configuracion.leer_avisos().modo == esperado


def test_todo_apagado_por_defecto():
    from app.modulos.contrasenas import configuracion
    a = configuracion.leer_avisos()
    assert (a.modo, a.avisos_proveedor, a.enviar_contrasena_proveedor) == ("log", frozenset(), False)


def test_no_se_marca_como_leido_si_esta_apagado():
    from app.modulos.contrasenas.robot.correo import _marcar_leido

    class BuzonQueNoDebeUsarse:
        def marcar_leido(self, msg_id):
            raise AssertionError("no debía marcar el correo")
    assert _marcar_leido(BuzonQueNoDebeUsarse(), "id") is False


def test_aviso_de_documentos_incompletos(app):
    from app.modulos.contrasenas.robot.avisos import aviso_documentos_incompletos
    with app.app_context():
        aviso = aviso_documentos_incompletos("Factura 123", "10/11/2026", ["Orden de compra", "Factura"])
    assert aviso["asunto"].endswith("(Ref: Factura 123)")
    assert "Orden de compra" in aviso["html"] and "32561-9" in aviso["html"] and "cid:logo_canella" in aviso["html"]


def test_aviso_de_duplicados(app):
    from app.modulos.contrasenas.robot.avisos import aviso_duplicados
    with app.app_context():
        aviso = aviso_duplicados("Contraseña OC 23002555", "10/11/2026 12:26",
                                 [{"factura": "3005236781", "oc": "23002555", "contrasena": "A-87799"},
                                  {"factura": "987973934", "oc": "23002556", "contrasena": None}])
    assert aviso["asunto"].endswith("(Ref: Contraseña OC 23002555)")
    assert "no será aceptado" in aviso["html"] and "A-87799" in aviso["html"] and "En trámite" in aviso["html"]
    assert "cid:logo_canella" in aviso["html"]


def test_aviso_de_documentos_incompletos_texto(app):
    from app.modulos.contrasenas.robot.avisos import aviso_documentos_incompletos
    with app.app_context():
        aviso = aviso_documentos_incompletos("Solicitud", "06/11/2026 10:00", ["Orden de Compra"])
    assert "no puede generarse" in aviso["html"] and "todos los documentos adjuntos en un solo correo" in aviso["html"]
    assert "omita este correo" in aviso["html"] and "seguimiento correspondiente" in aviso["html"]


@pytest.mark.parametrize("activos, destinatario", [
    (set(), "proveedor@ejemplo.com"),                       # por defecto: ningún aviso activo
    ({"duplicados"}, "noreply@infile.com.gt"),              # facturador electrónico
    ({"duplicados"}, "contabilidad.qa@canella.com.gt"),      # personal de Canella
])
def test_avisos_al_proveedor_no_se_envian(monkeypatch, activos, destinatario):
    from types import SimpleNamespace
    from dataclasses import replace
    from app.modulos.contrasenas.robot import avisos as notificacion_service, correo as email_service
    monkeypatch.setattr(email_service, "_avisos", replace(email_service._avisos, avisos_proveedor=frozenset(activos)))
    monkeypatch.setattr(notificacion_service, "enviar_aviso",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("no debía enviar")))
    registro = SimpleNamespace(notificacion=None)
    email_service._avisar_proveedor(registro, destinatario, "duplicados", [{"factura": "1", "oc": "2"}], "Asunto", None)
    assert registro.notificacion is None


@pytest.mark.parametrize("tipo, filas, texto", [
    ("monto", [["43004295", "680.40", "1,357.01", "+676.61"]], "+676.61"),
    ("facturas_repetidas", [["34014680", "112.50", "1866483161, 233325737"]], "solo la factura vigente"),
    ("documentos_pendientes",[["44022450", "27,801.56", "8,736.00", "19,065.56"]], "cuando tengamos todos los documentos"),
    ("nit", [["4034481066", "16459407678-4", "45028681", "7766727-1"]], "16459407678-4"),
    ("ilegible", [["1634_001.pdf (página 2)"]], "1634_001.pdf"),
    ("falta_factura", [["18000675", "13,990.00"]], "18000675"),
    ("oc_otro_proveedor", [["44022444", "COMITE FESTIVAL DE LAS FLORES", "10495226-1"]], "FESTIVAL"),
    ("documentos_en_imagen", [["ORDENDECOMPRACANELLA20261216_10461705.png"]], "deben enviarse en PDF"),
])
def test_avisos_por_motivo(app, tipo, filas, texto):
    from app.modulos.contrasenas.robot.avisos import AVISOS, aviso_proveedor
    with app.app_context():
        aviso = aviso_proveedor(tipo, "Solicitud de contraseña", "06/11/2026 10:00", filas)
    assert AVISOS[tipo]["titulo"] in aviso["asunto"] and texto in aviso["html"]
    assert "no puede generarse" in aviso["html"] and "cid:logo_canella" in aviso["html"]


def test_avisos_del_registro_detecta_cada_motivo():
    from types import SimpleNamespace as N
    from app.modulos.contrasenas.robot.correo import _avisos_del_registro
    por_oc = {
        "1": {"total": 100, "facturas": [{"total": "150.00"}], "resultado": N(estado="SOBREMONTO")},
        "2": {"total": 50, "facturas": [{"referencia": "F2", "nit_emisor": "NO_COINCIDE", "nit_emisor_leido": "999"}],
              "resultado": N(estado="NIT_NO_COINCIDE")},
        "3": {"total": 70, "facturas": [], "resultado": N(estado="SIN_FACTURA")},
        "4": {"total": 10, "facturas": [{"total": "10"}], "resultado": N(estado="SIN_FACTURA")},
        # Caso 10 (liquidación de placas): la factura cubre solo una parte de la OC
        "5": {"total": 27801.56, "facturas": [{"total": "8,736.00"}], "resultado": N(estado="PENDIENTE_COMPLEMENTO")},
        # Caso 12 (ASEMED #115): factura de septiembre anulada con nota de crédito + la nueva de noviembre
        "6": {"total": 112.50, "facturas": [{"referencia": "1866483161", "total": "112.50"},
                                            {"referencia": "233325737", "total": "112.50"}],
              "resultado": N(estado="SOBREMONTO")},
    }
    metadata = {"NIT": "111-1", "ProveedorPorOC": {"1": {"nit": "111-1", "nombre": "YO"}, "2": {"nit": "1111", "nombre": "YO"},
                                                   "3": {"nit": "111-1", "nombre": "YO"}, "4": {"nit": "222-2", "nombre": "OTRO"},
                                                   "5": {"nit": "111-1", "nombre": "YO"}, "6": {"nit": "111-1", "nombre": "YO"}}}
    registro = {"estado": "Rechazada", "ocs": ["1", "2", "3", "4", "5", "6"]}
    avisos = dict(_avisos_del_registro(registro, por_oc, metadata))
    assert avisos["monto"] == [["1", "100.00", "150.00", "+50.00"]]       # solo el sobremonto
    assert avisos["documentos_pendientes"] == [["5", "27,801.56", "8,736.00", "19,065.56"]]
    assert avisos["facturas_repetidas"] == [["6", "112.50", "1866483161, 233325737"]]
    assert avisos["nit"] == [["F2", "999", "2", "1111"]]
    assert avisos["falta_factura"] == [["3", "70.00"]]
    assert avisos["oc_otro_proveedor"] == [["4", "OTRO", "222-2"]]      # la OC 4 no se avisa además como "falta factura"
    assert _avisos_del_registro(dict(registro, estado="Aceptada"), por_oc, metadata) == []


@pytest.mark.parametrize("totales, esperado", [
    (["112.50", "112.50"], "FACTURAS REPETIDAS: 1866483161, 233325737"),   # caso 12: refacturación o doble cobro
    (["112.50", "50.00"], "SOBREMONTO: Excede en Q50.00"),                  # una sola por el total: sobremonto normal
    (["100.00", "62.50"], "SOBREMONTO: Excede en Q50.00"),
])
def test_dos_facturas_por_el_total_de_la_oc_se_rechazan_con_motivo_claro(totales, esperado):
    from decimal import Decimal
    from app.modulos.contrasenas.robot.conciliador import ResultadoConciliacion
    from app.modulos.contrasenas.robot.correo import _armar_registro
    facturas = [{"referencia": r, "total": t} for r, t in zip(["1866483161", "233325737"], totales)]
    facturado = sum(Decimal(t) for t in totales)
    resultado = ResultadoConciliacion("SOBREMONTO", facturado, Decimal("112.50") - facturado, "")    # OC de Q112.50
    r = _armar_registro("34014680", "SOBREMONTO", resultado, facturas, [], "Q")
    assert r["estado"] == "Rechazada" and r["missing_str"].startswith(esperado)
    if esperado.startswith("FACTURAS"):
        assert "solo la factura vigente" in r["mensaje_notificacion"]


class _StodConAnticipos:
    def __init__(self, anticipos):
        self.anticipos = anticipos

    def empresa_stod(self, nombre):
        return {"Id_Empresa": 1}

    def anticipos_de_ocs(self, ocs, id_empresa):
        return self.anticipos


def _registro_aceptado():
    from datetime import datetime
    por_oc = {"34015318": {"total": 2537.62, "facturas": [{"referencia": "996679211"}]}}
    return {"estado": "Aceptada", "estado_final": "COMPLETO_ACEPTADO", "ocs": ["34015318"]}, por_oc, datetime(2026, 11, 11)


def test_oc_pagada_en_sap_entra_rechazada():
    from decimal import Decimal
    from app.modulos.contrasenas.robot.correo import _avisos_del_registro, _rechazar_si_ya_pagada
    registro, por_oc, fecha = _registro_aceptado()
    stod = _StodConAnticipos({"34015318": [{"DocNum": 272950, "DocTotal": Decimal("2537.62"), "DocDate": fecha}]})
    r = _rechazar_si_ya_pagada(registro, por_oc, {}, stod, "Q")
    assert r["estado"] == "Rechazada" and r["estado_final"] == "OC_PAGADA" and "272950" in r["missing_str"]
    assert _avisos_del_registro(r, por_oc, {}) == [("oc_pagada", [["34015318", "996679211", "Q2,537.62", "11/11/2026"]])]


def test_anticipo_parcial_no_cambia_el_registro():
    from decimal import Decimal
    from app.modulos.contrasenas.robot.correo import _rechazar_si_ya_pagada
    registro, por_oc, fecha = _registro_aceptado()
    stod = _StodConAnticipos({"34015318": [{"DocNum": 1, "DocTotal": Decimal("1000"), "DocDate": fecha}]})
    assert _rechazar_si_ya_pagada(registro, por_oc, {}, stod, "Q") is registro


def test_aviso_oc_pagada_es_informativo(app):
    from app.modulos.contrasenas.robot.avisos import aviso_proveedor
    with app.app_context():
        aviso = aviso_proveedor("oc_pagada", "OC 34015318", "11/11/2026", [["34015318", "996679211", "Q2,537.62", "11/11/2026"]])
    assert "ya fue pagada" in aviso["html"] and "No es necesario realizar ninguna otra gestión" in aviso["html"]
    assert "no puede generarse" not in aviso["html"] and "Qué debe hacer" not in aviso["html"]


# --- Candados de servidor de las tres operaciones que escriben en STOD -----------------------------------------


@pytest.mark.parametrize("imagenes, esperado", [
    (["ORDENDECOMPRACANELLA20261216_10461705.png"], ("documentos_en_imagen", [["ORDENDECOMPRACANELLA20261216_10461705.png"]])),
    ([], ("documentos_incompletos", ["Orden de Compra"])),
])
def test_falta_la_oc_y_vino_una_imagen_adjunta_se_pide_en_pdf(imagenes, esperado):
    # #7735 (Galma): la OC venía en PNG; decirle «falta la orden de compra» lo confunde porque sí la mandó
    from app.modulos.contrasenas.robot.correo import _avisos_del_registro
    registro = {"estado": "Rechazada", "ocs": ["OC_DESCONOCIDA"], "faltantes": ["Orden de Compra"]}
    assert _avisos_del_registro(registro, {}, {"ImagenesAdjuntas": imagenes}) == [esperado]
