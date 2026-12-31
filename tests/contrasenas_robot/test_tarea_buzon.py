"""Tarea ``revisar_buzon`` de punta a punta (spec 005, T5): buzón, STOD y OCR simulados, carpeta temporal y la tarea
corriendo como en el Programador de tareas (``ejecutar_tarea``)."""
import base64
import json
import os
from dataclasses import replace
from datetime import date, datetime
from types import SimpleNamespace

import pytest

from app.core.ejecuciones import ejecutar_tarea
from app.extensions import db
from app.modulos.contrasenas import configuracion, reglas, tareas, views
from app.modulos.contrasenas.models import CorreoProcesado, FacturaAcumulada, Solicitud
from app.modulos.contrasenas.robot import correo

from .conftest import StodFalso

PDF = b"%PDF-1.4 " + b"x" * 20000


def _mensaje(i, adjuntos=True):
    return {"id": f"ID-{i}", "internetMessageId": f"<m{i}@prov>", "subject": f"Contraseña OC {i}",
            "receivedDateTime": "2026-12-02T16:00:00Z", "hasAttachments": adjuntos, "isRead": False,
            "from": {"emailAddress": {"address": "ventas@proveedor.com"}}}


def _adjunto(nombre, contenido=PDF, tipo="application/pdf"):
    return {"@odata.type": "#microsoft.graph.fileAttachment", "name": nombre, "contentType": tipo, "isInline": False,
            "size": len(contenido), "contentBytes": base64.b64encode(contenido).decode()}


class BuzonFalso:
    buzon = "tesoreria@canella.test"

    def __init__(self, mensajes, adjuntos=None):
        self.mensajes, self.por_id, self.leidos = list(mensajes), adjuntos or {}, []

    def mensajes_desde(self, desde_utc):
        return list(self.mensajes)

    def adjuntos(self, msg_id):
        return self.por_id.get(msg_id, [_adjunto("OC-1.pdf")])

    def es_automatico(self, msg_id):
        return False

    def marcar_leido(self, msg_id):
        self.leidos.append(msg_id)
        return True


def _metadata(pdfs, oc="1"):
    """Lo que devolvería el OCR: una OC de Q100 con su factura F<oc>, en el primer PDF."""
    return {"NIT": "5596357-9", "OrdenCompra": oc, "FacturaReferencia": f"F{oc}", "Empresa": "CANELLA, S.A.",
            "Autorizador": "JUAN PEREZ - COMPRAS", "OCTotales": {oc: 100.0},
            "FacturasIndividuales": [{"referencia": f"F{oc}", "total": "100.00", "orden_compra": oc, "nit_emisor": "COINCIDE"}],
            "PaginasPorOC": {oc: [{"pdf": pdfs[0], "idx": 0, "tipo": "OC"}]}}


@pytest.fixture
def robot(app, tmp_path, monkeypatch):
    estado = SimpleNamespace(buzon=BuzonFalso([]), stod=StodFalso(), emitidas=[], falla_en=set(),
                             config=configuracion.ConfiguracionRobot(carpeta=str(tmp_path / "tramites"),
                                                                     owa_servidor="owa", owa_usuario="u",
                                                                     owa_contrasena="c", owa_correo="t@c"))
    monkeypatch.setattr(configuracion, "leer_robot", lambda: estado.config)
    monkeypatch.setattr(views, "fuente_stod", lambda: estado.stod)
    monkeypatch.setattr(tareas, "fuente_buzon", lambda config: estado.buzon)

    def leer(pdfs, recibido=None):
        import os
        oc = os.path.basename(pdfs[0]).split("-")[1].split(".")[0]
        if oc in estado.falla_en:
            raise RuntimeError("OCR falló")
        return _metadata(pdfs, oc)
    monkeypatch.setattr(correo, "extract_metadata_from_documents", leer)
    monkeypatch.setattr(correo, "_completar_con_sap", lambda metadata, stod: None)
    monkeypatch.setattr(tareas.emision, "emitir_si_corresponde",
                        lambda s, stod, config: estado.emitidas.append(s.msg_id) or "manual: prueba")
    return estado


def _correr(**parametros):
    r = ejecutar_tarea("contrasenas", "revisar_buzon", proceso="prueba", parametros=parametros or None)
    return SimpleNamespace(estado=r.estado, error=r.error, resultado=json.loads(r.resultado) if r.resultado else {})


