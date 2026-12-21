"""Emisión automática (minuta del 27/11/2026), de tests/unitarias/test_emision_automatica.py del prototipo, con STOD
simulado: nunca se conecta a STOD ni genera un PDF real. Recalcular desde el detalle va con T7."""
import json
from dataclasses import replace
from datetime import date, datetime
from types import SimpleNamespace

import pytest

from app.modulos.contrasenas import configuracion, views
from app.modulos.contrasenas.models import Solicitud
from app.modulos.contrasenas.robot import emision
from app.modulos.contrasenas.robot.correo import revisar_contrasenas_creadas_en_stod, revisar_forma_de_pago_pendiente

from .conftest import StodFalso

GENERADA = {"contrasena": 109999, "serie": "A", "numero": 87999, "total": 1120.0, "facturas": 1}
_APAGADA = SimpleNamespace(robot=configuracion.ConfiguracionRobot(carpeta=""), stod=None)
_estado = {"actual": _APAGADA}


class StodGrabador(StodFalso):
    """STOD falso que además anota cada grabación."""

    def __init__(self, error=None, **kw):
        super().__init__(**kw)
        self.grabadas, self.error = [], error

    def grabar_contrasena(self, parametros):
        self.grabadas.append(parametros)
        if self.error:
            raise RuntimeError(self.error)
        return dict(GENERADA)


def _registro(bd, condicion="30 dias", estado_contrasena="PENDIENTE", fecha_cheque="2026-12-11", msg="AUTO-1",
              validacion=None, verificada=True, correos=None):
    from app.modulos.contrasenas.robot.propuesta import armar_contrasena_propuesta
    registro_oc = {"estado": "Aceptada", "ocs": ["42017333"], "autorizador": "JUAN PEREZ - COMPRAS",
                   "facturas": [{"referencia": "123456", "total": "1,120.00", "orden_compra": "42017333", "moneda": "Q",
                                 "numero_verificado": verificada}]}
    datos = {"nit": "5596357-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123", "forma_pago": "BI-TRANSF-GTQ",
             "fecha_cheque": fecha_cheque}
    propuesta = armar_contrasena_propuesta(registro_oc, {"Empresa": "CANELLA, S.A."}, datos, StodFalso(correos=correos))
    propuesta["encabezado"]["condiciones_ocs"] = [["42017333", condicion]]
    propuesta["encabezado"]["cuentas_ocs"] = [["42017333", ["1"]]]
    r = Solicitud(msg_id=msg, remitente="proveedor@ejemplo.com", asunto="Factura 123456", recibido=datetime.now(),
                  estado="Aceptada", propuesta=json.dumps(propuesta), estado_contrasena=estado_contrasena,
                  validacion=json.dumps(validacion) if validacion else None)
    bd.session.add(r)
    bd.session.commit()
    return r


@pytest.fixture
def encendida(monkeypatch):
    """Emisión automática y grabación encendidas; el grabador y el PDF se simulan."""
    estado = SimpleNamespace(pdfs=[], grabar=True, stod=None,
                             robot=configuracion.ConfiguracionRobot(carpeta="", emision_automatica=True))
    monkeypatch.setattr(configuracion, "leer", lambda: configuracion.ConfiguracionStod(
        servidor="128.1.200.70", base="STOD_SAPBONE", usuario="u", contrasena="c", grabar=estado.grabar))
    monkeypatch.setattr(views, "fuente_grabador", lambda: estado.stod)
    monkeypatch.setattr(views, "generar_pdf_oficial", lambda s, reutilizar=True: estado.pdfs.append(s.id))
    monkeypatch.setitem(_estado, "actual", estado)
    return estado


def _emitir(r, stod):
    estado = _estado["actual"]
    estado.stod = stod
    return emision.emitir_si_corresponde(r, stod, estado.robot)


def test_apagada_no_graba(bd):
    stod = StodGrabador()
    r = _registro(bd)
    assert _emitir(r, stod) == "apagada"
    assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []


def test_sin_grabacion_en_stod_no_emite(bd, encendida, monkeypatch):
    encendida.grabar = False
    stod = StodGrabador()
    assert _emitir(_registro(bd), stod) == "apagada" and stod.grabadas == []