def test_un_correo_nuevo_queda_registrado_con_su_carpeta_y_su_propuesta(robot, tmp_path):
    robot.buzon = BuzonFalso([_mensaje(1)])
    r = _correr()
    assert r.estado == "exito" and r.resultado["procesados"] == 1
    s = Solicitud.query.one()
    assert (s.msg_id, s.estado, s.estado_contrasena, s.ordenes_compra, s.facturas) == ("ID-1", "Aceptada", "PENDIENTE", "1", "F1")
    assert s.creado_en is not None and json.loads(s.propuesta)["lineas"][0]["referencia"] == "F1"
    # Como el prototipo: estado, empresa (sin el punto final), año, mes, día, NIT, gerente y OC
    assert s.carpeta == str(tmp_path / "tramites" / "Aceptadas" / "CANELLA, S.A" / "2026" / "12-Diciembre" / "02"
                            / "NIT-5596357-9" / "JUAN PEREZ - COMPRAS" / "OC-1")
    assert (tmp_path / "tramites" / s.carpeta / "OC-1.pdf").is_file()
    assert [c.msg_id for c in CorreoProcesado.query.all()] == ["ID-1"]
    assert [f.numero_factura for f in FacturaAcumulada.query.all()] == ["F1"]


def test_lo_ya_procesado_no_se_vuelve_a_tomar(robot):
    robot.buzon = BuzonFalso([_mensaje(1)])
    _correr()
    r = _correr()
    assert r.estado == "sin_cambios" and Solicitud.query.count() == 1


def test_otro_robot_ya_lo_tomo(robot):
    db.session.add(CorreoProcesado(msg_id="ID-1", internet_message_id="<otro>"))
    db.session.commit()
    robot.buzon = BuzonFalso([_mensaje(1)])
    assert _correr().estado == "sin_cambios" and Solicitud.query.count() == 0


def test_sin_pdf_se_ignora_y_queda_anotado(robot):
    robot.buzon = BuzonFalso([_mensaje(1, adjuntos=False), _mensaje(2)],
                             {"ID-2": [_adjunto("firma.png", tipo="image/png")]})
    r = _correr()
    assert r.resultado["ignorados"] == 2 and Solicitud.query.count() == 0
    assert {c.msg_id for c in CorreoProcesado.query.all()} == {"ID-1", "ID-2"}
    assert _correr().estado == "sin_cambios"


def test_la_factura_en_un_pdf_de_menos_de_10_kb_tambien_se_lee(robot, monkeypatch):
    # Gala, OC 43004138 (23/12/2026): su factura electrónica pesaba 7.6 KB y quedó rechazada por «falta la factura»
    leidos, leer = [], correo.extract_metadata_from_documents
    monkeypatch.setattr(correo, "extract_metadata_from_documents",
                        lambda pdfs, recibido=None: leidos.append([os.path.basename(p) for p in pdfs]) or leer(pdfs, recibido))
    robot.buzon = BuzonFalso([_mensaje(1)], {"ID-1": [_adjunto("OC-1.pdf"),
                                                      _adjunto("101421802 CANELLA C5A-273896.pdf", b"%PDF-1.4 " + b"x" * 7600),
                                                      _adjunto("vacio.pdf", b"")]})
    assert _correr().resultado["procesados"] == 1
    assert leidos == [["OC-1.pdf", "101421802 CANELLA C5A-273896.pdf"]]


def _de_un_dia_anterior(ident, estado, estado_contrasena):
    db.session.add(Solicitud(id=ident, msg_id=f"A{ident}", remitente="p@x.test", asunto="Trámite",
                             recibido=datetime(2026, 12, 1, 15), estado=estado, estado_contrasena=estado_contrasena))


def test_cada_corrida_pasa_a_hoy_lo_que_sigue_en_tramite(robot):
    _de_un_dia_anterior(1, "Aceptada", "PENDIENTE"), _de_un_dia_anterior(2, "Rechazada", "RECHAZADA")
    db.session.commit()
    r = _correr()
    assert r.estado == "exito" and r.resultado["pasadas_a_hoy"] == 1
    db.session.expire_all()
    assert {s.id: s.dia_trabajo for s in Solicitud.query} == {1: reglas.hoy_guatemala(), 2: date(2026, 12, 1)}
    assert _correr().estado == "sin_cambios"


def test_si_no_se_pueden_pasar_a_hoy_la_corrida_no_falla(robot, monkeypatch):
    _de_un_dia_anterior(1, "Aceptada", "PENDIENTE")
    db.session.commit()

    def falla(hoy):
        raise RuntimeError("base ocupada")
    monkeypatch.setattr(Solicitud, "pasar_pendientes_a", falla)
    r = _correr()
    assert r.estado == "sin_cambios" and r.resultado["pasadas_a_hoy"] == 0