def test_no_graba_una_oc_que_no_existe_en_sap(bd, encendida):
    # Candado justo antes de grabar (#7435): la OC de la propuesta ya no está, o nunca estuvo, vigente en SAP
    stod = StodGrabador()
    stod.ocs_sap = {}
    r = _registro(bd)
    assert _emitir(r, stod).startswith("manual:") and stod.grabadas == []
    assert r.estado_contrasena == "PENDIENTE"


def test_sin_alertas_y_30_dias_se_emite_sola(bd, encendida):
    stod = StodGrabador()
    r = _registro(bd)
    assert _emitir(r, stod) == "generada A-87999"
    validacion = json.loads(r.validacion)
    assert r.estado_contrasena == "GENERADA" and len(stod.grabadas) == 1 and len(encendida.pdfs) == 1
    assert validacion["emision"] == "AUTOMATICA" and validacion["equipo"] == "robot"
    assert validacion["stod"]["numero"] == 87999
    assert validacion["parametros"]["p2"][0]["@Referencia"] == "123456"


@pytest.mark.parametrize("condicion", ["CONTADO", "8 días"])
def test_contado_y_8_dias_quedan_para_aceptar(bd, encendida, condicion):
    stod = StodGrabador()
    r = _registro(bd, condicion=condicion)
    assert _emitir(r, stod).startswith("manual")
    assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []


def test_si_otra_persona_ya_la_esta_grabando_el_robot_no_graba(bd, encendida):
    # Aceptar la pasó a GRABANDO después de que el robot la leyó como pendiente: grabarían las dos
    from sqlalchemy import update
    stod = StodGrabador()
    r = _registro(bd)
    bd.session.execute(update(Solicitud).where(Solicitud.id == r.id).values(estado_contrasena="GRABANDO"),
                       execution_options={"synchronize_session": False})
    assert r.estado_contrasena == "PENDIENTE"
    assert _emitir(r, stod) == "manual: el registro ya no está pendiente" and stod.grabadas == []


def test_proveedor_sin_correo_en_stod_tambien_se_emite_sola(bd, encendida):
    # Tesorería, 17/12/2026: la contraseña va a quien mandó el correo; antes quedaba para Aceptar (#7667, A-88112)
    stod = StodGrabador()
    r = _registro(bd, correos=[])
    _emitir(r, stod)
    assert r.estado_contrasena == "GENERADA" and len(stod.grabadas) == 1


def test_con_alertas_queda_para_aceptar(bd, encendida):
    stod = StodGrabador()
    r = _registro(bd, fecha_cheque="2026-12-25")   # Navidad: alerta "revisar"
    assert _emitir(r, stod) == "manual: Tiene alertas por revisar."
    assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []


def test_factura_que_ya_tiene_contrasena_al_grabar_queda_para_aceptar(bd, encendida):
    stod = StodGrabador(duplicados=[{"Referencia": "123456", "Serie": "A", "Numero": 1, "Contrasena": 1,
                                     "Proveedor": "5596357-9"}])
    r = _registro(bd)
    assert _emitir(r, stod).startswith("manual") and stod.grabadas == []


def test_solo_registros_pendientes(bd, encendida):
    stod = StodGrabador()
    r = _registro(bd, estado_contrasena="RECHAZADA")
    assert _emitir(r, stod).startswith("manual") and stod.grabadas == []


def test_error_al_grabar_queda_en_error_sin_pdf(bd, encendida):
    stod = StodGrabador(error="STOD no responde")
    r = _registro(bd)
    assert _emitir(r, stod).startswith("error")
    assert r.estado_contrasena == "ERROR" and encendida.pdfs == []
    assert "STOD no responde" in json.loads(r.validacion)["error_grabacion"]


def test_tope_diario(bd, encendida, monkeypatch):
    encendida.robot = replace(encendida.robot, emision_max_por_dia=1)
    stod = StodGrabador()
    assert _emitir(_registro(bd, msg="AUTO-1"), stod) == "generada A-87999"
    segundo = _registro(bd, msg="AUTO-2")
    assert _emitir(segundo, stod) == "tope diario"
    assert segundo.estado_contrasena == "PENDIENTE" and len(stod.grabadas) == 1


def test_sin_tope_por_defecto_emite_todas(bd, encendida):
    # Tesorería (15/12/2026): sin límite de contraseñas automáticas por día
    from app.modulos.contrasenas import configuracion
    assert configuracion.ConfiguracionRobot.__dataclass_fields__["emision_max_por_dia"].default == 0
    encendida.robot = replace(encendida.robot, emision_max_por_dia=0)
    stod = StodGrabador()
    resultados = [_emitir(_registro(bd, msg=f"AUTO-{n}"), stod) for n in range(3)]
    assert all(r.startswith("generada") for r in resultados) and len(stod.grabadas) == 3


def test_factura_sin_numero_comprobado_queda_para_aceptar(bd, encendida):
    stod = StodGrabador()
    r = _registro(bd, verificada=False)
    assert _emitir(r, stod).startswith("manual: No se pudo comprobar el número de la factura 123456")
    assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []


def test_propuesta_anterior_sin_condiciones_no_se_emite(bd, encendida):
    stod = StodGrabador()
    r = _registro(bd)
    propuesta = json.loads(r.propuesta)
    propuesta["encabezado"].pop("condiciones_ocs")
    r.propuesta = json.dumps(propuesta)
    bd.session.commit()
    assert _emitir(r, stod).startswith("manual") and stod.grabadas == []


@pytest.mark.parametrize("correccion", [{"lineas_quitadas": ["123456"]}, {"fecha_cheque": "2026-12-18"},
                                        {"autorizador_codigo": "22"}])
def test_con_correcciones_de_quien_valida_se_crea_con_aceptar(bd, encendida, correccion):
    """La emisión graba la propuesta del robot: si alguien la corrigió, se crea con Aceptar (que aplica la corrección)."""
    stod = StodGrabador()
    r = _registro(bd, validacion={"correcciones": dict(correccion, revisado="2026-12-01T09:35:00")})
    assert _emitir(r, stod).startswith("manual: tiene correcciones")
    assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []


def test_solo_marcada_como_revisada_si_se_emite(bd, encendida):
    stod = StodGrabador()
    r = _registro(bd, validacion={"correcciones": {"revisado": "2026-12-01T09:35:00", "lineas_quitadas": [],
                                                   "fecha_cheque": None, "autorizador_codigo": None}})
    assert _emitir(r, stod) == "generada A-87999"