def test_un_correo_que_falla_no_deja_nada_suyo_y_no_detiene_a_los_demas(robot):
    robot.buzon = BuzonFalso([_mensaje(1), _mensaje(2)], {"ID-1": [_adjunto("OC-1.pdf")], "ID-2": [_adjunto("OC-2.pdf")]})
    robot.falla_en = {"1"}
    r = _correr()
    assert r.estado == "advertencia" and r.resultado["con_error"] == 1 and r.resultado["procesados"] == 1
    assert [s.msg_id for s in Solicitud.query.all()] == ["ID-2"]
    assert [c.msg_id for c in CorreoProcesado.query.all()] == ["ID-2"]   # el que falló se reintenta después
    robot.falla_en = set()
    assert _correr().resultado["procesados"] == 1 and Solicitud.query.count() == 2


def test_cada_corrida_toma_hasta_el_lote(robot):
    robot.buzon = BuzonFalso([_mensaje(i) for i in range(1, 4)],
                             {f"ID-{i}": [_adjunto(f"OC-{i}.pdf")] for i in range(1, 4)})
    assert _correr(lote="2").resultado["procesados"] == 2
    assert _correr(lote="2").resultado["procesados"] == 1
    assert Solicitud.query.count() == 3


def test_emision_automatica_solo_si_esta_encendida(robot):
    robot.buzon = BuzonFalso([_mensaje(1)])
    _correr()
    assert robot.emitidas == []
    from dataclasses import replace
    robot.config = replace(robot.config, emision_automatica=True)
    robot.buzon = BuzonFalso([_mensaje(2)], {"ID-2": [_adjunto("OC-2.pdf")]})
    _correr()
    assert robot.emitidas == ["ID-2"]


def test_sin_credenciales_del_buzon_la_corrida_falla_con_un_mensaje_claro(robot):
    from dataclasses import replace
    robot.config = replace(robot.config, owa_contrasena="")
    r = _correr()
    assert r.estado == "error" and "CONTRASENAS_OWA_CONTRASENA" in (r.error or "")


def test_el_buzon_entrega_los_correos_como_el_prototipo():
    from app.modulos.contrasenas.buzon import BuzonOwa
    from exchangelib import UTC
    m = SimpleNamespace(id="X", message_id="<a@b>", subject="S", datetime_received=datetime(2026, 12, 2, 16, tzinfo=UTC),
                        has_attachments=True, is_read=False, sender=SimpleNamespace(email_address="p@x.com"))
    assert BuzonOwa._como_dict(m) == {"id": "X", "internetMessageId": "<a@b>", "subject": "S",
                                      "receivedDateTime": "2026-12-02T16:00:00Z", "hasAttachments": True, "isRead": False,
                                      "from": {"emailAddress": {"address": "p@x.com"}}}
    with pytest.raises(configuracion.ConfiguracionIncompleta, match="CONTRASENAS_OWA_SERVIDOR"):
        BuzonOwa(configuracion.ConfiguracionRobot(carpeta="x"))


class BuzonConCarpetas(BuzonFalso):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.movidos = []

    def carpeta(self, nombre):
        return f"carpeta:{nombre}"

    def mover(self, msg_id, destino):
        self.movidos.append((msg_id, destino))
        return True


def _generada(msg_id, estado="GENERADA"):
    db.session.add(Solicitud(msg_id=msg_id, remitente="p@x.com", asunto="s", recibido=datetime(2026, 12, 2),
                             estado="Aceptada", estado_contrasena=estado))
    db.session.commit()


def test_mover_generados_esta_apagado_por_defecto(robot):
    _generada("ID-9")
    robot.buzon = BuzonConCarpetas([])
    _correr()
    assert robot.buzon.movidos == [] and Solicitud.query.one().correo_movido is None


def test_mover_generados_espera_a_que_todas_sus_contrasenas_terminen(robot):
    from dataclasses import replace
    robot.config = replace(robot.config, mover_generados=True)
    _generada("ID-9")
    _generada("ID-8#OC-1")
    _generada("ID-8#OC-2", estado="PENDIENTE")
    robot.buzon = BuzonConCarpetas([])
    r = _correr()
    assert r.estado == "exito" and r.resultado["movidos"] == 1
    assert robot.buzon.movidos == [("ID-9", "carpeta:Contraseñas generadas")]
    assert db.session.get(Solicitud, 1).correo_movido.startswith("Movido ")


def test_los_correos_sin_pdf_no_cuentan_para_el_lote(robot):
    robot.buzon = BuzonFalso([_mensaje(i, adjuntos=False) for i in range(1, 8)] + [_mensaje(9)],
                             {"ID-9": [_adjunto("OC-9.pdf")]})
    r = _correr(lote="1")
    assert r.resultado["ignorados"] == 7 and r.resultado["procesados"] == 1


def _sin_oc_ni_factura(pdfs, recibido=None):
    """Lo que devuelve el OCR de una liquidación o una planilla: ninguna página es OC ni factura."""
    return {"NIT": "NIT_DESCONOCIDO", "OrdenCompra": "OC_DESCONOCIDA", "FacturaReferencia": "FACTURA_DESCONOCIDA",
            "Empresa": "EMPRESA_DESCONOCIDA", "Autorizador": "AUTORIZADOR_DESCONOCIDO", "OCTotales": {},
            "FacturasIndividuales": [], "FacturasSinNumero": [], "PaginasIlegibles": [],
            "PaginasPorOC": {None: [{"pdf": pdfs[0], "idx": 0, "tipo": "UNK"}]}}


class TestCorreoDeOtroTramite:
    """Tesorería, 13/12/2026: los correos de otros trámites (liquidaciones, IGSS, altas de proveedores) no se rechazan,
    no van al panel y no reciben ningún correo."""

    @pytest.fixture
    def otro(self, robot, monkeypatch):
        monkeypatch.setattr(correo, "extract_metadata_from_documents", _sin_oc_ni_factura)
        avisos = []
        monkeypatch.setattr(correo, "_avisar_proveedor", lambda *a, **k: avisos.append(a))
        robot.avisos = avisos
        return robot

    @pytest.mark.parametrize("asunto", ["ENTREGA CHEQUE LIQUIDACIÓN JUAN PEREZ", "PAGO PLANILLA IGSS OCTUBRE 2026",
                                        "RE: SOLICITUD DE CÓDIGO DE PROVEEDOR", None])
    def test_se_ignora_sin_panel_ni_aviso(self, otro, asunto):
        otro.buzon = BuzonFalso([dict(_mensaje(1), subject=asunto)], {"ID-1": [_adjunto("Voucher.pdf")]})
        r = _correr()
        assert r.resultado["ignorados"] == 1 and r.resultado["procesados"] == 0
        assert Solicitud.query.count() == 0 and otro.avisos == []
        assert [c.msg_id for c in CorreoProcesado.query.all()] == ["ID-1"]
        assert _correr().estado == "sin_cambios"

    @pytest.mark.parametrize("asunto", ["FACTURAS", "Facturación noviembre"])
    def test_hablar_de_facturas_sin_traer_oc_ni_factura_no_lo_hace_tramite(self, otro, asunto):
        """15/12/2026: antes se rechazaba y se avisaba; el buzón recibe muchas facturas de servicios sin OC."""
        otro.buzon = BuzonFalso([dict(_mensaje(1), subject=asunto)], {"ID-1": [_adjunto("scan.pdf")]})
        r = _correr()
        assert r.resultado["ignorados"] == 1 and Solicitud.query.count() == 0 and otro.avisos == []

    @pytest.mark.parametrize("asunto", ["Trámite de contraseña", "Solicitud de contraseña de pago"])
    def test_si_el_asunto_pide_una_contrasena_se_rechaza_como_antes(self, otro, asunto):
        otro.buzon = BuzonFalso([dict(_mensaje(1), subject=asunto)], {"ID-1": [_adjunto("scan.pdf")]})
        r = _correr()
        assert r.resultado["procesados"] == 1
        s = Solicitud.query.one()
        assert s.estado == "Rechazada" and s.motivo.startswith("Faltan documentos base")

    @pytest.mark.parametrize("remitente", ["anticipos@canella.test", "Anticipos@Canella.TEST"])
    def test_lo_que_manda_un_remitente_de_otro_tramite_se_ignora_aunque_traiga_oc_y_factura(self, robot, remitente):
        """Tesorería, 17/12/2026: los anticipos de Administración llegan con su OC y su factura, pero no son un
        trámite de contraseña. Ni se leen sus adjuntos."""
        robot.config = replace(robot.config, remitentes_otro_tramite=frozenset({"anticipos@canella.test"}))
        descargados = []
        robot.buzon.adjuntos = lambda msg_id: descargados.append(msg_id) or [_adjunto("OC-1.pdf")]
        robot.buzon.mensajes = [dict(_mensaje(1), subject="OC 1 - HONORARIOS RENOVACION",
                                     **{"from": {"emailAddress": {"address": remitente}}}), _mensaje(2)]
        r = _correr()
        assert r.resultado["ignorados"] == 1 and r.resultado["procesados"] == 1
        assert [s.msg_id for s in Solicitud.query.all()] == ["ID-2"] and descargados == ["ID-2"]
        assert {c.msg_id for c in CorreoProcesado.query.all()} == {"ID-1", "ID-2"}
        assert _correr().estado == "sin_cambios"

    @pytest.mark.parametrize("asunto", ["REVISION DE DOCUMENTOS ESCANEADOS PARA ANTICIPOS DE CANELLA / MAQUIPOS",
                                        "RV: Anticipo OC 46003311"])
    def test_un_anticipo_que_manda_alguien_de_canella_se_ignora_aunque_traiga_oc_y_factura(self, robot, asunto):
        """Tesorería, 21/12/2026: lgutierrez@ mandó un escaneo de anticipos (rechazadas N.º 113 a 117); las OC ya
        tenían su anticipo en SAP. No se puede ignorar por remitente porque también manda trámites normales."""
        descargados = []
        robot.buzon.adjuntos = lambda msg_id: descargados.append(msg_id) or [_adjunto("OC-1.pdf")]
        robot.buzon.mensajes = [dict(_mensaje(1), subject=asunto,
                                     **{"from": {"emailAddress": {"address": "LGutierrez@Canella.com.gt"}}}), _mensaje(2)]
        r = _correr()
        assert r.resultado["ignorados"] == 1 and r.resultado["procesados"] == 1
        assert [s.msg_id for s in Solicitud.query.all()] == ["ID-2"] and descargados == ["ID-2"]

    @pytest.mark.parametrize("remitente, asunto", [("ventas@proveedor.com", "Factura de anticipo OC 1"),
                                                   ("lgutierrez@canella.com.gt", "Contraseña OC 1")])
    def test_el_anticipo_de_un_proveedor_o_un_tramite_normal_de_canella_si_se_procesan(self, robot, remitente, asunto):
        robot.buzon.mensajes = [dict(_mensaje(1), subject=asunto, **{"from": {"emailAddress": {"address": remitente}}})]
        r = _correr()
        assert r.resultado["procesados"] == 1 and [s.msg_id for s in Solicitud.query.all()] == ["ID-1"]

    def test_no_cuenta_para_el_lote(self, otro, monkeypatch):
        def leer(pdfs, recibido=None):
            return _metadata(pdfs, "9") if "OC-9" in pdfs[0] else _sin_oc_ni_factura(pdfs)
        monkeypatch.setattr(correo, "extract_metadata_from_documents", leer)
        otro.buzon = BuzonFalso([dict(_mensaje(1), subject="Planilla IGSS"), _mensaje(9)], {"ID-1": [_adjunto("Voucher.pdf")], "ID-9": [_adjunto("OC-9.pdf")]})
        r = _correr(lote="1")
        assert r.resultado["ignorados"] == 1 and r.resultado["procesados"] == 1
        assert [s.msg_id for s in Solicitud.query.all()] == ["ID-9"]