class TestFormaDePago:
    """Regla de Tesorería: sin forma de pago en SAP la contraseña no se crea sola; se espera a que la registren o
    a que quien valida la acepte (18/12/2026)."""

    def _sin_forma(self, bd):
        from app.modulos.contrasenas.robot.propuesta import armar_contrasena_propuesta
        registro_oc = {"estado": "Aceptada", "ocs": ["42017333"], "autorizador": "JUAN PEREZ - COMPRAS",
                       "facturas": [{"referencia": "123456", "total": "1,120.00", "orden_compra": "42017333", "moneda": "Q",
                                     "numero_verificado": True}]}
        datos = {"nit": "5596357-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123",
                 "forma_pago": None, "fecha_cheque": "2026-12-11"}
        p = armar_contrasena_propuesta(registro_oc, {"Empresa": "CANELLA, S.A."}, datos, StodGrabador())
        p["encabezado"]["condiciones_ocs"] = [["42017333", "30 dias"]]
        p["encabezado"]["cuentas_ocs"] = [["42017333", ["1"]]]
        r = Solicitud(msg_id="FP-1", remitente="p@x.com", asunto="F", recibido=datetime.now(), estado="Aceptada",
                      propuesta=json.dumps(p), estado_contrasena="PENDIENTE", empresa="CANELLA, S.A.")
        bd.session.add(r)
        bd.session.commit()
        return r, p

    def test_sin_forma_de_pago_queda_en_revision_y_no_se_crea_sola(self, bd, encendida):
        r, p = self._sin_forma(bd)
        assert p["estado"] == "REVISAR" and any(a["tipo"] == "forma_pago" and a["nivel"] == "revisar" for a in p["alertas"])
        stod = StodGrabador()
        assert _emitir(r, stod).startswith("manual") and stod.grabadas == []

    def test_cuando_sap_la_tiene_se_quita_el_bloqueo_y_se_crea(self, bd, encendida):
        r, _ = self._sin_forma(bd)
        stod = StodGrabador()
        stod.obtener_condiciones_por_codigo = lambda codigo, empresa: {"exito": True, "forma_pago": "BI-TRANSF-GTQ"}
        assert revisar_forma_de_pago_pendiente(stod, lambda s: _emitir(s, stod)) == [r.id]
        bd.session.refresh(r)
        p = json.loads(r.propuesta)
        assert p["encabezado"]["forma_pago"] == "BI-TRANSF-GTQ" and not any(a["tipo"] == "forma_pago" for a in p["alertas"])
        assert r.estado_contrasena == "GENERADA" and len(stod.grabadas) == 1

    def test_si_sap_sigue_sin_forma_de_pago_sigue_esperando(self, bd, encendida):
        r, _ = self._sin_forma(bd)
        stod = StodGrabador()
        stod.obtener_condiciones_por_codigo = lambda codigo, empresa: {"exito": True, "forma_pago": ""}
        assert revisar_forma_de_pago_pendiente(stod, lambda s: _emitir(s, stod)) == []
        bd.session.refresh(r)
        assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []

    def test_propuesta_anterior_sin_forma_de_pago_tambien_espera(self, bd, encendida):
        """Propuestas armadas antes de la regla (sin la alerta guardada): se bloquean igual al revisarlas."""
        r, p = self._sin_forma(bd)
        p["alertas"] = [a for a in p["alertas"] if a["tipo"] != "forma_pago"]
        r.propuesta = json.dumps(p)
        bd.session.commit()
        stod = StodGrabador()
        assert _emitir(r, stod).startswith("manual") and stod.grabadas == []
        stod.obtener_condiciones_por_codigo = lambda codigo, empresa: {"exito": True, "forma_pago": "CHEQUE"}
        assert revisar_forma_de_pago_pendiente(stod, lambda s: _emitir(s, stod)) == [r.id]
        bd.session.refresh(r)
        assert r.estado_contrasena == "GENERADA"


# ---------------------------------------------------------------- Recalcular desde el detalle (T7)

@pytest.fixture
def recalcular(app, entrar_como, monkeypatch):
    """Pulsa Recalcular en el detalle con STOD simulado; la relectura de los documentos devuelve ``estado.propuesta``."""
    from tests.conftest import crear_usuario
    from app.modulos.contrasenas.robot import correo
    estado = SimpleNamespace(propuesta=None, nit=None)
    monkeypatch.setattr(correo, "recalcular_propuesta",
                        lambda s, stod: (estado.propuesta or json.loads(s.propuesta), estado.nit))
    monkeypatch.setattr(configuracion, "leer_robot", lambda: _estado["actual"].robot)
    cliente = entrar_como(crear_usuario("valida", modulos=["contrasenas"], nivel="opera"))

    def pulsar(r, stod):
        _estado["actual"].stod = stod
        monkeypatch.setattr(views, "fuente_stod", lambda: stod)
        return cliente.post(f"/m/contrasenas/solicitudes/{r.id}/validar", data={"accion": "recalcular"},
                            follow_redirects=True).get_data(as_text=True)
    estado.pulsar = pulsar
    return estado


def test_recalcular_crea_la_que_ahora_califica(bd, encendida, recalcular):
    stod = StodGrabador()
    r = _registro(bd)
    pagina = recalcular.pulsar(r, stod)
    bd.session.refresh(r)
    assert r.estado_contrasena == "GENERADA" and len(stod.grabadas) == 1
    assert "creada automáticamente" in pagina
    v = json.loads(r.validacion)
    assert v["recalculos"][0]["usuario"] == "valida" and v["correcciones"]["revisado"]


def test_recalcular_con_la_emision_apagada_no_graba(bd, encendida, recalcular):
    encendida.robot = replace(encendida.robot, emision_automatica=False)
    stod = StodGrabador()
    r = _registro(bd)
    assert "Propuesta recalculada" in recalcular.pulsar(r, stod)
    bd.session.refresh(r)
    assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []


def test_recalcular_la_que_no_califica_no_graba(bd, encendida, recalcular):
    stod = StodGrabador()
    r = _registro(bd, condicion="CONTADO")
    recalcular.pulsar(r, stod)
    bd.session.refresh(r)
    assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []


def test_recalcular_con_otro_nit_mueve_sus_facturas(bd, encendida, recalcular):
    from app.modulos.contrasenas.models import FacturaAcumulada
    encendida.robot = replace(encendida.robot, emision_automatica=False)
    r = _registro(bd)
    r.nit = "1111111-1"
    bd.session.add(FacturaAcumulada(id_transaccion="1111111-1_123456", nit_proveedor="1111111-1", numero_factura="123456",
                                    orden_compra="42017333", monto_esperado=1120, monto_recibido_acumulado=1120,
                                    monto_pendiente=0, estado="COMPLETO_ACEPTADO"))
    bd.session.commit()
    recalcular.nit = "5596357-9"
    assert "(NIT 1111111-1 → 5596357-9)" in recalcular.pulsar(r, StodGrabador())
    assert [f.id_transaccion for f in FacturaAcumulada.query.all()] == ["5596357-9_123456"]


def test_si_no_se_pueden_leer_los_documentos_no_cambia_nada(bd, encendida, recalcular, monkeypatch):
    from app.modulos.contrasenas.robot import correo

    def falla(s, stod):
        raise RuntimeError("La carpeta del registro no tiene los PDF de la OC y las facturas.")
    monkeypatch.setattr(correo, "recalcular_propuesta", falla)
    r = _registro(bd)
    antes = r.propuesta
    assert "No se pudo recalcular: La carpeta del registro no tiene los PDF" in recalcular.pulsar(r, StodGrabador())
    bd.session.refresh(r)
    assert r.propuesta == antes and r.validacion is None


@pytest.mark.parametrize("desde, graba", [("", False), ("2026-12-02T10:00", False), ("2026-12-02T08:00", True)])
def test_en_stod_de_produccion_solo_se_emiten_correos_desde_el_pase(bd, encendida, monkeypatch, desde, graba):
    """Lo de antes del pase no se crea solo en producción, tampoco desde revisar_forma_pago (usa este mismo camino)."""
    monkeypatch.setattr(configuracion, "leer", lambda: configuracion.ConfiguracionStod(
        servidor="128.1.200.180", base="STOD_SAPBONE", usuario="u", contrasena="c", grabar=True, grabar_desde=desde))
    stod = StodGrabador()
    r = _registro(bd)
    r.recibido = datetime(2026, 12, 2, 15)   # 09:00 en Guatemala
    resultado = _emitir(r, stod)
    if graba:
        assert resultado.startswith("generada") and len(stod.grabadas) == 1
    else:
        assert resultado.startswith("manual:") and "STOD de producción" in resultado
        assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []


# ---------------------------------------------------------------- Gerente asignado desde Autorizadores