_OC = {"PaginasPorOC": {"1": [{"tipo": "OC"}]}}
_FAC = {"PaginasPorOC": {None: [{"tipo": "UNK"}, {"tipo": "FAC"}]}}
_NADA = {"PaginasPorOC": {None: [{"tipo": "UNK"}]}}


@pytest.mark.parametrize("metadata, asunto, otro", [
    # OC y factura: siempre es un trámite, diga lo que diga el asunto
    ({"PaginasPorOC": {"1": [{"tipo": "OC"}, {"tipo": "FAC"}]}}, "ENTREGA DE CHEQUE", False),
    ({"PaginasPorOC": {}, "OrdenCompra": "44021677", "FacturaReferencia": "2840610912"}, "Anticipo 50%", False),
    # Sin OC ni factura
    (_NADA, "ENTREGA DE CHEQUE", True),
    (_NADA, "FACTURAS", True),
    ({"PaginasPorOC": {}, "PaginasIlegibles": ["1750_001.pdf (página 1)"]}, "Documentos", True),
    (_NADA, "Solicitud de contraseña de pago", False),
    # Factura sin OC: avisos de facturas electrónicas y cobros de servicios
    (_FAC, "Documento Tributario Electrónico CANELLA, S.A.", True),
    ({"PaginasPorOC": {}, "FacturaReferencia": "2840610912"}, "Su última factura DHL", True),
    ({"PaginasPorOC": {}, "FacturasSinNumero": ["fac.pdf (página 1)"]}, "FACTURA ARRENDAMIENTO DICIEMBRE", True),
    (_FAC, "Contraseña de pago", False),
    (_FAC, "OC 44022011 - NO. FACTURA 2840610912", False),
    (_FAC, "Facturas para la orden de compra", False),
    (_FAC, "FACTURA - CANELLA SOCIEDAD ANÓNIMA - PO 20005021 - PO 20005024", False),
    (_FAC, "Attached Image", False),
    (_FAC, "RV: Attached Image", False),
    (_NADA, "Attached Image", True),
    (_FAC, "Factura de la policía", True),
    # OC sin factura: escaneos internos sí; anticipos, transferencias y altas de proveedor no
    (_OC, "Attached Image", False),
    ({"PaginasPorOC": {}, "OrdenCompra": "44021677"}, "Nota de cargo", False),
    (_OC, "Anticipo 100% Digital Print", True),
    (_OC, "SOLICITUD DE TRANSFERENCIA", True),
    (_OC, "AUTORIZAR 1 TRANSF. BANCARIA", True),
    (_OC, "RE: COBRO DE COMISIÓN", True),
    (_OC, "RE: Creación de Proveedor Asociados", True),
    (_OC, "Pago a proveedor", False),
    (_OC, "Trámite de contraseña - anticipo", False),
])
def test_es_de_otro_tramite(metadata, asunto, otro):
    base = {"OrdenCompra": "OC_DESCONOCIDA", "FacturaReferencia": "FACTURA_DESCONOCIDA"}
    assert correo._es_de_otro_tramite({**base, **metadata}, asunto) is otro


def test_solo_cuentan_las_imagenes_adjuntas_no_los_logos_pegados(robot, monkeypatch):
    # #7735: la OC de Galma venía adjunta en PNG; los logos de firma vienen pegados en el cuerpo (isInline)
    vistas = []
    original = correo._avisos_del_registro
    monkeypatch.setattr(correo, "_avisos_del_registro",
                        lambda r, por_oc, md: vistas.append(md.get("ImagenesAdjuntas")) or original(r, por_oc, md))
    logo = dict(_adjunto("image001.png", tipo="image/png"), isInline=True)
    robot.buzon = BuzonFalso([_mensaje(1)], {"ID-1": [_adjunto("OC-1.pdf"), logo,
                                                      _adjunto("ORDENDECOMPRA.png", tipo="image/png")]})
    _correr()
    assert vistas == [["ORDENDECOMPRA.png"]]


def test_cada_correo_toma_el_siguiente_numero_de_su_lista(robot, monkeypatch):
    """Tesorería, 16/12/2026: aceptadas y rechazadas se numeran aparte, por orden de llegada. Un correo que falla no
    gasta número: lo toma cuando se vuelve a procesar."""
    import os

    def leer(pdfs, recibido=None):
        nombre = os.path.basename(pdfs[0])
        if nombre.startswith("scan"):
            return _sin_oc_ni_factura(pdfs)
        oc = nombre.split("-")[1].split(".")[0]
        if oc in robot.falla_en:
            raise RuntimeError("OCR falló")
        return _metadata(pdfs, oc)
    monkeypatch.setattr(correo, "extract_metadata_from_documents", leer)
    monkeypatch.setattr(correo, "_avisar_proveedor", lambda *a, **k: None)
    robot.buzon = BuzonFalso([_mensaje(i) for i in range(1, 5)],
                             {"ID-1": [_adjunto("OC-1.pdf")], "ID-2": [_adjunto("scan.pdf")],
                              "ID-3": [_adjunto("OC-3.pdf")], "ID-4": [_adjunto("OC-4.pdf")]})
    robot.falla_en = {"3"}
    _correr(lote="4")
    numeros = lambda: {s.msg_id: (s.estado, s.numero_aceptada, s.numero_rechazada) for s in Solicitud.query.all()}
    assert numeros() == {"ID-1": ("Aceptada", 1, None), "ID-2": ("Rechazada", None, 1), "ID-4": ("Aceptada", 2, None)}
    robot.falla_en = set()
    _correr()
    assert numeros()["ID-3"] == ("Aceptada", 3, None)


def test_la_contrasena_creada_a_mano_mientras_esperaba_no_se_rechaza_ni_toma_numero(robot):
    """Rechazadas N.º 76 a 81 y 85 del 18/12/2026: el robot estuvo detenido y Tesorería hizo a mano en STOD la
    contraseña de esos correos antes de que el robot los procesara."""
    robot.config = replace(robot.config, emision_automatica=True)
    robot.stod = StodFalso(duplicados=[{"Contrasena": 9, "Serie": "A", "Numero": 96774, "Proveedor": "5596357-9",
                                        "Referencia": "F1", "Fecha": datetime(2026, 12, 2, 10, 41)}])   # llegó 10:00
    robot.buzon = BuzonFalso([_mensaje(1)])
    _correr()
    s = Solicitud.query.one()
    assert (s.estado, s.estado_contrasena, s.numero_aceptada, s.numero_rechazada) == \
        ("Aceptada", reglas.CREADA_EN_STOD, None, None)
    assert json.loads(s.validacion)["creada_en_stod"]["contrasenas"] == ["A-96774"]
    assert not reglas.visible(s) and robot.emitidas == [] and FacturaAcumulada.query.count() == 0
    assert "Aceptadas" in s.carpeta