class TestGerenteAsignado:
    """Solicitudes que esperaban gerente: al registrarlo en Autorizadores, el robot las crea solas en su siguiente
    vuelta si no tienen otras alertas, con las mismas reglas que un correo nuevo (16/12/2026)."""

    def _sin_gerente(self, bd, condicion="30 dias", msg="GER-1"):
        from app.modulos.contrasenas.robot.propuesta import armar_contrasena_propuesta
        registro_oc = {"estado": "Aceptada", "ocs": ["42017333"], "autorizador": "COMPRAS - Julissa Gomez",
                       "facturas": [{"referencia": "123456", "total": "1,120.00", "orden_compra": "42017333",
                                     "moneda": "Q", "numero_verificado": True}]}
        datos = {"nit": "5596357-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123",
                 "forma_pago": "BI-TRANSF-GTQ", "fecha_cheque": "2026-12-11"}
        p = armar_contrasena_propuesta(registro_oc, {"Empresa": "CANELLA, S.A."}, datos, StodGrabador())
        p["encabezado"]["condiciones_ocs"] = [["42017333", condicion]]
        p["encabezado"]["cuentas_ocs"] = [["42017333", ["1"]]]
        assert not p["encabezado"]["autorizador_codigo"] and any(a["tipo"] == "autorizador" for a in p["alertas"])
        r = Solicitud(msg_id=msg, remitente="p@x.com", asunto="F", recibido=datetime.now(), estado="Aceptada",
                      propuesta=json.dumps(p), estado_contrasena="PENDIENTE", empresa="CANELLA, S.A.")
        bd.session.add(r)
        bd.session.commit()
        return r

    def _asignar(self, bd, stod):
        from app.modulos.contrasenas import consulta
        from app.modulos.contrasenas.models import Autorizador
        bd.session.add(Autorizador(persona="Julissa Gomez", gerente="JUAN PEREZ - COMPRAS"))
        actualizadas = consulta.gerente_a_pendientes(stod, Autorizador.query.all())
        bd.session.commit()
        return actualizadas

    def test_al_asignar_el_gerente_el_robot_la_crea_sola(self, bd, encendida):
        stod = StodGrabador()
        r = self._sin_gerente(bd)
        assert _emitir(r, stod).startswith("manual") and stod.grabadas == []
        assert self._asignar(bd, stod) == [r.id]
        assert emision.revisar_gerentes_asignados(lambda s: _emitir(s, stod)) == [r.id]
        bd.session.refresh(r)
        v = json.loads(r.validacion)
        assert r.estado_contrasena == "GENERADA" and len(stod.grabadas) == 1
        assert stod.grabadas[0]["p1"]["@Autorizador"] == 15
        assert v["emision"] == "AUTOMATICA" and "gerente asignado en Autorizadores" in v["motivo_emision"]
        assert v["emision_tras_gerente"] == "generada A-87999"
        assert emision.revisar_gerentes_asignados(lambda s: _emitir(s, stod)) == []

    def test_con_otra_alerta_queda_para_aceptar_y_no_se_reintenta(self, bd, encendida):
        stod = StodGrabador()
        r = self._sin_gerente(bd, condicion="CONTADO")
        self._asignar(bd, stod)
        assert emision.revisar_gerentes_asignados(lambda s: _emitir(s, stod)) == [r.id]
        bd.session.refresh(r)
        assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []
        assert json.loads(r.validacion)["emision_tras_gerente"].startswith("manual")
        assert emision.revisar_gerentes_asignados(lambda s: _emitir(s, stod)) == []

    @pytest.mark.parametrize("cambio", [{"autorizador_codigo": "22"}, {"lineas_quitadas": ["123456"]},
                                        {"fecha_cheque": "2026-12-18"}])
    def test_si_quien_valida_cambio_algo_se_crea_con_aceptar(self, bd, encendida, cambio):
        stod = StodGrabador()
        r = self._sin_gerente(bd)
        self._asignar(bd, stod)
        v = json.loads(r.validacion)
        v["correcciones"].update(cambio)
        r.validacion = json.dumps(v)
        bd.session.commit()
        assert emision.revisar_gerentes_asignados(lambda s: _emitir(s, stod)) == [r.id]
        assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []
        assert json.loads(r.validacion)["emision_tras_gerente"].startswith("manual: tiene correcciones")

    def test_si_alguien_ya_la_acepto_el_robot_no_la_toca(self, bd, encendida):
        stod = StodGrabador()
        r = self._sin_gerente(bd)
        self._asignar(bd, stod)
        r.estado_contrasena = "GENERADA"
        bd.session.commit()
        assert emision.revisar_gerentes_asignados(lambda s: _emitir(s, stod)) == [] and stod.grabadas == []

    def test_la_tarea_de_cada_minuto_las_crea(self, bd, encendida, monkeypatch):
        from app.modulos.contrasenas import tareas
        stod = StodGrabador()
        stod.obtener_condiciones_por_codigo = lambda codigo, empresa: {"exito": True, "forma_pago": ""}
        r = self._sin_gerente(bd)
        self._asignar(bd, stod)
        encendida.stod = stod
        monkeypatch.setattr(configuracion, "leer_robot", lambda: encendida.robot)
        monkeypatch.setattr(views, "fuente_stod", lambda: stod)
        ctx = SimpleNamespace(parametros={}, estado="exito")
        assert tareas.revisar_forma_pago(ctx) == {"creadas_en_stod": [], "con_forma_de_pago": [], "con_gerente_asignado": [r.id]}
        assert r.estado_contrasena == "GENERADA" and ctx.estado == "exito"
        assert tareas.revisar_forma_pago(ctx) == {"creadas_en_stod": [], "con_forma_de_pago": [], "con_gerente_asignado": []}
        assert ctx.estado == "sin_cambios"

    def test_con_la_emision_apagada_la_tarea_no_las_toca(self, bd, encendida, monkeypatch):
        from app.modulos.contrasenas import tareas
        stod = StodGrabador()
        r = self._sin_gerente(bd)
        self._asignar(bd, stod)
        monkeypatch.setattr(configuracion, "leer_robot", lambda: replace(encendida.robot, emision_automatica=False))
        monkeypatch.setattr(views, "fuente_stod", lambda: stod)
        assert tareas.revisar_forma_pago(SimpleNamespace(parametros={}, estado="exito"))["con_gerente_asignado"] == []
        assert r.estado_contrasena == "PENDIENTE" and stod.grabadas == []