@pytest.mark.parametrize("marca", [
    {"FueraDeCarteraPorOC": {"1": {"gerente": "DOUGLAS MALDONADO - TALLER CENTRAL - SANTA FE", "detalle": "x"}}},
    {"GestionPropiaPorOC": {"1": {"area": "GRAFIPRONTO", "completa": True, "detalle": "centro de beneficio en SAP"}}},
    {"CuentaNoAdmitidaPorOC": {"1": ["7"]}},
])
def test_lo_que_no_tramita_tesoreria_no_se_muestra_ni_toma_numero(robot, monkeypatch, marca):
    """Tesorería (21/12/2026): los rechazos de gestión propia, fuera de cartera, otra empresa del grupo y cuenta no
    admitida no le interesan; quedan en la base pero no en el panel (N.º 101, 102 y 107 del 21/12)."""
    import os
    monkeypatch.setattr(correo, "extract_metadata_from_documents",
                        lambda pdfs, recibido=None: dict(_metadata(pdfs, os.path.basename(pdfs[0]).split("-")[1].split(".")[0]), **marca))
    robot.buzon = BuzonFalso([_mensaje(1), _mensaje(2)], {"ID-1": [_adjunto("OC-1.pdf")], "ID-2": [_adjunto("OC-2.pdf")]})
    _correr(lote="2")
    oculta = Solicitud.query.filter_by(msg_id="ID-1").one()
    assert (oculta.estado, oculta.estado_contrasena, oculta.numero_rechazada) == \
        ("Rechazada", reglas.NO_LA_TRAMITA_TESORERIA, None)
    assert not reglas.visible(oculta) and oculta.motivo and "Rechazadas" in oculta.carpeta
    normal = Solicitud.query.filter_by(msg_id="ID-2").one()
    assert (normal.estado, normal.numero_aceptada) == ("Aceptada", 1) and reglas.visible(normal)
    from app.modulos.contrasenas import consulta
    dia, hoy = date(2026, 12, 2), reglas.hoy_guatemala()   # la aceptada sigue en trámite: se ve en el día de hoy
    en_panel = consulta.solicitudes_del_rango(dia, hoy, hoy)
    assert [s.msg_id for s in en_panel] == ["ID-2"] and reglas.contar_correos(en_panel)["rechazados"] == 0


def test_la_oc_que_si_es_de_tesoreria_muestra_su_rechazo_y_la_otra_queda_aparte(robot, monkeypatch):
    """La OC que Tesorería no tramita va en su propio registro, que no se muestra; la otra OC del mismo gerente se
    evalúa sola y su rechazo sí se muestra (rechazada N.º 168 del 28/12/2026)."""
    def leer(pdfs, recibido=None):
        m = _metadata(pdfs, "1")
        m["OCTotales"] = {"1": 100.0, "2": 50.0}
        m["FacturasIndividuales"].append({"referencia": "F2", "total": "80.00", "orden_compra": "2", "nit_emisor": "COINCIDE"})
        m["FueraDeCarteraPorOC"] = {"1": {"gerente": "DOUGLAS MALDONADO", "detalle": "x"}}
        return m
    monkeypatch.setattr(correo, "extract_metadata_from_documents", leer)
    monkeypatch.setattr(correo, "_avisar_proveedor", lambda *a, **k: None)
    robot.buzon = BuzonFalso([_mensaje(1)])
    _correr()
    oculta, visible = sorted(Solicitud.query.all(), key=reglas.visible)
    assert (visible.estado, visible.estado_contrasena, visible.numero_rechazada) == ("Rechazada", None, 1)
    assert (oculta.estado, oculta.estado_contrasena, oculta.numero_rechazada) == \
        ("Rechazada", reglas.NO_LA_TRAMITA_TESORERIA, None) and not reglas.visible(oculta)

def test_el_reenvio_de_lo_ya_procesado_no_se_muestra_ni_toma_numero(robot, monkeypatch):
    """Rechazadas N.º 176 y 177 del 30/12/2026: dos respuestas al correo ya aceptado como N.º 169, con su misma
    factura y OC. Quedan en la base, sin número ni lugar en el panel, y al proveedor se le confirma lo recibido."""
    avisos = []
    monkeypatch.setattr(correo, "_avisar_proveedor", lambda log, para, tipo, *a, **k: avisos.append((para, tipo)))
    robot.buzon = BuzonFalso([_mensaje(1)])
    _correr()
    robot.buzon = BuzonFalso([_mensaje(1), _mensaje(2)])
    _correr()
    reenvio = Solicitud.query.filter_by(msg_id="ID-2").one()
    assert (reenvio.estado, reenvio.estado_contrasena, reenvio.numero_rechazada) == \
        ("Rechazada", reglas.REENVIO_YA_PROCESADO, None)
    assert not reglas.visible(reenvio) and reenvio.motivo.startswith("DUPLICADO") and "Rechazadas" in reenvio.carpeta
    assert avisos == [("ventas@proveedor.com", "ya_recibidos")]
    assert Solicitud.query.filter_by(msg_id="ID-1").one().numero_aceptada == 1


def test_la_solicitud_de_un_excluido_solo_toma_numero_de_rechazada(robot, monkeypatch):
    # El robot la rechaza al crearla («No es de Tesorería»): no debe gastar un número de aceptadas
    monkeypatch.setattr(correo, "_rechazar_excluidas", lambda solicitudes: [
        setattr(s, "estado", "Rechazada") or s.id for s in solicitudes])
    robot.buzon = BuzonFalso([_mensaje(1)])
    _correr()
    s = Solicitud.query.one()
    assert (s.estado, s.numero_aceptada, s.numero_rechazada) == ("Rechazada", None, 1)


def test_si_la_numeracion_esta_ocupada_la_corrida_no_falla_y_numera_en_la_siguiente(robot, monkeypatch):
    # Lo procesado ya pudo avisar al proveedor o grabar en STOD: deshacerlo por el número lo volvería a procesar
    from app.modulos.contrasenas.models import NumeracionOcupada
    ocupada, original = [True], Solicitud.numerar_pendientes

    def numerar():
        if ocupada[0]:
            raise NumeracionOcupada("ocupada")
        return original()
    monkeypatch.setattr(Solicitud, "numerar_pendientes", numerar)
    robot.buzon = BuzonFalso([_mensaje(1)])
    assert _correr().estado == "exito"
    assert Solicitud.query.one().numero_aceptada is None
    ocupada[0] = False
    _correr()
    db.session.expire_all()
    assert Solicitud.query.one().numero_aceptada == 1


def test_la_copia_del_aviso_se_guarda_como_enviada_y_leida():
    # Exchange guarda como borrador lo que se crea sin enviarlo; con PR_MESSAGE_FLAGS = 1 queda como enviado y leído
    from app.modulos.contrasenas.buzon import mensaje_de_copia
    m = mensaje_de_copia(None, None, "Canella, S.A. - Aviso", "<p>Aviso</p>", "ventas@proveedor.com",
                         "stod@canella.test", [("logo.png", b"\x89PNG", "logo_canella")])
    assert m.banderas_mapi == 1
    assert (m.subject, m.to_recipients[0].email_address, m.author.email_address) == (
        "Canella, S.A. - Aviso", "ventas@proveedor.com", "stod@canella.test")
    assert [(a.name, a.is_inline, a.content_id) for a in m.attachments] == [("logo.png", True, "logo_canella")]


def test_la_carpeta_de_rechazos_se_configura():
    import os
    from unittest import mock
    with mock.patch.dict(os.environ, {"CONTRASENAS_CARPETA": "C:/t"}, clear=False):
        os.environ.pop("CONTRASENAS_CORREO_CARPETA_RECHAZOS", None)
        assert configuracion.leer_robot().carpeta_rechazos == "Correo de rechazos"
        os.environ["CONTRASENAS_CORREO_CARPETA_RECHAZOS"] = ""
        assert configuracion.leer_robot().carpeta_rechazos == ""


def test_los_remitentes_de_otro_tramite_se_configuran():
    import os
    from unittest import mock
    with mock.patch.dict(os.environ, {"CONTRASENAS_CARPETA": "C:/t"}, clear=False):
        os.environ.pop("CONTRASENAS_CORREO_REMITENTES_OTRO_TRAMITE", None)
        assert configuracion.leer_robot().remitentes_otro_tramite == frozenset()
        os.environ["CONTRASENAS_CORREO_REMITENTES_OTRO_TRAMITE"] = " Uno@Canella.test, ,dos@canella.test "
        assert configuracion.leer_robot().remitentes_otro_tramite == {"uno@canella.test", "dos@canella.test"}