# ---------------------------------------------------------------- Contraseña creada a mano en STOD

class TestCreadaEnStod:
    """Aceptada N.º 84 del 18/12/2026: llegó a las 12:55 sin forma de pago y a las 15:23 alguien creó A-96770 directo
    en STOD. El registro ya está procesado: deja de verse en el panel, sin borrarse."""
    LLEGADA_UTC = datetime(2026, 12, 18, 18, 55)
    DIA = date(2026, 12, 18)

    def _pendiente(self, bd):
        r = _registro(bd)
        r.recibido, r.dia_trabajo = self.LLEGADA_UTC, self.DIA   # sin depender de la fecha de hoy
        bd.session.commit()
        return r

    @staticmethod
    def _en_stod(referencia="123456", proveedor="5596357-9", fecha=datetime(2026, 12, 18, 15, 23)):
        return StodFalso(duplicados=[{"Contrasena": 131088, "Serie": "A", "Numero": 96770, "Proveedor": proveedor,
                                      "Fecha": fecha, "Referencia": referencia, "Total": 1120.0,
                                      "OrdenCompra": 42017333}])

    def test_se_marca_y_deja_de_verse_en_el_panel(self, bd):
        from app.modulos.contrasenas import consulta
        r = self._pendiente(bd)
        assert [s.id for s in consulta.solicitudes_del_rango(self.DIA, self.DIA, self.DIA)] == [r.id]
        assert revisar_contrasenas_creadas_en_stod(self._en_stod()) == [r.id]
        bd.session.commit()
        bd.session.refresh(r)
        assert r.estado_contrasena == "CREADA_EN_STOD"
        assert json.loads(r.validacion)["creada_en_stod"]["contrasenas"] == ["A-96770"]
        assert consulta.solicitudes_del_rango(self.DIA, self.DIA, self.DIA) == []
        assert consulta.donde_esta_la_oc("42017333", self.DIA) == []

    def test_factura_guardada_como_serie_y_numero(self, bd):
        r = self._pendiente(bd)
        assert revisar_contrasenas_creadas_en_stod(self._en_stod(referencia="FAC-123456")) == [r.id]

    @pytest.mark.parametrize("cambio", [
        {"fecha": datetime(2026, 12, 18, 12, 0)},   # ya estaba en STOD al llegar: es un reenvío y se ve
        {"proveedor": "1234567-8"},                 # la factura está en la contraseña de otro proveedor
        {"referencia": "999999"},                   # otra factura
    ])
    def test_no_se_marca(self, bd, cambio):
        r = self._pendiente(bd)
        assert revisar_contrasenas_creadas_en_stod(self._en_stod(**cambio)) == []
        bd.session.refresh(r)
        assert r.estado_contrasena == "PENDIENTE"

    def test_solo_las_pendientes(self, bd):
        r = self._pendiente(bd)
        r.estado_contrasena = "GENERADA"
        bd.session.commit()
        assert revisar_contrasenas_creadas_en_stod(self._en_stod()) == []
