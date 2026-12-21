"""Módulo Contraseñas de pago: consulta de solicitudes (specs/001-contrasenas-consulta).

Nunca se conectan a STOD, a la base compartida ni a la carpeta de red: SQLite temporal y STOD simulado.
"""
import io
import json
import logging
import re
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from flask import current_app
from flask_migrate import downgrade, upgrade
from sqlalchemy import inspect, text

from app.core.logs import buscar_logs
from app.extensions import db
from app.modulos.contrasenas import configuracion, consulta, documentos, reglas, views
from app.modulos.contrasenas.stod import StodNoDisponible, StodPruebas
from app.modulos.contrasenas.models import (AnulacionContrasena, Autorizador, CambioAutorizador, DepartamentoGerente,
                                           PersonaExcluida,
                                           ProveedorTercero,
                                           Solicitud)
from app.modulos.contrasenas.stod_escritura import EscrituraBloqueada

from .conftest import contar_consultas, crear_usuario
from .test_migraciones import app_vacia  # noqa: F401  (hub sin tablas: las crean las migraciones)

INICIO = "/m/contrasenas/"


@pytest.fixture(autouse=True)
def sin_stod_real(monkeypatch):
    """El .env se carga al iniciar el hub: sin esto, una prueba podría conectarse a STOD de pruebas con
    credenciales reales y escribir (el 02/12/2026 una prueba anuló así la contraseña VE-3342)."""
    import os
    from app.modulos.contrasenas import crystal, stod as stod_mod, stod_escritura
    for nombre in [n for n in os.environ if n.startswith(("CONTRASENAS_STOD_", "CONTRASENAS_CRYSTAL_"))]:
        monkeypatch.delenv(nombre)

    def prohibido(*_a, **_k):
        raise AssertionError("Una prueba intentó conectarse a STOD de verdad.")
    monkeypatch.setattr(stod_mod, "_conectar_pyodbc", prohibido)
    monkeypatch.setattr(stod_escritura, "_conectar_pyodbc", prohibido)
    monkeypatch.setattr(crystal, "_ejecutar_programa", prohibido)


@pytest.fixture(autouse=True)
def hoy_es_el_dia_de_las_pruebas(monkeypatch):
    """Las pruebas abren la lista del 01/12/2026 con solicitudes de ese día. Con el reloj real, lo que sigue en
    trámite estaría en el día de hoy y no en el 01/12."""
    del_reloj = reglas.hoy_guatemala
    monkeypatch.setattr(reglas, "hoy_guatemala", lambda ahora_utc=None: del_reloj(ahora_utc) if ahora_utc else DIA)


TABLA = "CONTRASENAS_SOLICITUDES"
REVISION_ANTERIOR = "c2e8b5a41f07"
REVISION_ADOPCION = "03faba6c56e6"


# ---------------------------------------------------------------- acceso (RF-1, RF-2)

def test_sin_sesion_no_entra(client):
    r = client.get(INICIO)
    assert r.status_code == 302 and "/acceso" in r.headers["Location"]


def test_sin_el_modulo_da_403(entrar_como):
    assert entrar_como(crear_usuario("sin_contrasenas")).get(INICIO).status_code == 403


@pytest.mark.parametrize("nivel", ["supervisa", "opera", "administra"])
def test_con_el_modulo_entra_con_cualquier_nivel(entrar_como, nivel):
    c = entrar_como(crear_usuario(f"tesoreria_{nivel}", modulos=["contrasenas"], nivel=nivel))
    r = c.get(INICIO)
    assert r.status_code == 200
    assert "Contraseñas de pago" in r.get_data(as_text=True)


# ---------------------------------------------------------------- tabla del prototipo (NF Datos)

# Así la creó el prototipo (tools/migracion_automate/01_crear_tablas.sql), en la sintaxis de SQLite.
_DDL_PROTOTIPO = f"""
CREATE TABLE "{TABLA}" (
    id INTEGER NOT NULL PRIMARY KEY, msg_id VARCHAR(255) NOT NULL, sender VARCHAR(255) NOT NULL,
    subject VARCHAR(500) NOT NULL, date_received DATETIME NOT NULL, status VARCHAR(50) NOT NULL,
    missing_docs VARCHAR(1000), notificacion VARCHAR(255), contrasena_propuesta TEXT,
    estado_contrasena VARCHAR(30), validacion TEXT, correo_movido VARCHAR(60),
    extracted_empresa VARCHAR(150), extracted_nit VARCHAR(50), extracted_oc TEXT,
    extracted_factura TEXT, file_path VARCHAR(500), created_at DATETIME,
    CONSTRAINT "UQ_{TABLA}_msg_id" UNIQUE (msg_id))
"""

_FILA_PROTOTIPO = f"""
INSERT INTO "{TABLA}" (id, msg_id, sender, subject, date_received, status, missing_docs, notificacion,
    contrasena_propuesta, estado_contrasena, validacion, correo_movido, extracted_empresa, extracted_nit,
    extracted_oc, extracted_factura, file_path, created_at)
VALUES (7, 'AAMk1#OC-44022791', 'proveedor@empresa.test', 'Trámite de contraseña', '2026-12-01 15:30:00',
    'Aceptada', 'Falta la OC', 'Solo log', '{{"encabezado": {{}}}}', 'GENERADA', '{{"emision": "AUTOMATICA"}}',
    'Movido 2026-12-01 10:00', 'CANELLA', '1234567-8', '44022791', '928661614',
    'Contraseñas/CANELLA/OC-44022791', '2026-12-01 09:30:00')
"""


def _filas():
    with db.engine.connect() as conexion:
        return conexion.execute(text(f'SELECT id, sender FROM "{TABLA}"')).all()


def test_el_modelo_lee_las_columnas_que_dejo_el_prototipo(app):
    db.session.execute(text(_FILA_PROTOTIPO))
    s = db.session.get(Solicitud, 7)
    assert (s.msg_id, s.remitente, s.asunto, s.estado, s.motivo) == (
        "AAMk1#OC-44022791", "proveedor@empresa.test", "Trámite de contraseña", "Aceptada", "Falta la OC")
    assert s.recibido == datetime(2026, 12, 1, 15, 30) and s.creado_en == datetime(2026, 12, 1, 9, 30)
    assert (s.notificacion, s.propuesta, s.estado_contrasena, s.validacion, s.correo_movido) == (
        "Solo log", '{"encabezado": {}}', "GENERADA", '{"emision": "AUTOMATICA"}', "Movido 2026-12-01 10:00")
    assert (s.empresa, s.nit, s.ordenes_compra, s.facturas) == ("CANELLA", "1234567-8", "44022791", "928661614")
    assert s.carpeta == "Contraseñas/CANELLA/OC-44022791"


def test_la_migracion_crea_la_tabla_cuando_no_existe(app_vacia):
    upgrade()
    assert TABLA in inspect(db.engine).get_table_names()


def test_la_migracion_adopta_la_tabla_del_prototipo_sin_tocarla(app_vacia):
    upgrade(revision=REVISION_ANTERIOR)
    with db.engine.begin() as conexion:
        conexion.execute(text(_DDL_PROTOTIPO))
        conexion.execute(text(_FILA_PROTOTIPO))
    columnas_antes = [c["name"] for c in inspect(db.engine).get_columns(TABLA)]
    upgrade(revision=REVISION_ADOPCION)
    assert _filas() == [(7, "proveedor@empresa.test")]
    assert [c["name"] for c in inspect(db.engine).get_columns(TABLA)] == columnas_antes


def test_deshacer_la_migracion_nunca_borra_solicitudes(app_vacia):
    upgrade()
    with db.engine.begin() as conexion:
        conexion.execute(text(_FILA_PROTOTIPO))
    downgrade(revision=REVISION_ANTERIOR)
    assert _filas() == [(7, "proveedor@empresa.test")]


def test_deshacer_la_migracion_borra_la_tabla_si_esta_vacia(app_vacia):
    upgrade()
    downgrade(revision=REVISION_ANTERIOR)
    assert TABLA not in inspect(db.engine).get_table_names()


# ---------------------------------------------------------------- reglas copiadas del prototipo (RF-20)
# Trasladadas de tests/unitarias/test_contrasena_propuesta.py (TestEstado, TestTipoEmision),
# test_cartera_tesoreria.py (TestEmisionAutomatica) y test_emision_automatica.py del prototipo
# (commit 6e6193b), sin cambiar ningún resultado esperado.

@pytest.mark.parametrize("niveles, esperado", [
    ([], "LISTA"), (["info"], "LISTA"), (["revisada"], "LISTA"), (["revisar"], "REVISAR"),
    (["revisar", "gerente"], "ASIGNAR_GERENTE"), (["gerente", "bloqueo", "revisar"], "BLOQUEADA"),
])
def test_estado_por_prioridad_de_alertas(niveles, esperado):
    assert reglas.estado([{"nivel": n} for n in niveles]) == esperado


def test_bloqueo_de_autorizador_antiguo_cuenta_como_gerente():
    assert reglas.nivel({"tipo": "autorizador", "nivel": "bloqueo"}) == "gerente"


def _propuesta_emision(condiciones, estado="LISTA", ocs=("42017333",)):
    return {"estado": estado, "encabezado": {"condiciones_ocs": [list(c) for c in condiciones],
                                         "cuentas_ocs": [[oc, ["1"]] for oc in ocs]},
            "lineas": [{"orden_compra": oc, "referencia": f"F{oc}", "verificacion": "FEL"} for oc in ocs]}


@pytest.mark.parametrize("condicion, tipo", [
    ("CONTADO", "MANUAL"), ("8 días", "MANUAL"), ("8 dias", "MANUAL"),
    ("30 dias", "AUTOMATICA"), ("15 días", "AUTOMATICA"), ("30 DÍAS", "AUTOMATICA"), ("3 días", "AUTOMATICA"),
    ("tramite de cheque", "AUTOMATICA"), ("ANTICIPO CONTADO", "AUTOMATICA"),
])
def test_emision_segun_condicion_de_pago_de_sap(condicion, tipo):
    assert reglas.tipo_emision(_propuesta_emision([("42017333", condicion)]))[0] == tipo


def test_una_oc_de_contado_hace_manual_toda_la_contrasena():
    p = _propuesta_emision([("1", "30 dias"), ("2", "CONTADO")], ocs=("1", "2"))
    assert reglas.tipo_emision(p) == ("MANUAL", "Condición de pago OC 2: CONTADO.")


def test_con_alertas_la_emision_es_manual():
    assert reglas.tipo_emision(_propuesta_emision([("42017333", "30 dias")], estado="REVISAR")) == \
        ("MANUAL", "Tiene alertas por revisar.")


def test_la_emision_usa_el_estado_con_las_correcciones_de_quien_valida():
    p = _propuesta_emision([("42017333", "30 dias")], estado="REVISAR")
    assert reglas.tipo_emision(p, estado="LISTA")[0] == "AUTOMATICA"


def _propuesta_cuenta_6(llegada="2026-12-21"):
    p = _propuesta_emision([("42017875", "15 días")], ocs=("42017875",))
    p["encabezado"].update(cuentas_ocs=[["42017875", ["6"]]], fecha_recepcion=llegada)
    p["total"], p["lineas"][0]["total"] = 279.29, 279.29
    return p


_MOTIVO_CUENTA_6 = ("La OC 42017875 tiene cuenta contable que empieza con 6 y el correo llegó el 21/12/2026, después "
                    "del último día de emisión automática del mes (18/12/2026): Tesorería la revisa.")


def test_motivo_de_emision_manual_sin_alertas():
    texto = json.dumps(_propuesta_cuenta_6())
    assert reglas.motivo_emision_manual("PENDIENTE", texto, None) == _MOTIVO_CUENTA_6
    assert reglas.motivo_emision_manual("ERROR", texto, None) == _MOTIVO_CUENTA_6


def test_sin_motivo_de_emision_manual_cuando_no_hace_falta():
    assert reglas.motivo_emision_manual("PENDIENTE", json.dumps(_propuesta_cuenta_6("2026-12-18")), None) is None
    assert reglas.motivo_emision_manual("GENERADA", json.dumps(_propuesta_cuenta_6()), None) is None
    # Ya se ven en el detalle: las alertas y la condición de pago de contado u 8 días
    con_alertas = _propuesta_emision([("42017333", "30 dias")], estado="REVISAR")
    assert reglas.motivo_emision_manual("PENDIENTE", json.dumps(con_alertas), None) is None
    contado = _propuesta_emision([("42017333", "CONTADO")])
    assert reglas.motivo_emision_manual("PENDIENTE", json.dumps(contado), None) is None
    assert reglas.motivo_emision_manual("PENDIENTE", None, None) is None


def test_oc_sin_condicion_en_sap_es_manual():
    p = _propuesta_emision([("1", "30 dias")], ocs=("1", "2"))
    assert reglas.tipo_emision(p) == ("MANUAL", "No se encontró en SAP la condición de pago de la OC 2.")


@pytest.mark.parametrize("verificacion, tipo", [("FEL", "AUTOMATICA"), ("SAP", "AUTOMATICA"),
                                                ("FEL y SAP", "AUTOMATICA"), (None, "MANUAL")])
def test_automatica_solo_con_todos_los_numeros_comprobados(verificacion, tipo):
    p = _propuesta_emision([("1", "30 dias"), ("2", "30 dias")], ocs=("1", "2"))
    p["lineas"][1]["verificacion"] = verificacion
    assert reglas.tipo_emision(p)[0] == tipo
    if tipo == "MANUAL":
        assert "F2" in reglas.tipo_emision(p)[1]


def test_propuesta_anterior_a_la_verificacion_pide_recalcular():
    p = _propuesta_emision([("1", "30 dias")], ocs=("1",))
    p["lineas"][0].pop("verificacion")
    tipo, motivo = reglas.tipo_emision(p)
    assert tipo == "MANUAL" and "Recalcular" in motivo and "antes" in motivo


def test_factura_de_entrega_anterior_no_se_exige():
    p = _propuesta_emision([("1", "30 dias")], ocs=("1",))
    p["lineas"].append({"orden_compra": "1", "referencia": "VIEJA", "de_entrega_previa": True})
    assert reglas.tipo_emision(p)[0] == "AUTOMATICA"


def test_propuesta_anterior_al_cambio_no_se_marca():
    assert reglas.tipo_emision({"estado": "LISTA", "encabezado": {}, "lineas": []})[0] is None


def test_gerente_que_no_salio_del_panel_queda_manual():
    p = _propuesta_emision([("1", "30 dias")], ocs=("1",))
    p["encabezado"]["realizado_por"] = "Compras - Julissa Gomez"
    tipo, motivo = reglas.tipo_emision(p)
    assert tipo == "MANUAL" and "Julissa Gomez" in motivo
    p["encabezado"].pop("realizado_por")
    assert reglas.tipo_emision(p)[0] == "AUTOMATICA"


def test_proveedor_sin_forma_de_pago_queda_en_revision_aunque_la_propuesta_no_traiga_la_alerta():
    p = _propuesta_emision([("42017333", "30 dias")])
    p["encabezado"].update(codigo_proveedor="P000123", forma_pago=None)
    p["alertas"] = []
    assert reglas.estado_propuesta(json.dumps(p), None) == "REVISAR"
    assert reglas.tipo_emision_de(json.dumps(p), None)[0] == "MANUAL"


def test_la_alerta_de_forma_de_pago_guardada_como_bloqueo_ahora_es_para_revisar():
    """Hasta el 18/12/2026 la falta de forma de pago bloqueaba Aceptar; las propuestas guardadas así no bloquean."""
    p = _propuesta_emision([("42017333", "30 dias")])
    p["encabezado"].update(codigo_proveedor="P000123", forma_pago="")
    p["alertas"] = [{"nivel": "bloqueo", "tipo": "forma_pago", "referencia": None, "mensaje": "Texto anterior."}]
    assert reglas.estado_propuesta(json.dumps(p), None) == "REVISAR"
    alerta = reglas.exigir_forma_de_pago(p)["alertas"][0]
    assert alerta["nivel"] == "revisar" and alerta["mensaje"] == reglas.ALERTA_SIN_FORMA_DE_PAGO


def test_no_promete_emision_automatica_si_las_alertas_solo_se_marcaron_revisadas():
    p = _propuesta_emision([("42017333", "30 dias")], estado="REVISAR")
    p["alertas"] = [{"nivel": "revisar", "tipo": "fecha_cheque", "referencia": None, "mensaje": "Feriado"}]
    revisado = json.dumps({"correcciones": {"revisado": "2026-12-01T10:46:52"}})
    tipo, motivo = reglas.tipo_emision_de(json.dumps(p), revisado)
    assert tipo == "MANUAL" and "revisadas" in motivo
    assert reglas.tipo_emision_de(json.dumps(_propuesta_emision([("42017333", "30 dias")])), None)[0] == "AUTOMATICA"


def test_correcciones_de_quien_valida_cambian_el_estado_visible():
    p = _propuesta_emision([("42017333", "30 dias")], estado="BLOQUEADA")
    p["encabezado"]["autorizador_codigo"] = 15
    p["alertas"] = [{"nivel": "bloqueo", "tipo": "autorizador", "referencia": None},
                    {"nivel": "revisar", "tipo": "fecha_cheque", "referencia": None},
                    {"nivel": "bloqueo", "tipo": "duplicado", "referencia": "F9"}]
    correcciones = {"autorizador_codigo": 20, "fecha_cheque": "2026-12-18", "lineas_quitadas": ["F9"]}
    assert reglas.estado_propuesta(json.dumps(p), json.dumps({"correcciones": correcciones})) == "LISTA"
    assert reglas.tipo_emision_de(json.dumps(p), json.dumps({"correcciones": correcciones}))[0] == "MANUAL"


@pytest.mark.parametrize("texto", [None, "", "no es json", "[1, 2"])
def test_json_ilegible_se_lee_como_vacio(texto):
    assert reglas.json_cargar(texto) is None
    assert reglas.estado_propuesta(texto, None) is None and reglas.tipo_emision_de(texto, None) == (None, None)


def test_normal_quita_tildes_y_signos():
    assert reglas.normal("  8 días, ¡Ya!  ") == "8 DIAS YA"


# ---------------------------------------------------------------- rango, orden y conteos (RF-4, RF-5, RF-7, RF-11)

HOY = date(2026, 12, 2)


@pytest.mark.parametrize("desde, hasta, esperado", [
    (None, None, (HOY, HOY)),                                   # sin fechas: hoy (RF-4)
    ("2026-11-28", "2026-12-01", (date(2026, 11, 28), date(2026, 12, 1))),
    ("2026-12-01", "2026-11-28", (date(2026, 11, 28), date(2026, 12, 1))),   # al revés: se intercambian
    ("no-es-fecha", "2026-02-31", (HOY, HOY)),                  # fechas inválidas, se toma hoy
    ("2026-11-30", "", (date(2026, 11, 30), HOY)),
])
def test_rango_de_fechas(desde, hasta, esperado):
    assert reglas.rango(desde, hasta, HOY) == esperado


def test_el_rango_cubre_los_dias_completos_de_guatemala_en_utc():
    assert reglas.limites_utc(date(2026, 12, 1), date(2026, 12, 1)) == (
        datetime(2026, 12, 1, 6, 0), datetime(2026, 12, 2, 6, 0))


def test_borde_de_medianoche():
    # 05:59 UTC del 02/12 son las 23:59 del 01/12 en Guatemala: es del día 01/12.
    inicio, fin = reglas.limites_utc(date(2026, 12, 1), date(2026, 12, 1))
    recibido = datetime(2026, 12, 2, 5, 59)
    assert inicio <= recibido < fin
    assert reglas.a_hora_local(recibido) == datetime(2026, 12, 1, 23, 59)
    assert reglas.hoy_guatemala(datetime(2026, 12, 2, 5, 59)) == date(2026, 12, 1)


def _s(ident, recibido, estado_contrasena=None, msg_id=None, estado="Aceptada", dia_trabajo=None):
    return SimpleNamespace(id=ident, recibido=recibido, estado_contrasena=estado_contrasena,
                           msg_id=msg_id or f"M{ident}", estado=estado, dia_trabajo=dia_trabajo)


def test_orden_por_dia_y_las_generadas_al_final_de_cada_dia():
    filas = [
        _s(1, datetime(2026, 12, 1, 15, 0), "GENERADA"),
        _s(2, datetime(2026, 12, 1, 14, 0)),
        _s(3, datetime(2026, 12, 2, 16, 0), "GENERADA"),
        _s(4, datetime(2026, 12, 2, 15, 0), "PENDIENTE"),
        _s(5, datetime(2026, 12, 2, 17, 0)),
        _s(6, datetime(2026, 12, 2, 5, 0)),   # 23:00 del 01/12 en Guatemala: es del día 01/12
    ]
    assert [f.id for f in reglas.ordenar(filas, HOY)] == [5, 4, 3, 6, 2, 1]


# ---------------------------------------------------------------- lo pendiente pasa al día siguiente (17/12/2026)

DIA_16, DIA_17, DIA_18 = date(2026, 12, 16), date(2026, 12, 17), date(2026, 12, 18)
LLEGO_EL_16 = datetime(2026, 12, 17, 1, 40)   # 19:40 del 16/12 en Guatemala


@pytest.mark.parametrize("estado_contrasena", reglas.ESTADOS_EN_TRAMITE)
def test_lo_que_sigue_en_tramite_esta_en_el_dia_de_hoy(estado_contrasena):
    s = _s(1, LLEGO_EL_16, estado_contrasena, dia_trabajo=DIA_16)
    assert reglas.dia_en_lista(s, DIA_17) == DIA_17
    assert reglas.dia_en_lista(s, DIA_18) == DIA_18   # y así todos los días, mientras no se resuelva


@pytest.mark.parametrize("estado_contrasena", ["GENERADA", "RECHAZADA", "ANULADA", "COMPLETADA_EN_OTRO", None])
def test_lo_resuelto_se_queda_en_su_dia(estado_contrasena):
    assert reglas.dia_en_lista(_s(1, LLEGO_EL_16, estado_contrasena, dia_trabajo=DIA_16), DIA_17) == DIA_16


def test_lo_que_paso_de_dia_y_se_genero_se_queda_en_el_dia_en_que_se_genero():
    generada_el_17 = _s(1, LLEGO_EL_16, "GENERADA", dia_trabajo=DIA_17)
    assert reglas.dia_en_lista(generada_el_17, DIA_18) == DIA_17


def test_sin_dia_de_trabajo_cuenta_el_de_llegada_en_guatemala():
    assert reglas.dia_de_llegada(LLEGO_EL_16) == DIA_16
    assert reglas.dia_en_lista(_s(1, LLEGO_EL_16, "GENERADA"), DIA_17) == DIA_16
    assert reglas.dia_en_lista(_s(1, LLEGO_EL_16, "PENDIENTE"), DIA_17) == DIA_17


def test_lo_que_paso_de_dia_se_ordena_con_las_de_hoy_antes_de_las_generadas():
    filas = [
        _s(1, datetime(2026, 12, 17, 16, 0), "GENERADA", dia_trabajo=DIA_17),   # 10:00 del 17/12
        _s(2, datetime(2026, 12, 17, 15, 0), "PENDIENTE", dia_trabajo=DIA_17),  # 09:00 del 17/12
        _s(3, LLEGO_EL_16, "PENDIENTE", dia_trabajo=DIA_16),                    # pasa al 17/12
        _s(4, datetime(2026, 12, 16, 22, 0), "GENERADA", dia_trabajo=DIA_16),   # se queda en el 16/12
    ]
    assert [f.id for f in reglas.ordenar(filas, DIA_17)] == [2, 3, 1, 4]


def test_cuenta_correos_y_no_solicitudes():
    filas = [
        _s(1, None, msg_id="A#OC-1"), _s(2, None, msg_id="A#OC-2"),                     # aceptado
        _s(3, None, msg_id="B", estado="Rechazada"),                                    # rechazado
        _s(4, None, msg_id="C#OC-1", estado="Rechazada"), _s(5, None, msg_id="C#OC-2", estado="Rechazada"),
        _s(6, None, msg_id="D#OC-1"), _s(7, None, msg_id="D#OC-2", estado="Rechazada"),  # mixto
    ]
    assert reglas.contar_correos(filas) == {"aceptados": 1, "rechazados": 2, "mixtos": 1}
    assert reglas.correos_distintos(filas) == 4


def test_sin_solicitudes_los_conteos_son_cero():
    assert reglas.contar_correos([]) == {"aceptados": 0, "rechazados": 0, "mixtos": 0}
    assert reglas.correos_distintos([]) == 0


# ---------------------------------------------------------------- STOD de pruebas, solo lectura (RF-10, RF-19)

CONFIG_STOD = {"CONTRASENAS_STOD_SERVIDOR": "srv-pruebas", "CONTRASENAS_STOD_BASE": "STOD_PRUEBAS",
               "CONTRASENAS_STOD_USUARIO": "lector", "CONTRASENAS_STOD_CONTRASENA": "secreta"}


@pytest.fixture
def config_stod(monkeypatch):
    for nombre, valor in CONFIG_STOD.items():
        monkeypatch.setenv(nombre, valor)
    return configuracion.leer()


def test_si_falta_configuracion_de_stod_dice_cual(monkeypatch):
    for nombre in CONFIG_STOD:
        monkeypatch.delenv(nombre, raising=False)
    monkeypatch.setenv("CONTRASENAS_STOD_SERVIDOR", "srv-pruebas")
    with pytest.raises(configuracion.ConfiguracionIncompleta) as error:
        configuracion.leer()
    mensaje = str(error.value)
    assert "CONTRASENAS_STOD_BASE" in mensaje and "CONTRASENAS_STOD_USUARIO" in mensaje
    assert "CONTRASENAS_STOD_CONTRASENA" in mensaje and "CONTRASENAS_STOD_SERVIDOR" not in mensaje


def test_la_configuracion_de_stod_tiene_valores_por_defecto_razonables(config_stod):
    assert config_stod.timeout == 10 and config_stod.driver == "ODBC Driver 17 for SQL Server"
    assert "secreta" not in repr(config_stod)


class _CursorFalso:
    def __init__(self, conexion):
        self.conexion, self.description, self._filas = conexion, None, []

    def execute(self, sql, params=()):
        self.conexion.consultas.append((sql, tuple(params)))
        columnas, filas = self.conexion.respuesta(sql, tuple(params))
        self.description = [(c,) for c in columnas]
        self._filas = filas

    def fetchall(self):
        return self._filas


class _ConexionFalsa:
    def __init__(self, respuesta=lambda sql, params: ([], [])):
        self.consultas, self.respuesta, self.cerrada = [], respuesta, False

    def cursor(self):
        return _CursorFalso(self)

    def close(self):
        self.cerrada = True


def test_stod_rechaza_todo_lo_que_no_sea_una_consulta(config_stod):
    conexion = _ConexionFalsa()
    stod = StodPruebas(config_stod, conectar=lambda *a, **k: conexion)
    for sql in ("UPDATE CPRO_ContrasenasMaestro SET Estado = 'A'", "EXEC CPRO_AnularContrasena 1",
                "SELECT 1; DELETE FROM CPRO_Autorizadores", "SELECT * INTO copia FROM CPRO_Unidades"):
        with pytest.raises(ValueError):
            stod._consultar(sql)
    assert conexion.consultas == []


def test_gerente_vigente_por_lotes_de_500(config_stod):
    conexion = _ConexionFalsa(lambda sql, params: (
        ["Contrasena", "Estado", "Autorizador", "AutorizadorNombre"], [(i, "P", 15, "ANA - COMPRAS") for i in params]))
    stod = StodPruebas(config_stod, conectar=lambda *a, **k: conexion)
    actuales = stod.contrasenas_actuales(range(1, 1201))
    assert [len(p) for _, p in conexion.consultas] == [500, 500, 200]
    assert len(actuales) == 1200 and actuales[7] == {"Contrasena": 7, "Estado": "P", "Autorizador": 15,
                                                     "AutorizadorNombre": "ANA - COMPRAS"}
    assert all("CPRO_ContrasenasMaestro" in sql for sql, _ in conexion.consultas) and conexion.cerrada


def test_ids_vacios_o_invalidos_no_consultan_stod(config_stod):
    conexion = _ConexionFalsa()
    stod = StodPruebas(config_stod, conectar=lambda *a, **k: conexion)
    assert stod.contrasenas_actuales([None, "", "abc"]) == {}
    assert conexion.consultas == []


def test_autorizadores_de_una_empresa(config_stod):
    conexion = _ConexionFalsa(lambda sql, params: (["Autorizador", "Nombre"], [(15, "ANA LOPEZ - COMPRAS")]))
    stod = StodPruebas(config_stod, conectar=lambda *a, **k: conexion)
    assert stod.autorizadores(1) == [{"Autorizador": 15, "Nombre": "ANA LOPEZ - COMPRAS"}]
    assert conexion.consultas[0][1] == (1,) and "CPRO_Autorizadores" in conexion.consultas[0][0]


def test_si_stod_no_responde_el_error_es_claro_y_sin_datos_tecnicos(config_stod):
    def falla(*a, **k):
        raise RuntimeError("[08001] [Microsoft][ODBC Driver 17] TCP Provider: timeout, PWD=secreta")
    stod = StodPruebas(config_stod, conectar=falla)
    with pytest.raises(StodNoDisponible) as error:
        stod.contrasenas_actuales([1])
    assert str(error.value) == f"No se pudo consultar {config_stod.nombre}."   # «srv-pruebas» no es el .70: «STOD»
    assert "secreta" not in str(error.value) and "ODBC" not in str(error.value)


# ---------------------------------------------------------------- gerente de cada solicitud (RF-9, RF-10, RF-19)

class StodSimulado:
    """Doble de FuenteStod: contraseñas vigentes y autorizadores por empresa, o caído."""

    def __init__(self, contrasenas=None, autorizadores=None, caido=False):
        self.contrasenas, self.por_empresa, self.caido = contrasenas or {}, autorizadores or {}, caido
        self.consultas = []

    def contrasenas_actuales(self, ids):
        ids = list(ids)
        self.consultas.append(("contrasenas", ids))
        if self.caido:
            raise StodNoDisponible("No se pudo consultar STOD de pruebas.")
        return {i: self.contrasenas[i] for i in ids if i in self.contrasenas}

    def autorizadores(self, id_empresa):
        self.consultas.append(("autorizadores", id_empresa))
        if self.caido:
            raise StodNoDisponible("No se pudo consultar STOD de pruebas.")
        return self.por_empresa.get(id_empresa, [])


def _solicitud(ident, estado="Aceptada", estado_contrasena="PENDIENTE", encabezado=None, validacion=None):
    propuesta = {"encabezado": encabezado, "alertas": [], "lineas": []} if encabezado is not None else None
    return SimpleNamespace(id=ident, estado=estado, estado_contrasena=estado_contrasena,
                           propuesta=json.dumps(propuesta) if propuesta else None,
                           validacion=json.dumps(validacion) if validacion else None)


def _generada(ident, contrasena):
    return _solicitud(ident, estado_contrasena="GENERADA", encabezado={"autorizador_codigo": 15},
                      validacion={"stod": {"contrasena": contrasena, "serie": "A", "numero": 1}})


VIGENTE = {"Contrasena": 900, "Estado": "P ", "Autorizador": 20, "AutorizadorNombre": "LUIS PAZ - VENTAS"}


def test_generada_toma_el_gerente_vigente_en_stod():
    r = consulta.gerentes_de([_generada(1, 900)], StodSimulado({900: VIGENTE}))
    assert r.gerentes == {1: (20, "LUIS PAZ - VENTAS")} and r.vigentes == {1: VIGENTE} and r.aviso is None


def test_generada_anulada_en_stod_no_tiene_gerente():
    anulada = dict(VIGENTE, Estado="A")
    r = consulta.gerentes_de([_generada(1, 900), _generada(2, 901)], StodSimulado({900: anulada}))
    assert r.gerentes == {} and r.vigentes == {}


def test_pendiente_usa_el_gerente_de_la_propuesta():
    s = _solicitud(1, encabezado={"autorizador_codigo": 15, "autorizador_nombre": " ana lopez - compras "})
    stod = StodSimulado()
    assert consulta.gerentes_de([s], stod).gerentes == {1: (15, "ANA LOPEZ - COMPRAS")}
    assert stod.consultas == []


def test_gerente_elegido_por_quien_valida_busca_su_nombre_en_stod():
    s = _solicitud(1, encabezado={"autorizador_codigo": 15, "autorizador_nombre": "ANA", "id_empresa": 3},
                   validacion={"correcciones": {"autorizador_codigo": 20}})
    stod = StodSimulado(autorizadores={3: [{"Autorizador": 20, "Nombre": "Luis Paz - Ventas "}]})
    assert consulta.gerentes_de([s], stod).gerentes == {1: (20, "LUIS PAZ - VENTAS")}


def test_si_no_encuentra_el_nombre_queda_con_su_codigo():
    s = _solicitud(1, encabezado={"autorizador_codigo": 15, "id_empresa": 3},
                   validacion={"correcciones": {"autorizador_codigo": 20}})
    assert consulta.gerentes_de([s], StodSimulado()).gerentes == {1: (20, "AUTORIZADOR 20")}
    assert consulta.gerentes_de([s], StodSimulado(caido=True)).gerentes == {1: (20, "AUTORIZADOR 20")}


def test_rechazadas_y_sin_propuesta_no_tienen_gerente():
    filas = [_solicitud(1, estado="Rechazada", encabezado={"autorizador_codigo": 15}), _solicitud(2)]
    assert consulta.gerentes_de(filas, StodSimulado()).gerentes == {}


def test_si_stod_no_responde_las_generadas_quedan_sin_gerente_y_se_avisa():
    pendiente = _solicitud(2, encabezado={"autorizador_codigo": 15, "autorizador_nombre": "ANA"})
    r = consulta.gerentes_de([_generada(1, 900), pendiente], StodSimulado(caido=True))
    assert r.gerentes == {2: (15, "ANA")} and r.vigentes == {}
    assert r.aviso == "No se pudo leer de STOD el gerente de las contraseñas generadas."


def test_sin_generadas_no_consulta_stod():
    stod = StodSimulado()
    consulta.gerentes_de([_solicitud(1, encabezado={"autorizador_codigo": 15, "autorizador_nombre": "ANA"})], stod)
    assert stod.consultas == []


# ---------------------------------------------------------------- armado de la lista (RF-8, RF-9, RF-10)

DIA = date(2026, 12, 1)   # 06:00 UTC del 01/12 a 06:00 UTC del 02/12


def _guardar(ident, hora=15, estado="Aceptada", estado_contrasena="PENDIENTE", gerente=None, contrasena=None,
             msg_id=None, dia=1, **otros):
    encabezado = {"autorizador_codigo": gerente[0], "autorizador_nombre": gerente[1]} if gerente else None
    validacion = {"stod": {"contrasena": contrasena, "serie": "A", "numero": ident}} if contrasena else None
    db.session.add(Solicitud(
        id=ident, msg_id=msg_id or f"M{ident}", remitente="p@x.test", asunto=f"Trámite {ident}",
        recibido=datetime(2026, 12, dia, hora, 0), estado=estado, estado_contrasena=estado_contrasena,
        propuesta=json.dumps({"encabezado": encabezado, "alertas": [], "lineas": []}) if encabezado else None,
        validacion=json.dumps(validacion) if validacion else None, **otros))
    db.session.commit()


ANA, LUIS = (15, "ANA - COMPRAS"), (20, "LUIS - VENTAS")


def _pantalla(stod=None, **args):
    args.setdefault("desde", "2026-12-01")
    args.setdefault("hasta", "2026-12-01")
    return consulta.pantalla(args, hoy=DIA, obtener_stod=lambda: stod or StodSimulado())


def test_lista_del_dia_con_conteos(app):
    _guardar(1, msg_id="A#1"), _guardar(2, msg_id="A#2", estado="Rechazada"), _guardar(3, estado="Rechazada")
    _guardar(4, dia=2, hora=7)   # 01:00 del 02/12 en Guatemala: otro día
    p = _pantalla()
    assert (p.desde, p.hasta) == (DIA, DIA)
    assert sorted(s.id for s in p.pagina.items) == [1, 2, 3]
    assert p.conteos == {"aceptados": 0, "rechazados": 1, "mixtos": 1} and p.correos_tabla == 2
    assert p.aviso is None


def test_filtro_por_estado(app):
    _guardar(1), _guardar(2, estado="Rechazada")
    assert [s.id for s in _pantalla(estado="Rechazada").pagina.items] == [2]
    assert [s.id for s in _pantalla(estado="Aceptada").pagina.items] == [1]
    assert len(_pantalla(estado="Otra cosa").pagina.items) == 2   # estado desconocido: sin filtro
    assert _pantalla(estado="Rechazada").conteos == {"aceptados": 1, "rechazados": 1, "mixtos": 0}


def test_opciones_de_gerente_con_generadas_y_pendientes(app):
    _guardar(1, gerente=LUIS), _guardar(2, gerente=ANA)
    _guardar(3, estado_contrasena="GENERADA", gerente=ANA, contrasena=900)
    _guardar(4, estado="Rechazada")
    stod = StodSimulado({900: dict(VIGENTE, Autorizador=15, AutorizadorNombre="ANA - COMPRAS")})
    p = _pantalla(stod)
    assert p.opciones == [{"codigo": 15, "nombre": "ANA - COMPRAS", "generadas": 1, "pendientes": 1},
                          {"codigo": 20, "nombre": "LUIS - VENTAS", "generadas": 0, "pendientes": 1}]


def test_filtro_por_gerente_y_combinado_con_estado(app):
    _guardar(1, gerente=LUIS), _guardar(2, gerente=ANA), _guardar(3, estado="Rechazada")
    assert [s.id for s in _pantalla(gerente="15").pagina.items] == [2]
    assert _pantalla(gerente="15").gerente["nombre"] == "ANA - COMPRAS"
    assert _pantalla(gerente="15", estado="Rechazada").pagina.items == []
    p = _pantalla(gerente="99")   # gerente que no está en el rango: se ignora, como en el prototipo
    assert p.gerente is None and len(p.pagina.items) == 3


def test_buscar_por_oc_en_aceptadas_y_rechazadas(app):
    # Tesorería (18/12/2026): buscar el correo de una OC, con las mismas fechas y el estado elegido
    _guardar(1, ordenes_compra="44022721 / 44022605"), _guardar(2, estado="Rechazada", ordenes_compra="44022721")
    _guardar(3, ordenes_compra="42017948"), _guardar(4)
    assert sorted(s.id for s in _pantalla(oc="44022721").pagina.items) == [1, 2]
    assert [s.id for s in _pantalla(oc="44022721", estado="Rechazada").pagina.items] == [2]
    assert [s.id for s in _pantalla(oc="44022721", estado="Aceptada").pagina.items] == [1]
    assert [s.id for s in _pantalla(oc="4402260").pagina.items] == [1]   # basta parte del número
    p = _pantalla(oc=" OC 42017948 ")
    assert [s.id for s in p.pagina.items] == [3] and p.oc == "42017948" and p.correos_tabla == 1
    assert p.conteos == {"aceptados": 3, "rechazados": 1, "mixtos": 0}   # las tarjetas siguen contando todo
    p = _pantalla(oc="sin número")
    assert p.oc is None and len(p.pagina.items) == 4


def test_si_la_oc_no_esta_en_la_lista_dice_donde_esta(app):
    _guardar(1, ordenes_compra="44022721")
    _guardar(2, estado="Rechazada", estado_contrasena=None, ordenes_compra="42017948", numero_rechazada=7)
    _guardar(3, dia=2, estado="Rechazada", estado_contrasena=None, ordenes_compra="42017948", numero_rechazada=54)
    _guardar(4, dia=2, estado="Rechazada", estado_contrasena=None, ordenes_compra="142017948")
    p = _pantalla(oc="42017948", estado="Aceptada")
    assert p.pagina.items == []
    assert p.otras == [{"estado": "Rechazada", "numero": 54, "dia": date(2026, 12, 2)},
                       {"estado": "Rechazada", "numero": None, "dia": date(2026, 12, 2)},
                       {"estado": "Rechazada", "numero": 7, "dia": DIA}]
    assert _pantalla(oc="99999999").otras == []
    assert _pantalla(oc="44022721").otras == []   # con resultados no hace falta buscar en otras fechas


def test_paginacion(app):
    for i in range(1, 21):
        _guardar(i, hora=8 + i % 12)
    assert (len(_pantalla().pagina.items), _pantalla(pagina="2").pagina.page) == (15, 2)
    assert len(_pantalla(pagina="2").pagina.items) == 5
    assert _pantalla(pagina="99").pagina.page == 2


def test_las_consultas_a_la_base_no_crecen_con_las_filas(app):
    for i in range(1, 4):
        _guardar(i, gerente=ANA)
    with contar_consultas() as pocas:
        _pantalla()
    for i in range(4, 40):
        _guardar(i, gerente=ANA, estado_contrasena="GENERADA", contrasena=900 + i)
    with contar_consultas() as muchas:
        _pantalla()
    assert muchas[0] == pocas[0]


def test_sin_configuracion_de_stod_avisa_cual_falta_y_no_se_conecta(app):
    _guardar(1, estado_contrasena="GENERADA", gerente=ANA, contrasena=900)

    def sin_configurar():
        raise configuracion.ConfiguracionIncompleta("Faltan variables en .env: CONTRASENAS_STOD_BASE")
    p = consulta.pantalla({"desde": "2026-12-01"}, hoy=DIA, obtener_stod=sin_configurar)
    assert "CONTRASENAS_STOD_BASE" in p.aviso and p.gerentes == {}


def _ids_del_dia(desde, hoy, hasta=None):
    args = {"desde": desde.isoformat(), "hasta": (hasta or desde).isoformat()}
    return [s.id for s in consulta.pantalla(args, hoy=hoy, obtener_stod=StodSimulado).pagina.items]


def test_la_lista_de_hoy_trae_lo_pendiente_de_ayer_y_ayer_se_queda_con_lo_resuelto(app):
    _guardar(1, dia=16)                                                  # pendiente del 16/12
    _guardar(2, dia=16, estado_contrasena="GENERADA")
    _guardar(3, dia=16, estado="Rechazada", estado_contrasena=None)
    _guardar(4, dia=17)                                                  # llegó hoy
    assert _ids_del_dia(DIA_17, hoy=DIA_17) == [4, 1]
    assert _ids_del_dia(DIA_16, hoy=DIA_17) == [3, 2]
    assert sorted(_ids_del_dia(DIA_16, hoy=DIA_17, hasta=DIA_17)) == [1, 2, 3, 4]   # una sola vez cada una


def test_lo_que_paso_de_dia_y_se_genera_no_se_va_de_la_lista_en_que_se_genero(app):
    _guardar(1, dia=16)
    Solicitud.pasar_pendientes_a(DIA_17)   # el robot, al empezar el 17/12
    db.session.get(Solicitud, 1).estado_contrasena = "GENERADA"
    db.session.commit()
    assert (_ids_del_dia(DIA_17, hoy=DIA_17), _ids_del_dia(DIA_16, hoy=DIA_17)) == ([1], [])
    assert (_ids_del_dia(DIA_17, hoy=DIA_18), _ids_del_dia(DIA_18, hoy=DIA_18)) == ([1], [])


def test_el_robot_pasa_a_hoy_solo_lo_que_sigue_en_tramite(app):
    _guardar(1, dia=16), _guardar(2, dia=16, estado_contrasena="ERROR"), _guardar(3, dia=16, estado_contrasena="GENERADA")
    _guardar(4, dia=16, estado="Rechazada", estado_contrasena=None), _guardar(5, dia=17)
    assert Solicitud.pasar_pendientes_a(DIA_17) == 2
    db.session.expire_all()
    assert {s.id: s.dia_trabajo.day for s in Solicitud.query} == {1: 17, 2: 17, 3: 16, 4: 16, 5: 17}
    assert Solicitud.pasar_pendientes_a(DIA_17) == 0


def test_una_solicitud_nueva_toma_su_dia_de_llegada_en_guatemala(app):
    _guardar(1, dia=17, hora=5)   # 23:00 del 16/12 en Guatemala
    assert db.session.get(Solicitud, 1).dia_trabajo == DIA_16


def test_una_fila_sin_dia_de_trabajo_sale_en_su_dia_de_llegada(app):
    db.session.execute(text(_FILA_PROTOTIPO))   # generada, llegó el 01/12 a las 09:30 de Guatemala
    db.session.execute(text(_FILA_PROTOTIPO.replace("(7, 'AAMk1#", "(8, 'AAMk2#").replace("'GENERADA'", "'PENDIENTE'")))
    db.session.commit()
    assert db.session.get(Solicitud, 7).dia_trabajo is None
    assert (_ids_del_dia(DIA, hoy=DIA_17), _ids_del_dia(DIA_17, hoy=DIA_17)) == ([7], [8])
    assert Solicitud.pasar_pendientes_a(DIA_17) == 1
    db.session.expire_all()
    assert (db.session.get(Solicitud, 7).dia_trabajo, db.session.get(Solicitud, 8).dia_trabajo) == (None, DIA_17)


# ---------------------------------------------------------------- insignias (RF-6, RF-20)

def _propuesta_json(alertas=(), condicion="30 dias"):
    p = _propuesta_emision([("42017333", condicion)])
    p["alertas"] = list(alertas)
    p["estado"] = reglas.estado(p["alertas"])
    return json.dumps(p)


@pytest.mark.parametrize("estado_contrasena, texto, color", [
    ("VALIDADA", "Validada", "green"), ("GENERADA", "Generada", "green"), ("RECHAZADA", "Rechazada", "red"),
    ("ANULADA", "Anulada", "red"), ("ESPERANDO_OC", "Esperando OC", "yellow"),
    ("COMPLETADA_EN_OTRO", "Completada en otro", "yellow"),
])
def test_insignia_de_las_contrasenas_ya_resueltas(estado_contrasena, texto, color):
    i = reglas.insignia_contrasena(estado_contrasena, _propuesta_json(), None)
    assert (i["texto"], i["color"], i["emision"]) == (texto, color, None)


@pytest.mark.parametrize("alertas, texto, color", [
    ([], "Validar", "green"),
    ([{"nivel": "revisar", "tipo": "fecha_cheque"}], "Revisar y validar", "yellow"),
    ([{"nivel": "bloqueo", "tipo": "autorizador"}], "Asignar gerente", "yellow"),
    ([{"nivel": "bloqueo", "tipo": "duplicado"}], "Bloqueada", "red"),
])
def test_insignia_de_las_pendientes_segun_sus_alertas(alertas, texto, color):
    i = reglas.insignia_contrasena("PENDIENTE", _propuesta_json(alertas), None)
    assert (i["texto"], i["color"]) == (texto, color)


def test_insignia_indica_si_la_emision_seria_automatica_o_manual():
    automatica = reglas.insignia_contrasena("PENDIENTE", _propuesta_json(), None)["emision"]
    manual = reglas.insignia_contrasena("PENDIENTE", _propuesta_json(condicion="CONTADO"), None)["emision"]
    assert automatica["tipo"] == "Automática" and manual["tipo"] == "Manual" and "CONTADO" in manual["motivo"]


def test_generada_automaticamente_se_distingue():
    automatica = json.dumps({"emision": "AUTOMATICA", "stod": {"serie": "A", "numero": 87927}})
    assert reglas.insignia_contrasena("GENERADA", _propuesta_json(), automatica)["emitida_automatica"]
    assert not reglas.insignia_contrasena("GENERADA", _propuesta_json(), json.dumps({"emision": "MANUAL"}))["emitida_automatica"]
    assert reglas.numero_contrasena(automatica) == "A-87927" and reglas.numero_contrasena(None) is None


def _sin_correo(correos=0):
    p = json.loads(_propuesta_json())
    p["encabezado"]["correos_proveedor"] = correos
    return json.dumps(p)


@pytest.mark.parametrize("estado_contrasena, avisa", [
    ("PENDIENTE", True), ("ESPERANDO_OC", True), ("VALIDADA", True), ("GENERADA", True),
    ("RECHAZADA", False), ("ANULADA", False), ("COMPLETADA_EN_OTRO", False),
])
def test_insignia_avisa_si_el_proveedor_no_tiene_correo_en_stod(estado_contrasena, avisa):
    assert reglas.insignia_contrasena(estado_contrasena, _sin_correo(), None)["sin_correo"] is avisa
    assert reglas.insignia_contrasena(estado_contrasena, _sin_correo(1), None)["sin_correo"] is False
    assert reglas.insignia_contrasena(estado_contrasena, _propuesta_json(), None)["sin_correo"] is False


def test_la_lista_avisa_si_el_proveedor_no_tiene_correo_en_stod(app, tesoreria, stod_vista):
    db.session.add(Solicitud(id=1, msg_id="M1", remitente="ventas@proveedor.test", asunto="OC 44022791",
                             recibido=datetime(2026, 12, 1, 15, 0), estado="Aceptada", estado_contrasena="PENDIENTE",
                             propuesta=_sin_correo()))
    db.session.commit()
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)
    assert "Sin correo en STOD" in html and "se envía a quien mandó el correo (ventas@proveedor.test)" in html


def test_sin_propuesta_no_hay_insignia():
    assert reglas.insignia_contrasena(None, None, None) is None


# ---------------------------------------------------------------- pantalla de la lista (RF-4 a RF-12, RF-18)

def _eventos(app):
    for h in logging.getLogger().handlers:
        h.flush()
    return buscar_logs(app.config["LOG_DIR"], modulo="contrasenas")


@pytest.fixture
def tesoreria(entrar_como):
    return entrar_como(crear_usuario("tesoreria", modulos=["contrasenas"]))


@pytest.fixture
def stod_vista(monkeypatch):
    stod = StodSimulado()
    monkeypatch.setattr(views, "fuente_stod", lambda: stod)
    return stod


def test_la_lista_marca_lo_que_viene_de_otro_dia(app, tesoreria, stod_vista, monkeypatch):
    monkeypatch.setattr(reglas, "hoy_guatemala", lambda ahora_utc=None: DIA_17)
    _guardar(1, dia=16), _guardar(2, dia=17)
    filas = tesoreria.get(f"{INICIO}?desde=2026-12-17&hasta=2026-12-17").get_data(as_text=True).split("<tr ")
    marcadas = {ident: "Viene de otro día" in next(f for f in filas if f"Trámite {ident}<" in f) for ident in (1, 2)}
    assert marcadas == {1: True, 2: False}


def test_el_paquete_del_gerente_toma_las_fechas_de_la_lista(app, monkeypatch):
    _guardar(1, dia=16, estado_contrasena="GENERADA", dia_trabajo=DIA_17, gerente=LUIS, contrasena=900)
    stod = StodSimulado({900: dict(VIGENTE, Autorizador=20)})
    monkeypatch.setattr(views, "fuente_stod", lambda: stod)
    assert [s.id for s, _ in paquete_gerente.generadas_del_gerente(20, DIA_17, DIA_17)] == [1]
    assert paquete_gerente.generadas_del_gerente(20, DIA_16, DIA_16) == []


def test_la_lista_muestra_las_columnas_del_prototipo(app, tesoreria, stod_vista):
    db.session.add(Solicitud(
        id=1, msg_id="M1", remitente="ventas@proveedor.test", asunto="Trámite de contraseña OC 44022791",
        recibido=datetime(2026, 12, 1, 15, 0), estado="Aceptada", estado_contrasena="PENDIENTE",
        empresa="DISTRIBUIDORA EJEMPLO", nit="1234567-8", carpeta="Contraseñas/CANELLA/OC-44022791",
        motivo="Falta la OC 2", notificacion="Solo log", propuesta=_propuesta_json()))
    db.session.commit()
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)
    for texto in ("Fecha y hora", "Remitente", "Asunto", "Proveedor / NIT", "Estado", "Ubicación", "Contraseña STOD",
                  "01/12/2026 09:00", "ventas@proveedor.test", "Trámite de contraseña OC 44022791",
                  "DISTRIBUIDORA EJEMPLO", "1234567-8", "Aceptada", "Contraseñas/CANELLA/OC-44022791",
                  "Falta la OC 2", "Solo log", "Validar", "Automática"):
        assert texto in html, texto


def test_rechazada_muestra_su_motivo_en_ubicacion(app, tesoreria, stod_vista):
    _guardar(1, estado="Rechazada")
    db.session.get(Solicitud, 1).motivo = "OC ya pagada"
    db.session.commit()
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&estado=").get_data(as_text=True)
    assert "Motivo:" in html and "OC ya pagada" in html


def test_la_lista_muestra_conteos_nota_de_mixtos_y_numero_de_contrasena(app, tesoreria, stod_vista):
    _guardar(1, msg_id="A#1"), _guardar(2, msg_id="A#2", estado="Rechazada"), _guardar(3, estado="Rechazada")
    _guardar(4, estado_contrasena="GENERADA", gerente=ANA, contrasena=900)
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)
    assert "Correos aceptados" in html and "Correos rechazados" in html
    assert "1 correo con contraseñas aceptadas y rechazadas" in html
    assert "A-4" in html


def test_la_lista_avisa_si_stod_no_responde(app, tesoreria, monkeypatch):
    monkeypatch.setattr(views, "fuente_stod", lambda: StodSimulado(caido=True))
    _guardar(1, estado_contrasena="GENERADA", contrasena=900)
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)
    assert consulta.AVISO_STOD in html and "Traceback" not in html


def test_un_dia_sin_solicitudes(app, tesoreria, stod_vista):
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)
    assert "No hay solicitudes" in html


def test_la_lista_ofrece_el_filtro_de_gerente_con_sus_numeros(app, tesoreria, stod_vista):
    _guardar(1, gerente=ANA)
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)
    assert "ANA - COMPRAS" in html and "0 generadas · 1 pendiente" in html


def test_consultar_la_lista_queda_en_el_log(app, tesoreria, stod_vista):
    tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&estado=Aceptada&gerente=15&pagina=2")
    evento = next(e for e in _eventos(app) if e["evento"] == "contrasenas.lista.consultada")
    assert evento["usuario"] == "tesoreria"
    assert evento["datos"] == {"desde": "2026-12-01", "hasta": "2026-12-01", "estado": "Aceptada",
                               "gerente": None, "oc": None, "pagina": 1}


# ---------------------------------------------------------------- pantalla de detalle (RF-12 a RF-17)

PROPUESTA_COMPLETA = {
    "estado": "REVISAR", "total": "1,620.00",
    "encabezado": {"empresa": "CANELLA, S.A.", "proveedor_nombre": "DISTRIBUIDORA EJEMPLO, S.A.",
                   "proveedor_nit": "5596357-9", "autorizador_codigo": 15, "autorizador_nombre": "ANA LOPEZ - COMPRAS",
                   "moneda": "Q", "fecha_cheque": "2026-12-11", "condiciones_ocs": [["42017333", "30 dias"]]},
    "lineas": [{"referencia": "928661614", "orden_compra": "42017333", "total": "1,120.00", "verificacion": "FEL"},
               {"referencia": "928661615", "orden_compra": "42017333", "total": "500.00", "verificacion": "SAP"}],
    "alertas": [{"nivel": "revisar", "tipo": "fecha_cheque", "referencia": None,
                 "mensaje": "La fecha de cheque cae en feriado."}],
}
VALIDACION_COMPLETA = {
    "fecha": "2026-12-01T10:15:00", "modo": "GRABACION", "emision": "AUTOMATICA", "equipo": "robot", "usuario": None,
    "correcciones": {"fecha_cheque": "2026-12-18", "lineas_quitadas": ["928661616"]},
    "stod": {"contrasena": 91234, "serie": "A", "numero": 87927, "facturas": 2, "total": 1620.0},
}


def _detallada(ident=1, **cambios):
    datos = dict(id=ident, msg_id=f"M{ident}", remitente="ventas@proveedor.test", asunto="Trámite de contraseña",
                 recibido=datetime(2026, 12, 1, 15, 0), estado="Aceptada", estado_contrasena="GENERADA",
                 propuesta=json.dumps(PROPUESTA_COMPLETA), validacion=json.dumps(VALIDACION_COMPLETA),
                 notificacion="Solo log", correo_movido="Movido 2026-12-01 10:20")
    datos.update(cambios)
    db.session.add(Solicitud(**datos))
    db.session.commit()
    return f"{INICIO}solicitudes/{ident}"


def test_el_detalle_muestra_el_correo_la_propuesta_y_la_validacion(app, tesoreria):
    html = tesoreria.get(_detallada()).get_data(as_text=True)
    for texto in ("ventas@proveedor.test", "Trámite de contraseña", "01/12/2026 09:00", "Aceptada",
                  "CANELLA, S.A.", "DISTRIBUIDORA EJEMPLO, S.A.", "5596357-9", "ANA LOPEZ - COMPRAS", "11/12/2026",
                  "928661614", "928661615", "42017333", "1,120.00", "500.00", "1,620.00",
                  "La fecha de cheque cae en feriado.", "Revisar",
                  "01/12/2026 10:15", "Automática", "A-87927", "robot", "sin usuario: registrado antes de ORBIT",
                  "18/12/2026", "928661616", "Solo log", "Movido 2026-12-01 10:20"):
        assert texto in html, texto


def test_el_detalle_de_una_rechazada_muestra_su_motivo(app, tesoreria):
    url = _detallada(estado="Rechazada", estado_contrasena=None, propuesta=None, validacion=None,
                     motivo="La OC 44022791 ya fue pagada.")
    html = tesoreria.get(url).get_data(as_text=True)
    assert "Rechazada" in html and "La OC 44022791 ya fue pagada." in html


def test_si_lo_guardado_no_se_puede_leer_muestra_lo_demas_y_avisa(app, tesoreria):
    html = tesoreria.get(_detallada(propuesta="{roto", validacion="tampoco")).get_data(as_text=True)
    assert "ventas@proveedor.test" in html
    assert "No se pudo leer la contraseña propuesta guardada." in html
    assert "No se pudo leer la validación guardada." in html


def test_solicitud_inexistente_da_404(app, tesoreria):
    assert tesoreria.get(f"{INICIO}solicitudes/999").status_code == 404


def test_abrir_una_solicitud_queda_en_el_log(app, tesoreria):
    tesoreria.get(_detallada(ident=7))
    evento = next(e for e in _eventos(app) if e["evento"] == "contrasenas.solicitud.consultada")
    assert evento["usuario"] == "tesoreria" and evento["datos"] == {"solicitud_id": 7}


def test_volver_a_la_lista_conserva_los_filtros(app, tesoreria, stod_vista):
    _guardar(1)
    lista = f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&estado=Aceptada"
    html = tesoreria.get(lista).get_data(as_text=True)
    enlace = re.search(r'href="([^"]*/solicitudes/1[^"]*)"', html).group(1).replace("&amp;", "&")
    detalle = tesoreria.get(enlace).get_data(as_text=True)
    volver = re.search(r'href="([^"]+)"[^>]*>\s*<i class="ti ti-arrow-left', detalle).group(1).replace("&amp;", "&")
    assert volver == lista


# ---------------------------------------------------------------- candados de solo lectura (RF-3, RF-12)

def test_ninguna_ruta_acepta_cambios(app, tesoreria, stod_vista):
    url = _detallada()
    for ruta in (INICIO, url):
        for metodo in ("post", "put", "patch", "delete"):
            assert getattr(tesoreria, metodo)(ruta).status_code == 405, (metodo, ruta)
    # Las pantallas de consulta nunca aceptan cambios; solo la configuración (con nivel Administra) los acepta.
    consulta_ = {"contrasenas.inicio", "contrasenas.detalle", "contrasenas.control_correos", "contrasenas.reporte_gerentes"}
    reglas_consulta = [r for r in app.url_map.iter_rules() if r.endpoint in consulta_]
    assert len(reglas_consulta) == len(consulta_) and all(r.methods <= {"GET", "HEAD", "OPTIONS"} for r in reglas_consulta)


def test_quien_supervisa_no_ve_ningun_boton_de_accion(app, entrar_como, stod_vista):
    c = entrar_como(crear_usuario("supervisor", modulos=["contrasenas"], nivel="supervisa"))
    _guardar(1, gerente=ANA)
    for html in (c.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True),
                 c.get(_detallada(ident=2)).get_data(as_text=True)):
        # El menú del hub tiene su propio formulario (cerrar sesión): se busca solo lo que envíe al módulo.
        assert not re.search(r'<form[^>]*method="post"[^>]*action="/m/contrasenas', html, re.I)
        # Imprimir no cambia nada en STOD: quien supervisa imprime como en Documentos e impresión (spec 004 y 006).
        for accion in ("Aceptar", "Anular", "Cambiar autorizador", "Recalcular"):
            assert accion not in html, accion


@pytest.mark.parametrize("volver", [
    "https://otro.sitio/robar", "//otro.sitio/x", "/admin/usuarios", "/m/corte_caja/", r"/m/contrasenas\..\x", "",
])
def test_volver_a_otro_sitio_regresa_al_inicio_del_modulo(app, tesoreria, volver):
    html = tesoreria.get(_detallada(), query_string={"volver": volver}).get_data(as_text=True)
    assert re.search(r'href="/m/contrasenas/"[^>]*>\s*<i class="ti ti-arrow-left', html)


# ---------------------------------------------------------------- gerente en el detalle (RF-14, RF-15; QA de la T13)

def test_el_detalle_muestra_el_mismo_gerente_que_la_lista(app, tesoreria, monkeypatch):
    vigente = dict(VIGENTE, Contrasena=91234, Autorizador=20, AutorizadorNombre="LUIS PAZ - VENTAS")
    monkeypatch.setattr(views, "fuente_stod", lambda: StodSimulado({91234: vigente}))
    html = tesoreria.get(_detallada()).get_data(as_text=True)
    assert "LUIS PAZ - VENTAS" in html and "En la propuesta: ANA LOPEZ - COMPRAS" in html


def test_el_cambio_de_gerente_se_ve_con_su_nombre(app, tesoreria, monkeypatch):
    stod = StodSimulado(autorizadores={1: [{"Autorizador": 30, "Nombre": "Marta Ruiz - Taller"}]})
    monkeypatch.setattr(views, "fuente_stod", lambda: stod)
    propuesta = dict(PROPUESTA_COMPLETA, encabezado=dict(PROPUESTA_COMPLETA["encabezado"], id_empresa=1))
    url = _detallada(estado_contrasena="PENDIENTE", propuesta=json.dumps(propuesta),
                     validacion=json.dumps({"correcciones": {"autorizador_codigo": 30}, "fecha": "2026-12-01T11:00:00"}))
    html = tesoreria.get(url).get_data(as_text=True)
    assert "Gerente cambiado a MARTA RUIZ - TALLER" in html
    assert "En la propuesta: ANA LOPEZ - COMPRAS" in html


def test_la_lista_de_gerentes_muestra_solo_el_nombre(app, tesoreria, monkeypatch):
    stod = StodSimulado(autorizadores={1: [{"Autorizador": 30, "Nombre": "Marta Ruiz - Taller"}]})
    monkeypatch.setattr(views, "fuente_stod", lambda: stod)
    propuesta = dict(PROPUESTA_COMPLETA, encabezado=dict(PROPUESTA_COMPLETA["encabezado"], id_empresa=1))
    html = tesoreria.get(_detallada(estado_contrasena="PENDIENTE", propuesta=json.dumps(propuesta))).get_data(as_text=True)
    lista = html.split('id="autorizador_codigo"')[1].split("</select>")[0]
    assert '<option value="30" >Marta Ruiz - Taller</option>' in lista and "30 - " not in lista
    assert "15 - " not in lista and "ANA LOPEZ - COMPRAS" in lista


def test_si_stod_no_responde_el_detalle_usa_el_gerente_de_la_propuesta_y_avisa(app, tesoreria, monkeypatch):
    monkeypatch.setattr(views, "fuente_stod", lambda: StodSimulado(caido=True))
    html = tesoreria.get(_detallada()).get_data(as_text=True)
    assert "ANA LOPEZ - COMPRAS" in html and consulta.AVISO_STOD in html
    assert "En la propuesta:" not in html


# ---------------------------------------------------------------- tarjetas que filtran y gerente al elegirlo (RF-21, RF-22)

def _enlace_tarjeta(html, titulo):
    tarjeta = next(t for t in re.findall(r'<a [^>]*class="[^"]*tarjeta-filtro.*?</a>', html, re.S) if titulo in t)
    return re.search(r'href="([^"]+)"', tarjeta).group(1).replace("&amp;", "&"), tarjeta


def test_las_tarjetas_filtran_por_estado_con_las_mismas_fechas_y_sin_gerente(app, tesoreria, stod_vista):
    _guardar(1, gerente=ANA)
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&estado=&gerente=15").get_data(as_text=True)
    enlace, tarjeta = _enlace_tarjeta(html, "Correos aceptados")
    assert enlace == "/m/contrasenas/?desde=2026-12-01&hasta=2026-12-01&estado=Aceptada"
    assert 'aria-current' not in tarjeta
    enlace, _ = _enlace_tarjeta(html, "Correos rechazados")
    assert enlace == "/m/contrasenas/?desde=2026-12-01&hasta=2026-12-01&estado=Rechazada"


def test_la_tarjeta_activa_se_distingue_y_al_pulsarla_quita_el_filtro(app, tesoreria, stod_vista):
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&estado=Aceptada").get_data(as_text=True)
    enlace, tarjeta = _enlace_tarjeta(html, "Correos aceptados")
    assert enlace == "/m/contrasenas/?desde=2026-12-01&hasta=2026-12-01&estado="
    assert 'aria-current="true"' in tarjeta and "ver todas" in tarjeta
    assert 'aria-current' not in _enlace_tarjeta(html, "Correos rechazados")[1]


def _estado_elegido(html):
    """Opción marcada en «Estado»; sin marca el navegador muestra la primera, «Todas» ("")."""
    lista = re.search(r'<select[^>]*id="f-estado".*?</select>', html, re.S).group(0)
    marcada = re.search(r'<option value="([^"]*)" selected', lista)
    return marcada.group(1) if marcada else ""


def test_sin_elegir_estado_se_ven_las_aceptadas(app, tesoreria, stod_vista):
    # Tesorería (14/12/2026): al entrar, la lista abre con «Aceptadas» ya elegido
    _guardar(1), _guardar(2, estado="Rechazada")
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)
    assert _estado_elegido(html) == "Aceptada"
    assert "Trámite 1" in html and "Trámite 2" not in html
    assert 'aria-current="true"' in _enlace_tarjeta(html, "Correos aceptados")[1]
    assert re.search(r'href="/m/contrasenas/\?estado=Aceptada"[^>]*>Hoy<', html)


def test_todas_y_quitar_el_filtro_de_la_tarjeta_siguen_mostrando_todas(app, tesoreria, stod_vista):
    _guardar(1), _guardar(2, estado="Rechazada")
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&estado=Aceptada").get_data(as_text=True)
    html = tesoreria.get(_enlace_tarjeta(html, "Correos aceptados")[0]).get_data(as_text=True)
    assert _estado_elegido(html) == "" and "Trámite 1" in html and "Trámite 2" in html
    assert re.search(r'href="/m/contrasenas/\?estado="[^>]*>Hoy<', html)


def test_el_filtro_de_gerente_se_aplica_al_elegirlo_y_filtrar_sigue_funcionando(app, tesoreria, stod_vista):
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)
    assert re.search(r'<select[^>]*id="f-gerente"[^>]*data-enviar-al-cambiar', html)
    assert re.search(r'<script src="/m/contrasenas/static/contrasenas\.js[^"]*"></script>', html)
    assert "Filtrar" in html
    assert tesoreria.get("/m/contrasenas/static/contrasenas.js").status_code == 200


def test_buscar_por_oc_desde_la_lista(app, tesoreria, stod_vista):
    _guardar(1, ordenes_compra="44022721"), _guardar(2, estado="Rechazada", ordenes_compra="44022721"), _guardar(3)
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&estado=Rechazada&oc=44022721").get_data(as_text=True)
    assert re.search(r'<input[^>]*name="oc"[^>]*value="44022721"', html)
    assert "Trámite 2" in html and "Trámite 1" not in html and "Trámite 3" not in html
    assert "con la OC 44022721" in html
    # Con la tarjeta se pasa a las aceptadas sin perder la búsqueda
    assert _enlace_tarjeta(html, "Correos aceptados")[0] == \
        "/m/contrasenas/?desde=2026-12-01&hasta=2026-12-01&estado=Aceptada&oc=44022721"
    quitar = re.search(r'href="([^"]+)"[^>]*>Quitar búsqueda<', html).group(1).replace("&amp;", "&")
    assert quitar == "/m/contrasenas/?desde=2026-12-01&hasta=2026-12-01&estado=Rechazada"


def test_sin_resultados_la_lista_enlaza_el_dia_donde_esta_la_oc(app, tesoreria, stod_vista):
    _guardar(1, dia=2, estado="Rechazada", estado_contrasena=None, ordenes_compra="42017948", numero_rechazada=54)
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&estado=Aceptada&oc=42017948").get_data(as_text=True)
    assert "La OC 42017948 no está en estas fechas con los filtros elegidos" in html
    enlace = re.search(r'href="([^"]+)"[^>]*>Rechazada N\.º 54 del 02/12/2026<', html).group(1).replace("&amp;", "&")
    assert enlace == "/m/contrasenas/?desde=2026-12-02&hasta=2026-12-02&estado=Rechazada&oc=42017948"
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&oc=99999999").get_data(as_text=True)
    assert "Ningún correo registrado tiene la OC 99999999" in html


# ================================================================ spec 004: control de correos (RF-1 a RF-7)

CONTROL = "/m/contrasenas/control-correos"


def test_las_pestanas_estan_en_todas_las_pantallas(app, tesoreria, stod_vista):
    for ruta in (INICIO, CONTROL):
        html = tesoreria.get(ruta).get_data(as_text=True)
        for pestana in ("Solicitudes", "Control de correos", "Reporte por gerente"):
            assert pestana in html, (ruta, pestana)
        assert 'aria-current="page"' in html


def test_calendario_cuenta_correos_y_colorea_los_dias():
    def s(ident, dia, msg, estado="Aceptada"):
        return SimpleNamespace(id=ident, msg_id=msg, estado=estado, remitente=f"{msg}@x.test", asunto=f"A {msg}",
                               recibido=datetime(2026, 11, dia, 16, 0), ordenes_compra="1", facturas="2", motivo=None,
                               empresa="E", nit="N", propuesta=None)
    filas = [s(1, 3, "A#1"), s(2, 3, "A#2"),                     # día 3: un correo aceptado (dos solicitudes)
             s(3, 4, "B", "Rechazada"),                          # día 4: todos rechazados
             s(4, 5, "C#1"), s(5, 5, "C#2", "Rechazada")]        # día 5: mixto
    m = reglas.control_mes(filas, 2026, 11, hoy=date(2026, 11, 10), dia=None, estado=None)
    dias = {d: (color, n) for semana in m["semanas"] for d, color, n in semana if d}
    assert dias[3] == ("ok", 1) and dias[4] == ("mal", 1) and dias[5] == ("mixto", 1)
    assert dias[6] == ("vacio", 0) and dias[11] == ("futuro", 0)
    assert m["dia"] == 10 and m["titulo_mes"] == "Noviembre 2026"
    assert (m["anterior"], m["siguiente"]) == ("2026-10", "2026-12")


def test_tarjetas_del_dia_y_filtro_por_estado():
    def s(ident, msg, estado):
        return SimpleNamespace(id=ident, msg_id=msg, estado=estado, remitente="r@x.test", asunto="A",
                               recibido=datetime(2026, 11, 5, 15, ident), ordenes_compra=None, facturas=None,
                               motivo=None, empresa=None, nit=None, propuesta=None)
    filas = [s(1, "A", "Aceptada"), s(2, "B", "Rechazada"), s(3, "C#1", "Aceptada"), s(4, "C#2", "Rechazada")]
    m = reglas.control_mes(filas, 2026, 11, hoy=date(2026, 11, 30), dia=5, estado="Mixto")
    assert m["resumen"] == {"Aceptado": 1, "Rechazado": 1, "Mixto": 1} and m["total"] == 3
    assert [c["remitente"] for c in m["correos_dia"]] == ["r@x.test"] and m["correos_dia"][0]["estado"] == "Mixto"


def test_mes_pasado_sin_dia_elegido_abre_el_ultimo_dia_con_correos():
    filas = [SimpleNamespace(id=1, msg_id="A", estado="Aceptada", remitente="r", asunto="a",
                             recibido=datetime(2026, 10, 20, 16, 0), ordenes_compra=None, facturas=None,
                             motivo=None, empresa=None, nit=None, propuesta=None)]
    assert reglas.control_mes(filas, 2026, 10, hoy=date(2026, 12, 2), dia=None, estado=None)["dia"] == 20
    assert reglas.control_mes([], 2026, 10, hoy=date(2026, 12, 2), dia=None, estado=None)["dia"] == 1


def test_control_de_correos_en_pantalla(app, tesoreria):
    _guardar(1, msg_id="A#1"), _guardar(2, msg_id="A#2", estado="Rechazada"), _guardar(3, hora=16)
    html = tesoreria.get(f"{CONTROL}?mes=2026-12&dia=1").get_data(as_text=True)
    for texto in ("Diciembre 2026", "Correos recibidos el 01/12/2026", "Aceptados y rechazados", "Todos aceptados",
                  "Sin correos / futuro", "p@x.test", "1 aceptada · 1 rechazada"):
        assert texto in html, texto
    assert tesoreria.get(f"{CONTROL}?mes=no-es-mes").status_code == 200


# ================================================================ spec 004: reporte por gerente (RF-8 a RF-12)

REPORTE = "/m/contrasenas/reporte-gerentes"


def _fila_reporte(ident, autorizador, nombre, referencia, total, usuario="ROBOT_STOD", oc=42017333):
    return {"Id": ident, "Contrasena": f"A-{ident}", "Fecha": datetime(2026, 12, 1, 10), "Proveedor": "5596357-9",
            "ProveedorNombre": "DISTRIBUIDORA EJEMPLO", "Usuario": usuario, "Referencia": referencia, "Total": total,
            "OrdenCompra": oc, "Autorizador": autorizador, "FechaPago": datetime(2026, 12, 11), "AutorizadorNombre": nombre}


class StodReporte(StodSimulado):
    usuario_robot = "ROBOT_STOD"

    def __init__(self, filas_q=(), filas_usd=(), **kw):
        super().__init__(**kw)
        self.filas = {"Q": list(filas_q), "$": list(filas_usd)}

    def empresas_activas(self):
        if self.caido:
            raise StodNoDisponible("No se pudo consultar STOD de pruebas.")
        return [{"Id_Empresa": 1, "Nombre": "CANELLA S.A."}, {"Id_Empresa": 5, "Nombre": "VESA"}]

    def reporte_diario(self, moneda, desde, hasta, id_empresa, usuario):
        self.consultas.append(("reporte", moneda, desde, hasta, id_empresa, usuario))
        if self.caido:
            raise StodNoDisponible("No se pudo consultar STOD de pruebas.")
        return self.filas[moneda]


def test_reporte_agrupa_por_gerente_con_totales():
    stod = StodReporte(filas_q=[_fila_reporte(1, 20, "LUIS - VENTAS", "F1", 100.0),
                                _fila_reporte(1, 20, "LUIS - VENTAS", "F2", 50.5),
                                _fila_reporte(2, 15, "ANA - COMPRAS", "F3", 10.0, usuario="jperez")],
                       filas_usd=[_fila_reporte(3, 15, "ANA - COMPRAS", "F4", 7.0)])
    r = consulta.reporte({"desde": "2026-12-01", "hasta": "2026-12-01", "empresa": "1"}, hoy=DIA, obtener_stod=lambda: stod)
    assert [g["nombre"] for g in r["gerentes"]] == ["ANA - COMPRAS", "LUIS - VENTAS"]
    assert r["gerentes"][1]["total"] == 150.5 and len(r["gerentes"][1]["contrasenas"][1]["facturas"]) == 2
    assert r["cantidades"] == {"Q": 2, "$": 1} and r["facturas"] == 3 and r["total"] == 160.5
    assert r["moneda"] == "Q" and r["aviso"] is None
    assert ("reporte", "Q", DIA, DIA, 1, "ROBOT_STOD") in stod.consultas


def test_reporte_en_dolares_y_fechas_al_reves():
    stod = StodReporte(filas_usd=[_fila_reporte(3, 15, "ANA - COMPRAS", "F4", 7.0)])
    r = consulta.reporte({"desde": "2026-12-02", "hasta": "2026-11-30", "moneda": "USD"}, hoy=DIA, obtener_stod=lambda: stod)
    assert r["moneda"] == "$" and (r["desde"], r["hasta"]) == (date(2026, 11, 30), date(2026, 12, 2))
    assert r["total"] == 7.0 and r["id_empresa"] == 1


def test_reporte_con_stod_caido_avisa_y_queda_vacio():
    r = consulta.reporte({}, hoy=DIA, obtener_stod=lambda: StodReporte(caido=True))
    assert r["gerentes"] == [] and r["aviso"] == "No se pudo consultar STOD de pruebas."


def test_reporte_en_pantalla(app, tesoreria, monkeypatch):
    stod = StodReporte(filas_q=[_fila_reporte(1, 20, "LUIS - VENTAS", "928661614", 1120.0),
                                _fila_reporte(2, 20, "LUIS - VENTAS", "F9", 5.0, usuario="jperez")])
    monkeypatch.setattr(views, "fuente_stod", lambda: stod)
    html = tesoreria.get(f"{REPORTE}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)
    for texto in ("Reporte por gerente", "CANELLA S.A.", "VESA", "Quetzales", "Dólares", "LUIS - VENTAS",
                  "A-1", "11/12/2026", "928661614", "42017333", "Q1,120.00", "Q1,125.00", "Robot", "jperez",
                  "2 contraseñas · 2 facturas"):
        assert texto in html, texto
    assert "reporte.pdf?moneda=Q" in html and "autorizador=20" in html


# ================================================================ configuración: facturas de terceros

TERCEROS = "/m/contrasenas/terceros"


def _con_nivel(nivel, nombre=None):
    return crear_usuario(nombre or f"teso_{nivel}", modulos=["contrasenas"], nivel=nivel)


@pytest.mark.parametrize("nivel", ["supervisa", "opera"])
def test_facturas_de_terceros_es_solo_para_quien_administra(app, entrar_como, nivel):
    c = entrar_como(_con_nivel(nivel))
    assert c.get(TERCEROS).status_code == 403
    assert c.post(TERCEROS, data={"nit": "1"}).status_code == 403
    assert c.post(f"{TERCEROS}/1/quitar").status_code == 403
    assert "Facturas de terceros" not in c.get(INICIO).get_data(as_text=True)


def test_agregar_y_quitar_un_proveedor_de_terceros(app, entrar_como):
    c = entrar_como(_con_nivel("administra"))
    assert "Facturas de terceros" in c.get(INICIO).get_data(as_text=True)
    r = c.post(TERCEROS, data={"nit": " 10947274-8 ", "nombre": "EMELY TOURS", "motivo": "Agencia de viajes"},
               follow_redirects=True)
    assert "Proveedor 10947274-8 agregado" in r.get_data(as_text=True)
    p = db.session.get(ProveedorTercero, "10947274-8")
    assert (p.nombre, p.motivo) == ("EMELY TOURS", "Agencia de viajes")
    repetido = c.post(TERCEROS, data={"nit": "10947274-8"}).get_data(as_text=True)
    assert "ya está en la lista" in repetido
    r = c.post(f"{TERCEROS}/10947274-8/quitar", follow_redirects=True)
    assert "quitado de la lista" in r.get_data(as_text=True) and db.session.get(ProveedorTercero, "10947274-8") is None
    eventos = {e["evento"] for e in _eventos(app)}
    assert {"contrasenas.tercero.agregado", "contrasenas.tercero.quitado"} <= eventos


def test_el_nit_es_obligatorio(app, entrar_como):
    html = entrar_como(_con_nivel("administra")).post(TERCEROS, data={"nit": ""}).get_data(as_text=True)
    assert "Escriba el NIT del proveedor." in html and ProveedorTercero.query.count() == 0


def test_quitar_pide_confirmacion(app, entrar_como):
    db.session.add(ProveedorTercero(nit="5596357-9", nombre="DISTRIBUIDORA"))
    db.session.commit()
    html = entrar_como(_con_nivel("administra")).get(TERCEROS).get_data(as_text=True)
    assert "data-confirmar-titulo=\"¿Quitar a 5596357-9 de la lista?\"" in html


# ================================================================ configuración: autorizadores

AUTORIZADORES = "/m/contrasenas/autorizadores"


class StodGerentes(StodReporte):
    def __init__(self, **kw):
        super().__init__(autorizadores={1: [{"Autorizador": 15, "Nombre": "ANA LOPEZ - COMPRAS"},
                                            {"Autorizador": 20, "Nombre": "LUIS PAZ - VENTAS"}]}, **kw)


@pytest.fixture
def administra(entrar_como, monkeypatch):
    monkeypatch.setattr(views, "fuente_stod", lambda: StodGerentes())
    return entrar_como(_con_nivel("administra", "jefa_teso"))


@pytest.mark.parametrize("nivel", ["supervisa", "opera"])
def test_autorizadores_es_solo_para_quien_administra(app, entrar_como, nivel):
    c = entrar_como(_con_nivel(nivel))
    assert c.get(AUTORIZADORES).status_code == 403
    for ruta in ("/agregar", "/1/editar", "/1/quitar", "/gerente/cambiar", "/gerente/quitar"):
        assert c.post(AUTORIZADORES + ruta).status_code == 403, ruta
    assert "Autorizadores" not in c.get(INICIO).get_data(as_text=True)


def test_agregar_valida_el_gerente_contra_stod_y_guarda_su_nombre_exacto(app, administra):
    r = administra.post(f"{AUTORIZADORES}/agregar", data={"persona": "  Julissa   Gomez ", "gerente": "ana lopez - compras"},
                        follow_redirects=True).get_data(as_text=True)
    assert "Julissa Gomez quedó asignada a ANA LOPEZ - COMPRAS" in r
    assert [(m.persona, m.gerente) for m in Autorizador.query.all()] == [("Julissa Gomez", "ANA LOPEZ - COMPRAS")]
    r = administra.post(f"{AUTORIZADORES}/agregar", data={"persona": "Otra", "gerente": "NO EXISTE"},
                        follow_redirects=True).get_data(as_text=True)
    assert "no es un autorizador activo en STOD" in r and Autorizador.query.count() == 1
    r = administra.post(f"{AUTORIZADORES}/agregar", data={"persona": "Julissa Gomez", "gerente": "ANA LOPEZ - COMPRAS"},
                        follow_redirects=True).get_data(as_text=True)
    assert "ya está asignada" in r and Autorizador.query.count() == 1


def test_una_persona_puede_tener_varios_gerentes(app, administra):
    for g in ("ANA LOPEZ - COMPRAS", "LUIS PAZ - VENTAS"):
        administra.post(f"{AUTORIZADORES}/agregar", data={"persona": "Ingrid", "gerente": g})
    assert Autorizador.query.count() == 2


def test_cambiar_un_gerente_mueve_a_sus_personas_sin_duplicar(app, administra):
    db.session.add_all([Autorizador(persona="A", gerente="ANA LOPEZ - COMPRAS"), Autorizador(persona="B", gerente="ANA LOPEZ - COMPRAS"),
                        Autorizador(persona="B", gerente="LUIS PAZ - VENTAS")])
    db.session.commit()
    administra.post(f"{AUTORIZADORES}/gerente/cambiar", data={"anterior": "ANA LOPEZ - COMPRAS", "nuevo": "luis paz - ventas"})
    assert sorted((m.persona, m.gerente) for m in Autorizador.query.all()) == [("A", "LUIS PAZ - VENTAS"), ("B", "LUIS PAZ - VENTAS")]
    administra.post(f"{AUTORIZADORES}/gerente/quitar", data={"gerente": "LUIS PAZ - VENTAS"})
    assert Autorizador.query.count() == 0
    assert {"contrasenas.gerente.reemplazado", "contrasenas.gerente.quitado"} <= {e["evento"] for e in _eventos(app)}


def test_editar_y_quitar_una_persona(app, administra):
    db.session.add(Autorizador(persona="A", gerente="GERENTE YA DADO DE BAJA"))
    db.session.commit()
    m = Autorizador.query.one()
    administra.post(f"{AUTORIZADORES}/{m.id}/editar", data={"persona": "A Pérez", "gerente": "GERENTE YA DADO DE BAJA"})
    assert db.session.get(Autorizador, m.id).persona == "A Pérez"   # conservar su gerente actual está permitido
    administra.post(f"{AUTORIZADORES}/{m.id}/quitar")
    assert Autorizador.query.count() == 0


def test_buscar_filtra_por_gerente_o_persona_sin_tildes_y_despliega(app, administra):
    db.session.add_all([Autorizador(persona="Julissa Gómez", gerente="ANA LOPEZ - COMPRAS"),
                        Autorizador(persona="Pedro Paz", gerente="LUIS PAZ - VENTAS")])
    db.session.commit()
    todo = administra.get(AUTORIZADORES).get_data(as_text=True)
    assert "ANA LOPEZ - COMPRAS" in todo and "LUIS PAZ - VENTAS" in todo
    assert todo.count("<details") == 2 and not re.search(r"<details[^>]*\sopen>", todo)   # plegados al entrar
    por_persona = administra.get(AUTORIZADORES, query_string={"buscar": "julissa gomez"}).get_data(as_text=True)
    assert "Julissa Gómez" in por_persona and "Pedro Paz" not in por_persona and "1 de 2 gerentes" in por_persona
    por_gerente = administra.get(AUTORIZADORES, query_string={"buscar": "  luis   paz "}).get_data(as_text=True)
    assert "Pedro Paz" in por_gerente and "Julissa Gómez" not in por_gerente
    nada = administra.get(AUTORIZADORES, query_string={"buscar": "<b>nadie</b>"}).get_data(as_text=True)
    assert "Ningún gerente ni persona coincide con «&lt;b&gt;nadie&lt;/b&gt;»" in nada


def test_tras_guardar_queda_desplegado_el_gerente_tocado(app, administra):
    r = administra.post(f"{AUTORIZADORES}/agregar", data={"persona": "Ingrid", "gerente": "luis paz - ventas"})
    assert "abrir=LUIS+PAZ+-+VENTAS" in r.headers["Location"]
    html = administra.get(r.headers["Location"]).get_data(as_text=True)
    abierta = html.split('data-gerente="LUIS PAZ - VENTAS')[1].split(">")[0]
    assert "open" in abierta


def test_al_asignar_un_gerente_las_solicitudes_que_lo_esperaban_lo_reciben(app, administra):
    propuesta = {"encabezado": {"id_empresa": 1, "realizado_por": "COMPRAS - Julissa Gomez - jperez@ejemplo.test"},
                 "alertas": [{"nivel": "gerente", "tipo": "autorizador"}], "lineas": []}
    _detallada(ident=5, estado_contrasena="PENDIENTE", propuesta=json.dumps(propuesta), validacion=None)
    r = administra.post(f"{AUTORIZADORES}/agregar", data={"persona": "Julissa Gomez", "gerente": "LUIS PAZ - VENTAS"},
                        follow_redirects=True).get_data(as_text=True)
    assert "#5" in r
    assert json.loads(db.session.get(Solicitud, 5).validacion)["correcciones"]["autorizador_codigo"] == "20"


def test_departamentos_se_registran_cambian_y_quitan(app, administra):
    r = administra.post(f"{AUTORIZADORES}/departamentos/agregar", data={"departamento": " tiendas  home office ",
                                                                        "gerente": "LUIS PAZ - VENTAS"},
                        follow_redirects=True).get_data(as_text=True)
    assert "irán a LUIS PAZ - VENTAS" in r
    d = DepartamentoGerente.query.one()
    assert (d.departamento, d.gerente, d.origen) == ("TIENDAS HOME OFFICE", "LUIS PAZ - VENTAS", "manual")
    assert "ya está registrado" in administra.post(f"{AUTORIZADORES}/departamentos/agregar", data={
        "departamento": "Tiendas Home Office", "gerente": "ANA LOPEZ - COMPRAS"}, follow_redirects=True).get_data(as_text=True)
    assert "no es un autorizador activo" in administra.post(f"{AUTORIZADORES}/departamentos/agregar", data={
        "departamento": "OTRO", "gerente": "NADIE"}, follow_redirects=True).get_data(as_text=True)
    html = administra.get(f"{AUTORIZADORES}?pestana=departamentos").get_data(as_text=True)
    assert "TIENDAS HOME OFFICE" in html and "Registrado" in html
    administra.post(f"{AUTORIZADORES}/departamentos/{d.id}/editar", data={"gerente": "ANA LOPEZ - COMPRAS"})
    db.session.expire_all()
    assert DepartamentoGerente.query.one().gerente == "ANA LOPEZ - COMPRAS"
    administra.post(f"{AUTORIZADORES}/departamentos/{d.id}/quitar")
    assert DepartamentoGerente.query.count() == 0


@pytest.mark.parametrize("ruta", ["departamentos/agregar", "departamentos/1/editar", "departamentos/1/quitar"])
def test_departamentos_son_solo_para_quien_administra(app, entrar_como, ruta):
    c = entrar_como(_con_nivel("opera"))
    assert c.post(f"{AUTORIZADORES}/{ruta}", data={"departamento": "X", "gerente": "Y"}).status_code == 403


def test_empleados_nuevos_agrupa_variantes_y_sugiere_gerente(app, administra):
    def pendiente(ident, realizado_por, sugerido=None):
        e = {"id_empresa": 1, "realizado_por": realizado_por}
        if sugerido:
            e.update(autorizador_codigo=15, autorizador_nombre=sugerido)
        _detallada(ident=ident, estado_contrasena="PENDIENTE", validacion=None,
                   propuesta=json.dumps({"encabezado": e, "alertas": [], "lineas": []}))
    pendiente(1, "CAJA 2 LUBE SHOP MOTUL", "ANA LOPEZ - COMPRAS")
    pendiente(2, "CAJA 2 LUBE SHOP MOTUL SAN CRISTOBAL - ventas")
    pendiente(3, "SER - CORP - Julissa Gomez - kperez @ejemplo .test")
    db.session.add(Autorizador(persona="Otra", gerente="ANA LOPEZ - COMPRAS"))
    db.session.commit()
    html = administra.get(f"{AUTORIZADORES}?pestana=nuevos").get_data(as_text=True)
    assert "CAJA 2 LUBE SHOP MOTUL" in html and "Julissa Gomez" in html and "#1" in html and "#2" in html
    nuevos = reglas.empleados_nuevos(Solicitud.query.order_by(Solicitud.id).all(), Autorizador.query.all())
    assert [(n["nombre"], n["registros"], n["sugerido"], n["sugerido_en_cartera"]) for n in nuevos] == [
        ("CAJA 2 LUBE SHOP MOTUL", [1, 2], "ANA LOPEZ - COMPRAS", True), ("Julissa Gomez", [3], None, False)]


def _opciones(html: str, etiqueta: str) -> tuple[list[str], str | None]:
    """Opciones y la elegida del desplegable de gerente con ese aria-label."""
    bloque = html.split(f'aria-label="{etiqueta}"')[1].split("</select>")[0]
    opciones = re.findall(r'<option value="([^"]*)"', bloque)
    elegida = re.search(r'<option value="([^"]*)"\s+selected', bloque)
    return opciones, elegida.group(1) if elegida else None


def test_el_gerente_se_elige_de_la_lista_completa_con_el_sugerido_ya_puesto(app, administra):
    propuesta = {"encabezado": {"id_empresa": 1, "realizado_por": "CAJA 2 LUBE", "autorizador_codigo": 15,
                                "autorizador_nombre": "ana lopez - compras"}, "alertas": [], "lineas": []}
    _detallada(ident=1, estado_contrasena="PENDIENTE", validacion=None, propuesta=json.dumps(propuesta))
    propuesta["encabezado"] = {"id_empresa": 1, "realizado_por": "Sin Sugerido"}
    _detallada(ident=2, estado_contrasena="PENDIENTE", validacion=None, propuesta=json.dumps(propuesta))
    html = administra.get(f"{AUTORIZADORES}?pestana=nuevos").get_data(as_text=True)
    opciones, elegida = _opciones(html, "Gerente de CAJA 2 LUBE")
    assert opciones == ["", "ANA LOPEZ - COMPRAS", "LUIS PAZ - VENTAS"] and elegida == "ANA LOPEZ - COMPRAS"
    assert _opciones(html, "Gerente de Sin Sugerido") == (["", "ANA LOPEZ - COMPRAS", "LUIS PAZ - VENTAS"], "")


def test_al_editar_se_puede_cambiar_de_gerente_o_conservar_uno_que_ya_no_esta_activo(app, administra):
    db.session.add_all([Autorizador(persona="A", gerente="LUIS PAZ - VENTAS"),
                        Autorizador(persona="B", gerente="GERENTE YA DADO DE BAJA")])
    db.session.commit()
    html = administra.get(AUTORIZADORES).get_data(as_text=True)
    assert _opciones(html, "Gerente de A") == (["", "ANA LOPEZ - COMPRAS", "LUIS PAZ - VENTAS"], "LUIS PAZ - VENTAS")
    opciones, elegida = _opciones(html, "Gerente de B")
    assert elegida == "GERENTE YA DADO DE BAJA" and "(no activo en STOD)" in html and "ANA LOPEZ - COMPRAS" in opciones


def test_sin_stod_el_gerente_se_escribe_a_mano(app, entrar_como, monkeypatch):
    monkeypatch.setattr(views, "fuente_stod", lambda: StodGerentes(caido=True))
    db.session.add(Autorizador(persona="A", gerente="LUIS PAZ - VENTAS"))
    db.session.commit()
    html = entrar_como(_con_nivel("administra", "jefa_sin_lista")).get(AUTORIZADORES).get_data(as_text=True)
    assert "<select" not in html.split("Personas por gerente")[1] and 'name="gerente" value="LUIS PAZ - VENTAS"' in html


def test_asignar_y_cambiar_de_gerente_usan_la_misma_lista_desplegable(app, administra):
    db.session.add(Autorizador(persona="A", gerente="ANA LOPEZ - COMPRAS"))
    db.session.commit()
    html = administra.get(AUTORIZADORES).get_data(as_text=True)
    assert "<datalist" not in html and 'list="' not in html
    asignar = html.split('id="a-gerente"')[1].split("</select>")[0]
    assert re.findall(r'<option value="([^"]*)"', asignar) == ["", "ANA LOPEZ - COMPRAS", "LUIS PAZ - VENTAS"]
    cambiar = html.split('aria-label="Nuevo gerente para las personas de ANA LOPEZ - COMPRAS"')[1].split("</select>")[0]
    assert "Cambiar a otro gerente…" in cambiar and 'value="ANA LOPEZ - COMPRAS" disabled' in cambiar


def test_nombre_del_empleado_sin_correo_ni_area():
    assert reglas.nombre_empleado("SER - CORP - Julissa Gomez - kperez @ejemplo .test") == "Julissa Gomez"
    assert reglas.nombre_empleado("YAMAHA TALLER - Daniel") == "YAMAHA TALLER - Daniel"
    assert reglas.nombre_empleado("Daniel Pérez 32561-9") == "Daniel Pérez"


def test_sin_stod_se_avisa_y_no_se_valida(app, entrar_como, monkeypatch):
    monkeypatch.setattr(views, "fuente_stod", lambda: StodGerentes(caido=True))
    c = entrar_como(_con_nivel("administra", "jefa_sin_stod"))
    assert "No se pudo leer de STOD" in c.get(AUTORIZADORES).get_data(as_text=True)
    c.post(f"{AUTORIZADORES}/agregar", data={"persona": "X", "gerente": "CUALQUIERA"})
    assert Autorizador.query.one().gerente == "CUALQUIERA"


# ================================================================ acciones en STOD de pruebas: cambiar autorizador y anular

CAMBIAR = "/m/contrasenas/cambiar-autorizador"
ANULAR = "/m/contrasenas/anular"


def _contrasena_stod(ident=91234, estado="P", lineas_estado=(0, 0), autorizador=15):
    return {"Contrasena": ident, "IdEmpresa": 1, "Empresa": "CANELLA S.A.", "Serie": "A", "Numero": 87927, "Estado": estado,
            "Fecha": datetime(2026, 12, 1), "Proveedor": "5596357-9", "Nombre": "DISTRIBUIDORA", "Moneda": "Q",
            "Usuario": "ROBOT_STOD", "Autorizador": autorizador, "AutorizadorNombre": "ANA LOPEZ - COMPRAS",
            "Anu_Descripcion": None, "Anu_Fecha": None, "Anu_Usuario": None,
            "lineas": [{"Referencia": f"F{i}", "Total": 100.0, "OrdenCompra": 42017333, "Estado": e}
                       for i, e in enumerate(lineas_estado)]}


class StodAcciones(StodGerentes):
    def __init__(self, contrasenas=(), creadores=(), **kw):
        super().__init__(**kw)
        self.por_numero, self.creadores = list(contrasenas), list(creadores)

    def contrasenas_por_numero(self, serie, numero):
        return [dict(c, lineas=list(c["lineas"])) for c in self.por_numero]

    def creadores_de_ocs(self, ocs, id_empresa):
        return self.creadores


class GrabadorFalso:
    def __init__(self, error=None):
        self.llamadas, self.error = [], error

    def cambiar_autorizador(self, contrasena_id, autorizador, usuario):
        self.llamadas.append(("cambiar", contrasena_id, autorizador, usuario))
        if self.error:
            raise EscrituraBloqueada(self.error)
        return {"anterior": 15, "nuevo": autorizador, "nombre_nuevo": "LUIS PAZ - VENTAS"}

    def anular_contrasena(self, contrasena_id, motivo, usuario):
        self.llamadas.append(("anular", contrasena_id, motivo, usuario))
        if self.error:
            raise EscrituraBloqueada(self.error)
        return {"contrasena": "A-87927", "fecha": datetime(2026, 12, 2)}


@pytest.fixture
def stod_acciones(monkeypatch):
    estado = SimpleNamespace(stod=StodAcciones(contrasenas=[_contrasena_stod()], creadores=["COMPRAS - Julissa Gomez"]),
                             grabador=GrabadorFalso())
    monkeypatch.setattr(views, "fuente_stod", lambda: estado.stod)
    monkeypatch.setattr(views, "fuente_grabador", lambda: estado.grabador)
    return estado


@pytest.mark.parametrize("nivel", ["supervisa", "opera"])
def test_cambiar_y_anular_son_solo_para_quien_administra(app, entrar_como, stod_acciones, nivel):
    c = entrar_como(_con_nivel(nivel))
    for ruta in (CAMBIAR, ANULAR):
        assert c.get(ruta).status_code == 403 and c.post(ruta).status_code == 403
    assert stod_acciones.grabador.llamadas == []


def test_buscar_una_contrasena_para_cambiar_su_autorizador(app, administra, stod_acciones):
    html = administra.get(f"{CAMBIAR}?serie=a&numero=87927").get_data(as_text=True)
    for texto in ("Contraseña A-87927", "DISTRIBUIDORA", "ANA LOPEZ - COMPRAS", "LUIS PAZ - VENTAS",
                  "COMPRAS - Julissa Gomez", "no está en Autorizadores", "data-confirmar-titulo"):
        assert texto in html, texto


@pytest.mark.parametrize("contrasenas, aviso", [
    ([_contrasena_stod(), _contrasena_stod(ident=2)], "está repetido en STOD"),
    ([_contrasena_stod(estado="A")], "está anulada"),
    ([_contrasena_stod(lineas_estado=(0, 1))], "autorizadas o provisionadas"),
])
def test_cambiar_autorizador_se_bloquea_como_el_prototipo(app, administra, stod_acciones, contrasenas, aviso):
    stod_acciones.stod.por_numero = contrasenas
    html = administra.get(f"{CAMBIAR}?serie=A&numero=87927").get_data(as_text=True)
    assert aviso in html and 'name="autorizador"' not in html


def test_cambiar_autorizador_graba_registra_y_actualiza_la_solicitud(app, administra, stod_acciones, monkeypatch):
    monkeypatch.setattr(configuracion, "nombre_stod", lambda: "STOD de pruebas")
    _detallada(ident=8)   # su validacion.stod.contrasena es 91234
    r = administra.post(CAMBIAR, data={"serie": "A", "numero": "87927", "contrasena_id": "91234", "autorizador": "20",
                                       "anterior": "15 - ANA", "persona": ["COMPRAS - Julissa Gomez"]},
                        follow_redirects=True).get_data(as_text=True)
    assert "cambiado a LUIS PAZ - VENTAS en STOD de pruebas" in r
    assert stod_acciones.grabador.llamadas == [("cambiar", 91234, 20, "ROBOT_STOD")]
    h = CambioAutorizador.query.one()
    assert (h.contrasena, h.autorizador_nuevo, h.personas) == ("A-87927", "20 - LUIS PAZ - VENTAS", "Julissa Gomez")
    assert h.equipo.startswith("jefa_teso")
    assert [(m.persona, m.gerente) for m in Autorizador.query.all()] == [("Julissa Gomez", "LUIS PAZ - VENTAS")]
    v = json.loads(db.session.get(Solicitud, 8).validacion)
    assert v["correcciones"]["autorizador_codigo"] == "20"
    assert "contrasenas.stod.autorizador_cambiado" in {e["evento"] for e in _eventos(app)}


def test_si_stod_rechaza_el_cambio_no_se_registra_nada(app, administra, stod_acciones):
    stod_acciones.grabador.error = "El autorizador elegido no está activo en la empresa de la contraseña."
    r = administra.post(CAMBIAR, data={"serie": "A", "numero": "87927", "contrasena_id": "91234", "autorizador": "20"},
                        follow_redirects=True).get_data(as_text=True)
    assert "No se cambió el autorizador (no quedó nada a medias)" in r and "no está activo" in r
    assert CambioAutorizador.query.count() == 0


def test_anular_pide_motivo_graba_y_deja_la_solicitud_anulada(app, administra, stod_acciones, tmp_path, monkeypatch):
    monkeypatch.setattr(configuracion, "nombre_stod", lambda: "STOD")   # en producción, sin «de pruebas»
    (tmp_path / "Contrasena_STOD_A-87927.pdf").write_bytes(b"%PDF-1.4")
    _detallada(ident=9, carpeta=str(tmp_path))
    r = administra.post(ANULAR, data={"serie": "A", "numero": "87927", "contrasena_id": "91234", "motivo": ""},
                        follow_redirects=True).get_data(as_text=True)
    assert "Escriba el motivo" in r and stod_acciones.grabador.llamadas == []
    r = administra.post(ANULAR, data={"serie": "A", "numero": "87927", "contrasena_id": "91234", "motivo": "Factura duplicada"},
                        follow_redirects=True).get_data(as_text=True)
    assert "A-87927 anulada en STOD." in r and "#9 quedó como ANULADA" in r
    assert stod_acciones.grabador.llamadas == [("anular", 91234, "Factura duplicada", "ROBOT_STOD")]
    s = db.session.get(Solicitud, 9)
    assert s.estado_contrasena == "ANULADA" and json.loads(s.validacion)["anulaciones"][0]["motivo"] == "Factura duplicada"
    assert (tmp_path / "Contrasena_STOD_A-87927_ANULADA.pdf").exists()
    a = AnulacionContrasena.query.one()
    assert (a.contrasena, a.total, a.log_id) == ("A-87927", "Q 200.00", 9)


@pytest.mark.parametrize("contrasenas, aviso", [
    ([_contrasena_stod(estado="A")], "ya está anulada"),
    ([_contrasena_stod(lineas_estado=(2,))], "autorizadas o provisionadas"),
    ([_contrasena_stod(lineas_estado=())], "No tiene facturas pendientes"),
])
def test_anular_se_bloquea_como_el_prototipo(app, administra, stod_acciones, contrasenas, aviso):
    stod_acciones.stod.por_numero = contrasenas
    html = administra.get(f"{ANULAR}?serie=A&numero=87927").get_data(as_text=True)
    assert aviso in html and 'name="motivo"' not in html


def test_numero_mal_escrito_o_inexistente(app, administra, stod_acciones):
    assert "Escriba la serie y el número" in administra.get(f"{ANULAR}?serie=A&numero=x").get_data(as_text=True)
    stod_acciones.stod.por_numero = []
    assert "No existe la contraseña A-1 en STOD" in administra.get(f"{ANULAR}?serie=A&numero=1").get_data(as_text=True)


class _ConexionEscritura:
    def __init__(self, servidor):
        self.servidor, self.autocommit, self.ejecutadas, self.cerrada = servidor, True, [], False

    def cursor(self):
        conexion = self

        class Cursor:
            description = None

            def execute(self, sql, params=()):
                conexion.ejecutadas.append(sql)

            def fetchone(self):
                return conexion.servidor

        return Cursor()

    def close(self):
        self.cerrada = True


def test_el_grabador_solo_escribe_en_stod_de_pruebas_o_de_produccion(config_stod):
    from app.modulos.contrasenas.stod_escritura import GrabadorStodPruebas
    otro = configuracion.ConfiguracionStod(servidor="128.1.200.99", base="STOD_SAPBONE", usuario="u", contrasena="c",
                                           grabar_desde="2026-12-02T08:00")
    with pytest.raises(EscrituraBloqueada, match="no es el de STOD de pruebas ni el de producción"):
        GrabadorStodPruebas(otro, conectar=lambda *a: pytest.fail("no debe conectarse")).anular_contrasena(1, "x", "R")
    pruebas = configuracion.ConfiguracionStod(servidor="128.1.200.70", base="STOD_SAPBONE", usuario="u", contrasena="c")
    conexion = _ConexionEscritura(("SRV-PRODUCCION", "STOD_SAPBONE"))
    with pytest.raises(EscrituraBloqueada, match="no es la base de STOD de pruebas"):
        GrabadorStodPruebas(pruebas, conectar=lambda *a: conexion).cambiar_autorizador(1, 20, "R")
    assert not any("EXEC" in sql for sql in conexion.ejecutadas) and conexion.cerrada


@pytest.mark.parametrize("desde", ["", "mañana", "02/12/2026"])
def test_en_stod_de_produccion_no_se_escribe_nada_sin_la_fecha_del_pase(config_stod, desde):
    """Ni anular ni cambiar el autorizador: el permiso para grabar en producción llega con la fecha del pase."""
    from app.modulos.contrasenas.stod_escritura import GrabadorStodPruebas
    produccion = configuracion.ConfiguracionStod(servidor="128.1.200.180", base="STOD_SAPBONE", usuario="u",
                                                 contrasena="c", grabar_desde=desde)
    grabador = GrabadorStodPruebas(produccion, conectar=lambda *a: pytest.fail("no debe conectarse"))
    with pytest.raises(EscrituraBloqueada, match="falta la fecha y hora del pase"):
        grabador.anular_contrasena(1, "x", "R")
    with pytest.raises(EscrituraBloqueada, match="falta la fecha y hora del pase"):
        grabador.cambiar_autorizador(1, 20, "R")


@pytest.mark.parametrize("configurado, responde", [
    ("128.1.200.180", ("SRV-DESAIT5", "STOD_SAPBONE")),     # dice producción pero la conexión llega a pruebas
    ("128.1.200.180", ("SRV-STOD2022", "OTRA_BASE")),
    ("128.1.200.70", ("SRV-STOD2022", "STOD_SAPBONE")),     # dice pruebas pero la conexión llega a producción
])
def test_el_servidor_real_tiene_que_ser_el_que_dice_el_env(config_stod, configurado, responde):
    from app.modulos.contrasenas.stod_escritura import GrabadorStodPruebas
    config = configuracion.ConfiguracionStod(servidor=configurado, base="STOD_SAPBONE", usuario="u", contrasena="c",
                                             grabar_desde="2026-12-02T08:00")
    conexion = _ConexionEscritura(responde)
    with pytest.raises(EscrituraBloqueada, match="la conexión no es la base de STOD"):
        GrabadorStodPruebas(config, conectar=lambda *a: conexion).cambiar_autorizador(1, 20, "R")
    assert not any("EXEC" in sql for sql in conexion.ejecutadas) and conexion.cerrada


# ================================================================ documentos e impresión (spec 004, RF-13 a RF-20)

def _pdf(*hojas: str) -> bytes:
    from fpdf import FPDF
    pdf = FPDF()
    for texto in hojas:
        pdf.add_page()
        pdf.set_font("helvetica", size=12)
        pdf.multi_cell(0, 8, texto)
    return bytes(pdf.output())


@pytest.fixture
def tramite(app, tmp_path):
    """Solicitud generada con su carpeta: contraseña oficial, dos facturas, dos OC, una imagen y archivos internos."""
    (tmp_path / "Contrasena_STOD_A-87927.pdf").write_bytes(_pdf("Contraseña de pago A-87927"))
    (tmp_path / "FAC-928661614.pdf").write_bytes(_pdf("FACTURA ELECTRONICA Numero de Autorizacion 928661614"))
    (tmp_path / "FAC-555.pdf").write_bytes(_pdf("FACTURA ELECTRONICA Numero de Autorizacion 555"))
    (tmp_path / "OC-42017333.pdf").write_bytes(_pdf("Orden de compra numero 42017333"))
    (tmp_path / "OC-42017334.pdf").write_bytes(_pdf("Orden de compra numero 42017334"))
    (tmp_path / "Comprobante_STOD_x.pdf").write_bytes(_pdf("Comprobante interno"))
    (tmp_path / "logo.png").write_bytes(b"\x89PNG")
    (tmp_path / "_paginas_oc.json").write_text("{}", encoding="utf-8")
    propuesta = {"encabezado": {}, "alertas": [], "lineas": [
        {"referencia": "928661614", "orden_compra": "42017333"}, {"referencia": "555", "orden_compra": "42017334"}]}
    _detallada(ident=20, carpeta=str(tmp_path), ordenes_compra="42017333 / 42017334", propuesta=json.dumps(propuesta))
    return tmp_path


DOCS = "/m/contrasenas/solicitudes/20"


def _tipos(html):
    return re.findall(r'<span class="form-check-label small fw-bold">\d+\. ([^<]+)</span>', html)


def test_lista_los_archivos_sin_imagenes_ni_archivos_internos(tramite, tesoreria):
    html = tesoreria.get(f"{DOCS}/documentos").get_data(as_text=True)
    for nombre in ("FAC-928661614.pdf", "OC-42017333.pdf", "Contrasena_STOD_A-87927.pdf"):
        assert nombre in html
    assert "logo.png" not in html and "_paginas_oc.json" not in html


def test_ver_y_descargar_un_archivo(tramite, tesoreria):
    r = tesoreria.get(f"{DOCS}/archivos/OC-42017333.pdf")
    assert r.status_code == 200 and r.data.startswith(b"%PDF")
    assert "attachment" in tesoreria.get(f"{DOCS}/archivos/OC-42017333.pdf?descargar=1").headers["Content-Disposition"]


@pytest.mark.parametrize("nombre", ["logo.png", "_paginas_oc.json", "..%2F..%2Fsecreto.txt", "no-existe.pdf"])
def test_no_se_abre_nada_fuera_de_la_lista(tramite, tesoreria, nombre):
    (tramite.parent / "secreto.txt").write_text("x")
    assert tesoreria.get(f"{DOCS}/archivos/{nombre}").status_code == 404


def test_paquete_compaginado_por_oc_y_sin_compaginar(tramite, tesoreria):
    compaginado = _tipos(tesoreria.get(f"{DOCS}/documentos").get_data(as_text=True))
    assert compaginado == ["Contraseña", "Factura", "Orden de compra", "Factura", "Orden de compra"]
    hojas, _ = documentos.paquete(db.session.get(Solicitud, 20), compaginar=True)
    assert [h["nombre"] for h in hojas] == ["Contrasena_STOD_A-87927.pdf", "FAC-928661614.pdf", "OC-42017333.pdf",
                                            "FAC-555.pdf", "OC-42017334.pdf"]
    hojas, _ = documentos.paquete(db.session.get(Solicitud, 20), compaginar=False)
    assert [h["nombre"] for h in hojas] == ["Contrasena_STOD_A-87927.pdf", "FAC-555.pdf", "FAC-928661614.pdf",
                                            "OC-42017333.pdf", "OC-42017334.pdf"]
    assert "Comprobante_STOD_x.pdf" not in str(hojas)


def test_imprimir_hojas_elegidas_con_una_nota(tramite, tesoreria):
    from pypdf import PdfReader
    notas = json.dumps({"3": [[0.1, 0.1, "Recibido 02/12/2026"]]})
    r = tesoreria.get(f"{DOCS}/paquete.pdf", query_string={"paginas": "1,3", "notas": notas})
    assert r.status_code == 200 and r.mimetype == "application/pdf"
    lector = PdfReader(io.BytesIO(r.data))
    assert len(lector.pages) == 2
    assert "Recibido 02/12/2026" in lector.pages[1].extract_text() and "42017333" in lector.pages[1].extract_text()
    evento = next(e for e in _eventos(current_app) if e["evento"] == "contrasenas.documentos.paquete")
    assert evento["datos"] == {"solicitud_id": 20, "hojas": [1, 3], "con_notas": [3]}


@pytest.mark.parametrize("paginas", ["0", "9", "a-b", " , "])
def test_hojas_invalidas_dan_un_mensaje_claro(tramite, tesoreria, paginas):
    r = tesoreria.get(f"{DOCS}/paquete.pdf", query_string={"paginas": paginas})
    assert r.status_code == 400 and "Traceback" not in r.get_data(as_text=True)
    assert db.session.get(Solicitud, 20).impreso_en is None   # no salió nada: no queda impreso


def _celda_contrasena(html):
    return re.search(r'title="Ver el detalle de la contraseña".*?</td>', html, re.S).group(0)


@pytest.mark.parametrize("consulta", [{}, {"paginas": "1,3"}])
def test_al_imprimir_una_aceptada_la_lista_la_muestra_impresa(tramite, tesoreria, stod_vista, monkeypatch, consulta):
    lista = f"{INICIO}?desde=2026-12-01&hasta=2026-12-01"
    assert "Impresa" not in _celda_contrasena(tesoreria.get(lista).get_data(as_text=True))
    monkeypatch.setattr(reglas, "a_hora_local", lambda utc: datetime(2026, 12, 17, 9, 10))
    assert tesoreria.get(f"{DOCS}/paquete.pdf", query_string=consulta).status_code == 200
    s = db.session.get(Solicitud, 20)
    assert (s.impreso_en, s.impreso_por) == (datetime(2026, 12, 17, 9, 10), "tesoreria")
    celda = _celda_contrasena(tesoreria.get(lista).get_data(as_text=True))
    assert "Impresa</span>" in celda and 'title="Impresa el 17/12/2026 09:10 por tesoreria"' in celda
    assert celda.index("Generada") < celda.index("Impresa") < celda.index("A-87927")   # justo debajo del estado


def test_la_fila_pasa_a_amarillo_al_imprimir_la_contrasena_con_sus_documentos(tramite, tesoreria):
    lista = f"{INICIO}?desde=2026-12-01&hasta=2026-12-01"
    html = tesoreria.get(lista).get_data(as_text=True)
    assert 'class="fila-generada"' in html and "fila-impresa" not in html
    # Hojas sin la contraseña (la 1): queda «Impresa», pero la fila sigue azul
    assert tesoreria.get(f"{DOCS}/paquete.pdf", query_string={"paginas": "2,3"}).status_code == 200
    html = tesoreria.get(lista).get_data(as_text=True)
    assert "Impresa</span>" in html and 'class="fila-generada"' in html and "fila-impresa" not in html
    # Con la contraseña, aunque falten hojas (N.º 103 del 19/12/2026: sin las hojas sobrantes de la OC)
    assert tesoreria.get(f"{DOCS}/paquete.pdf", query_string={"paginas": "1,3"}).status_code == 200
    html = tesoreria.get(lista).get_data(as_text=True)
    assert 'class="fila-impresa"' in html and "fila-generada" not in html


def test_imprimir_todo_pinta_la_fila(tramite, tesoreria):
    assert tesoreria.get(f"{DOCS}/paquete.pdf").status_code == 200
    assert db.session.get(Solicitud, 20).paquete_impreso_en is not None


def test_elegir_todas_las_hojas_tambien_completa_el_paquete(tramite, tesoreria):
    total = len(tesoreria.get(f"{DOCS}/paquete.json").get_json()["hojas"])
    paginas = ",".join(str(n) for n in range(total, 0, -1))
    assert tesoreria.get(f"{DOCS}/paquete.pdf", query_string={"paginas": paginas}).status_code == 200
    assert db.session.get(Solicitud, 20).paquete_impreso_en is not None


def test_sin_contrasena_generada_imprimir_no_pinta_la_fila(tramite, tesoreria):
    db.session.get(Solicitud, 20).estado_contrasena = "PENDIENTE"
    db.session.commit()
    assert tesoreria.get(f"{DOCS}/paquete.pdf").status_code == 200
    s = db.session.get(Solicitud, 20)
    assert s.impreso_en is not None and s.paquete_impreso_en is None
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)
    assert "fila-impresa" not in html and "fila-generada" not in html


def test_imprimir_una_rechazada_no_la_marca(tramite, tesoreria):
    db.session.get(Solicitud, 20).estado = "Rechazada"
    db.session.commit()
    assert tesoreria.get(f"{DOCS}/paquete.pdf").status_code == 200
    assert db.session.get(Solicitud, 20).impreso_en is None


def test_si_no_se_puede_anotar_la_impresion_el_pdf_sale_igual(tramite, tesoreria, monkeypatch):
    def falla(*_a, **_k):
        raise RuntimeError("base ocupada")
    monkeypatch.setattr(reglas, "a_hora_local", falla)
    r = tesoreria.get(f"{DOCS}/paquete.pdf")
    assert r.status_code == 200 and r.mimetype == "application/pdf"
    assert db.session.get(Solicitud, 20).impreso_en is None


def test_miniatura_pequena_y_ampliada(tramite, tesoreria):
    chica, grande = tesoreria.get(f"{DOCS}/paquete/1.png"), tesoreria.get(f"{DOCS}/paquete/1.png?grande=1")
    assert chica.mimetype == "image/png" and chica.data.startswith(b"\x89PNG") and len(grande.data) > len(chica.data)
    assert tesoreria.get(f"{DOCS}/paquete/99.png").status_code == 404


def test_contrasena_generada_sin_su_pdf_se_avisa(tramite, tesoreria):
    (tramite / "Contrasena_STOD_A-87927.pdf").unlink()
    html = tesoreria.get(f"{DOCS}/documentos").get_data(as_text=True)
    assert "todavía no tiene su PDF" in html and _tipos(html)[0] == "Factura"


def test_carpeta_inexistente_se_avisa_sin_la_ruta(app, tesoreria):
    _detallada(ident=21, carpeta=r"\\servidor\no-existe\x")
    html = tesoreria.get("/m/contrasenas/solicitudes/21/documentos").get_data(as_text=True)
    assert "No se encontraron los archivos de esta solicitud." in html and "no-existe" not in html
    assert tesoreria.get("/m/contrasenas/solicitudes/21/paquete.pdf").status_code == 404


def _tramite_de_otro_equipo(tmp_path, monkeypatch, guardada_en):
    """El robot corrió en otro equipo: guardó su propia ruta, que aquí no existe; aquí la raíz es otra."""
    relativa = Path("Aceptadas", "CANELLA SOCIEDAD ANONIMA", "2026", "12-Diciembre", "14", "NIT-1-2", "GERENTE", "OC-42017333")
    local = tmp_path / "raiz_local" / relativa
    local.mkdir(parents=True)
    (local / "OC-42017333.pdf").write_bytes(_pdf("Orden de compra numero 42017333"))
    monkeypatch.setenv("CONTRASENAS_CARPETA", str(tmp_path / "raiz_local"))
    guardada = guardada_en + "\\" + "\\".join(relativa.parts)
    _detallada(ident=22, carpeta=guardada, ordenes_compra="42017333")
    return local


@pytest.mark.parametrize("guardada_en", [r"Z:\NO_EXISTE\AUTOMATIZACION_CONTRASEÑAS", r"\\no-existe\AUTOMATIZACION_CONTRASEÑAS"])
def test_documentos_de_un_tramite_guardado_por_el_robot_de_otro_equipo(app, tesoreria, tmp_path, monkeypatch, guardada_en):
    local = _tramite_de_otro_equipo(tmp_path, monkeypatch, guardada_en)
    assert documentos.carpeta_de(db.session.get(Solicitud, 22)) == local
    html = tesoreria.get("/m/contrasenas/solicitudes/22/documentos").get_data(as_text=True)
    assert "OC-42017333.pdf" in html and "No se encontraron" not in html
    assert tesoreria.get("/m/contrasenas/solicitudes/22/archivos/OC-42017333.pdf").data.startswith(b"%PDF")


def test_la_ruta_guardada_manda_si_existe_en_este_equipo(app, tmp_path, monkeypatch):
    propia = tmp_path / "propia" / "Aceptadas" / "X"
    propia.mkdir(parents=True)
    (tmp_path / "otra" / "Aceptadas" / "X").mkdir(parents=True)
    monkeypatch.setenv("CONTRASENAS_CARPETA", str(tmp_path / "otra"))
    assert documentos.ubicar_carpeta(str(propia)) == propia


@pytest.mark.parametrize("guardada", [r"Z:\x\Aceptadas\..\..\fuera", r"Z:\x\Pendientes\OC-1", ""])
def test_la_busqueda_en_la_raiz_local_no_sale_de_aceptadas_o_rechazadas(app, tmp_path, monkeypatch, guardada):
    (tmp_path / "fuera").mkdir()
    (tmp_path / "raiz" / "Pendientes" / "OC-1").mkdir(parents=True)
    monkeypatch.setenv("CONTRASENAS_CARPETA", str(tmp_path / "raiz"))
    assert documentos.ubicar_carpeta(guardada) is None


def test_sin_raiz_local_un_tramite_de_otro_equipo_se_avisa(app, tesoreria, tmp_path, monkeypatch):
    _tramite_de_otro_equipo(tmp_path, monkeypatch, r"Z:\NO_EXISTE")
    monkeypatch.delenv("CONTRASENAS_CARPETA")
    html = tesoreria.get("/m/contrasenas/solicitudes/22/documentos").get_data(as_text=True)
    assert "No se encontraron los archivos de esta solicitud." in html


def test_documentos_quedan_en_el_log_y_tienen_enlace_desde_la_lista_y_el_detalle(tramite, tesoreria, stod_vista):
    tesoreria.get(f"{DOCS}/documentos")
    assert any(e["evento"] == "contrasenas.documentos.consultados" for e in _eventos(current_app))
    assert "/solicitudes/20/documentos" in tesoreria.get(f"{DOCS}").get_data(as_text=True)
    assert "/solicitudes/20/documentos" in tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)


def test_oc_de_una_hoja_sin_el_archivo_del_robot():
    ref = {"928661614": "42017333"}
    assert reglas.oc_de_hoja("Orden de compra número 42017333", "x.pdf", [], ref) == ("42017333", "OC")
    assert reglas.oc_de_hoja("FACTURA ELECTRONICA 928661614", "x.pdf", [], ref) == ("42017333", "FAC")
    assert reglas.oc_de_hoja("", "OC-42017334.pdf", [], ref) == ("42017334", "OC")
    assert reglas.oc_de_hoja("", "FAC-928661614.pdf", [], ref) == ("42017333", "FAC")
    assert reglas.oc_de_hoja("Pedido", "pedido.pdf", [], ref) == (None, "UNKNOWN")


# ================================================================ validación de la solicitud (punto 1 del traslado)

from decimal import Decimal  # noqa: E402

from app.modulos.contrasenas.models import FacturaAcumulada  # noqa: E402

PENDIENTE = {
    "estado": "REVISAR", "total": 1620.0,
    "encabezado": {"empresa": "CANELLA, S.A.", "id_empresa": 1, "proveedor_nit": "5596357-9",
                   "proveedor_nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "autorizador_codigo": 15,
                   "autorizador_nombre": "ANA LOPEZ - COMPRAS", "moneda": "Q", "fecha_cheque": "2026-12-11"},
    "lineas": [{"referencia": "928661614", "referencia_stod": "A-928661614", "orden_compra": "42017333", "total": 1120.0},
               {"referencia": "928661615", "referencia_stod": "A-928661615", "orden_compra": "42017333", "total": 500.0}],
    "alertas": [{"nivel": "revisar", "tipo": "fecha_cheque", "referencia": None, "mensaje": "La fecha de cheque cae en feriado."}],
}


def _propuesta(**encabezado):
    p = json.loads(json.dumps(PENDIENTE))
    p["encabezado"].update(encabezado)
    return p


class StodValidacion(StodGerentes):
    """STOD simulado con lo que se vuelve a consultar al aceptar: facturas ya en contraseñas y anticipos en SAP."""

    def __init__(self, en_contrasenas=(), anticipos=None, ocs_sap=None, totales_oc=None, **kw):
        super().__init__(**kw)
        self.en_contrasenas, self.anticipos = list(en_contrasenas), anticipos or {}
        self.ocs_sap = ocs_sap   # {oc: {"anulada", "nit_proveedor"}}; None: toda OC existe y está vigente
        self.totales_oc = totales_oc if totales_oc is not None else {"42017333": 1620.0}

    def datos_ocs_sap(self, ocs, id_empresa):
        self.consultas.append(("totales_oc", sorted(str(oc) for oc in ocs)))
        return {str(oc): {"total": self.totales_oc[str(oc)]} for oc in ocs if str(oc) in self.totales_oc}

    def estado_ocs_sap(self, ocs, id_empresa):
        if self.ocs_sap is None:
            return {str(oc): {"anulada": False, "nit_proveedor": ""} for oc in ocs}
        return {str(oc): self.ocs_sap[str(oc)] for oc in ocs if str(oc) in self.ocs_sap}

    def contrasenas_de_facturas(self, referencias):
        self.consultas.append(("facturas", sorted(referencias)))
        return self.en_contrasenas

    def anticipos_de_ocs(self, ocs, id_empresa):
        self.consultas.append(("anticipos", list(ocs), id_empresa))
        return self.anticipos


class GrabadorValidacion(GrabadorFalso):
    def grabar_contrasena(self, parametros):
        self.llamadas.append(("grabar", parametros))
        if self.error:
            raise EscrituraBloqueada(self.error)
        return {"contrasena": 91300, "serie": "VE", "numero": 3343, "total": 1620.0, "facturas": 2}


@pytest.fixture
def validar(monkeypatch):
    estado = SimpleNamespace(stod=StodValidacion(), grabador=GrabadorValidacion())
    monkeypatch.setattr(views, "fuente_stod", lambda: estado.stod)
    monkeypatch.setattr(views, "fuente_grabador", lambda: estado.grabador)
    monkeypatch.setattr(configuracion, "leer", lambda: configuracion.ConfiguracionStod(
        servidor="128.1.200.70", base="STOD_SAPBONE", usuario="u", contrasena="c", grabar=estado.grabar))
    estado.grabar = False
    return estado


@pytest.fixture
def opera(entrar_como):
    return entrar_como(_con_nivel("opera", "valida"))


def _pendiente(ident=40, propuesta=None, estado_contrasena="PENDIENTE", validacion=None, nit="5596357-9"):
    db.session.add(Solicitud(id=ident, msg_id=f"V{ident}", remitente="ventas@proveedor.test", asunto="Trámite",
                             recibido=datetime(2026, 12, 2, 15), estado="Aceptada", estado_contrasena=estado_contrasena,
                             propuesta=json.dumps(propuesta or PENDIENTE), nit=nit,
                             validacion=json.dumps(validacion) if validacion else None))
    db.session.commit()
    return f"{INICIO}solicitudes/{ident}"


def _accion(cliente, url, accion, **datos):
    return cliente.post(f"{url}/validar", data={"accion": accion, **datos}, follow_redirects=True).get_data(as_text=True)


def _recargar(ident=40):
    db.session.expire_all()
    s = db.session.get(Solicitud, ident)
    return s, reglas.json_cargar(s.validacion) or {}


# ---------------------------------------------------------------- reglas puras

def test_nit_limpio_compara_con_o_sin_guion():
    assert reglas.nit_limpio(" 5596357-9 ") == reglas.nit_limpio("55963579") == "55963579"
    assert reglas.nit_limpio("1234567-k") == "1234567K"


def test_parametros_exactos_de_p1_y_p2():
    p = _propuesta()
    p["lineas"][1]["orden_compra"] = "OC-SIN-NUMERO"
    datos = reglas.parametros_stod(p, "ROBOT_STOD")
    assert datos["p1"] == {"@IdEmpresa": 1, "@Autorizador": 15, "@Proveedor": "5596357-9",
                           "@Nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "@UsuarioP": "ROBOT_STOD",
                           "@FechaEntregaCheque": "2026-12-11", "@usuario": "ROBOT_STOD", "@Moneda": "Q"}
    assert [(l["@Referencia"], l["@Total"], l["@OrdenCompra"]) for l in datos["p2"]] == [
        ("A-928661614", 1120.0, 42017333), ("A-928661615", 500.0, 0)]


def test_correcciones_cambian_gerente_fecha_y_facturas_sin_tocar_montos():
    p = _propuesta()
    p["alertas"].append({"nivel": "revisar", "tipo": "monto", "referencia": "928661615", "mensaje": "x"})
    vigente, errores = consulta.aplicar_correcciones(p, {"autorizador_codigo": "20", "fecha_cheque": "2026-12-18",
                                                         "lineas_quitadas": ["928661615"]}, StodGerentes())
    assert errores == []
    assert (vigente["encabezado"]["autorizador_codigo"], vigente["encabezado"]["autorizador_nombre"]) == (20, "LUIS PAZ - VENTAS")
    assert vigente["encabezado"]["fecha_cheque"] == "2026-12-18"
    assert [l["referencia"] for l in vigente["lineas"]] == ["928661614"] and vigente["total"] == 1120.0
    assert vigente["alertas"] == [] and vigente["estado"] == "LISTA"
    assert p["total"] == 1620.0   # la propuesta del robot no cambia


@pytest.mark.parametrize("correcciones, error", [
    ({"autorizador_codigo": "99"}, "no es un autorizador activo en STOD"),
    ({"fecha_cheque": "18/12/2026"}, "La fecha de cheque no es válida"),
    ({"lineas_quitadas": ["928661614", "928661615"]}, "al menos una factura"),
])
def test_correcciones_invalidas_dan_error(correcciones, error):
    _, errores = consulta.aplicar_correcciones(_propuesta(), correcciones, StodGerentes())
    assert len(errores) == 1 and error in errores[0]


def test_revisado_marca_las_alertas_revisar_como_revisadas():
    vigente, _ = consulta.aplicar_correcciones(_propuesta(), {"revisado": "2026-12-02T10:00:00"}, StodGerentes())
    assert vigente["alertas"][0]["nivel"] == "revisada" and vigente["estado"] == "LISTA"


def test_sin_stod_las_correcciones_de_fecha_y_facturas_se_aplican_igual():
    vigente, errores = consulta.aplicar_correcciones(_propuesta(), {"autorizador_codigo": "20", "lineas_quitadas": ["928661615"]},
                                                     consulta._SinStod())
    assert errores == ["No se pudo consultar STOD para comprobar el autorizador elegido."]
    assert vigente["total"] == 1120.0 and vigente["encabezado"]["autorizador_codigo"] == 15


def test_revalidar_bloquea_factura_vigente_del_mismo_nit_y_anticipos():
    stod = StodValidacion(en_contrasenas=[
        {"Contrasena": 1, "Serie": "A", "Numero": 7, "Proveedor": "55963579", "Referencia": "A-928661614"},
        {"Contrasena": 2, "Serie": "B", "Numero": 8, "Proveedor": "111", "Referencia": "928661615"}],
        anticipos={"42017333": [{"DocNum": 555, "DocTotal": 100.0}]})
    p = consulta.revalidar_en_stod(_propuesta(), stod)
    tipos = sorted((a["tipo"], a["nivel"], a["referencia"]) for a in p["alertas"])
    assert tipos == [("anticipo", "bloqueo", None), ("duplicado", "bloqueo", "928661614"),
                     ("duplicado", "revisar", "928661615"), ("fecha_cheque", "revisar", None)]
    assert p["estado"] == "BLOQUEADA"
    assert ("facturas", ["928661614", "928661615", "A-928661614", "A-928661615"]) in stod.consultas


# ---------------------------------------------------------------- corregir factura, OC y monto (lo que el robot leyó mal)

def _editar(ref="928661615", **cambio):
    return {"lineas_editadas": {ref: {"referencia": ref, "orden_compra": "42017333", "total": "500.00", **cambio}}}


def test_corregir_numero_oc_y_monto_de_una_factura():
    p = _propuesta()
    p["lineas"][1].update(orden_compra="42017334", total=380.0)
    stod = StodValidacion(totales_oc={"42017333": 1620.0})
    vigente, errores = consulta.aplicar_correcciones(p, _editar(referencia="928661699", total="500.00"), stod)
    assert errores == []
    l = vigente["lineas"][1]
    assert (l["referencia"], l["referencia_stod"], l["orden_compra"], l["total"]) == ("928661699", "A-928661699", "42017333", 500.0)
    assert l["leido"] == {"referencia": "928661615", "orden_compra": "42017334", "total": 380.0}
    assert vigente["total"] == 1620.0 and vigente["estado"] == "REVISAR"
    assert ("facturas", ["928661699", "A-928661699"]) in stod.consultas and ("totales_oc", ["42017333"]) in stod.consultas
    assert p["lineas"][1]["total"] == 380.0   # la propuesta del robot no cambia
    assert reglas.parametros_stod(vigente, "R")["p2"][1]["@Referencia"] == "A-928661699"


def test_monto_corregido_que_no_cuadra_con_la_oc_en_sap_bloquea():
    vigente, errores = consulta.aplicar_correcciones(_propuesta(), _editar(total="2,761.00"), StodValidacion())
    assert errores == []
    alerta = next(a for a in vigente["alertas"] if a["tipo"] == "monto_oc")
    assert alerta["nivel"] == "bloqueo" and "suman Q3,881.00" in alerta["mensaje"] and "Q1,620.00" in alerta["mensaje"]
    assert vigente["estado"] == "BLOQUEADA"


def test_factura_corregida_que_ya_tiene_contrasena_bloquea_y_quita_el_aviso_del_numero_viejo():
    p = _propuesta()
    p["alertas"].append({"nivel": "bloqueo", "tipo": "referencia", "referencia": "928661615", "mensaje": "Es el número de la OC"})
    stod = StodValidacion(en_contrasenas=[{"Contrasena": 1, "Serie": "A", "Numero": 7, "Proveedor": "55963579",
                                           "Referencia": "A-928661699"}])
    vigente, _ = consulta.aplicar_correcciones(p, _editar(referencia="928661699"), stod)
    tipos = sorted((a["tipo"], a["referencia"]) for a in vigente["alertas"] if a["nivel"] == "bloqueo")
    assert tipos == [("duplicado", "928661699")]


def test_factura_corregida_con_el_numero_de_la_oc_bloquea():
    vigente, _ = consulta.aplicar_correcciones(_propuesta(), _editar(referencia="42017333"), StodValidacion())
    assert any(a["tipo"] == "referencia" and a["nivel"] == "bloqueo" for a in vigente["alertas"])


@pytest.mark.parametrize("cambio, error", [
    ({"referencia": "9286-616"}, "número de factura «9286-616» no es válido"),
    ({"referencia": ""}, "número de factura «» no es válido"),
    ({"orden_compra": "OC4202"}, "La OC «OC4202» no es válida"),
    ({"total": "abc"}, "El monto «abc» de la factura 928661615 no es válido"),
    ({"total": "0"}, "El monto «0» de la factura 928661615 no es válido"),
    ({"referencia": "928661614"}, "La factura 928661614 está dos veces"),
])
def test_correccion_de_factura_invalida_da_error(cambio, error):
    _, errores = consulta.aplicar_correcciones(_propuesta(), _editar(**cambio), StodValidacion())
    assert any(error in e for e in errores), errores


def test_sin_stod_no_se_acepta_una_factura_corregida():
    _, errores = consulta.aplicar_correcciones(_propuesta(), _editar(total="600.00"), consulta._SinStod())
    assert errores == ["No se pudieron comprobar en STOD y SAP las facturas corregidas. Inténtelo de nuevo."]


def test_una_factura_corregida_nunca_se_crea_sola():
    validacion = json.dumps({"correcciones": _editar(total="600.00")})
    assert reglas.tipo_emision_de(json.dumps(PENDIENTE), validacion)[0] == "MANUAL"


# ---------------------------------------------------------------- STOD: consultas nuevas (solo SELECT)

def test_facturas_en_contrasenas_vigentes_y_anticipos_son_solo_consultas(config_stod):
    def respuesta(sql, params):
        if "CPRO_Empresa" in sql:
            return ["Servidor", "Base_Datos"], [("SRV-SAP", "SBO_CANELLA")]
        if "OVPM" in sql:
            return ["DocNum", "DocTotal", "DocDate", "U_OCDocNum"], [(i, 1.0, None, "42017333") for i in range(7)]
        return ["Contrasena", "Referencia"], [(1, "A-928661614")]
    conexion = _ConexionFalsa(respuesta)
    stod = StodPruebas(config_stod, conectar=lambda *a, **k: conexion)
    assert stod.contrasenas_de_facturas(["928661614", " "]) == [{"Contrasena": 1, "Referencia": "A-928661614"}]
    assert conexion.consultas[0][1] == ("928661614", "%-928661614") and "Estado = 'P'" in conexion.consultas[0][0]
    anticipos = stod.anticipos_de_ocs(["42017333"], 1)
    assert len(anticipos["42017333"]) == 5   # como el prototipo: hasta 5 pagos por OC
    assert "[SRV-SAP].[SBO_CANELLA].dbo.OVPM" in conexion.consultas[-1][0]
    assert stod.anticipos_de_ocs([], 1) == {}


def test_contrasenas_vigentes_de_las_ocs_es_solo_consulta(config_stod):
    conexion = _ConexionFalsa(lambda sql, params: (["Contrasena", "Referencia", "OrdenCompra"], [(1, "F1", 44021165)]))
    stod = StodPruebas(config_stod, conectar=lambda *a, **k: conexion)
    assert stod.contrasenas_de_ocs(["44021165", "X1", ""]) == [{"Contrasena": 1, "Referencia": "F1", "OrdenCompra": 44021165}]
    sql, params = conexion.consultas[0]
    assert sql.lstrip().upper().startswith("SELECT") and "Estado = 'P'" in sql and tuple(params) == (44021165,)
    assert stod.contrasenas_de_ocs([]) == []


# ---------------------------------------------------------------- grabación P1/P2 (solo STOD de pruebas)

class _ConexionGrabacion:
    """STOD de pruebas simulado para P1/P2: responde según la consulta y registra lo ejecutado."""

    def __init__(self, servidor=("SRV-DESAIT5", "STOD_SAPBONE"), series=(("VE", 3343),), detalle=None,
                 mismo_numero=(1,), esperando=(0,), numero_grabado=(3343,), turno=0, ya_vigente=None):
        self.servidor, self.series, self.autocommit = servidor, list(series), True
        # Respuesta de sp_getapplock (0 = turno concedido, negativo = no llegó) y factura que ya está en otra vigente
        self.turno, self.ya_vigente = turno, ya_vigente
        self.detalle = detalle if detalle is not None else [("A-928661614", Decimal("1120.00"), 42017333),
                                                            ("A-928661615", Decimal("500.00"), 42017333)]
        self.ejecutadas, self.confirmada, self.deshecha, self.cerrada = [], False, False, False
        # Una respuesta por intento (la última se repite): cuántas contraseñas tienen el número, cuántas sesiones
        # esperan a la del robot y qué número le dio P1
        self.mismo_numero, self.esperando, self.numero_grabado = list(mismo_numero), list(esperando), list(numero_grabado)
        self.confirmaciones, self.deshechas = 0, 0

    @staticmethod
    def _siguiente(valores):
        return valores.pop(0) if len(valores) > 1 else valores[0]

    def cursor(self):
        conexion = self

        class Cursor:
            description = None

            def execute(self, sql, params=()):
                conexion.ejecutadas.append((sql, tuple(params)))
                self.description = [("x",)] if "EXEC" in sql else None
                if "@@SERVERNAME" in sql:
                    self._uno = conexion.servidor
                elif "sp_getapplock" in sql:
                    self._uno = (conexion.turno,)
                elif "AS ya_vigente" in sql:
                    self._uno = conexion.ya_vigente
                elif "CPRO_Parametros" in sql:
                    self._todos = conexion.series
                elif "InsertarContrasenasP1" in sql:
                    self._uno = (1, "91300")
                elif "InsertarContrasenasP2" in sql:
                    self._uno = (1, "Ok")
                elif "sys.dm_exec_requests" in sql:
                    self._uno = (1, conexion._siguiente(conexion.esperando))
                elif "AS mismo_numero" in sql:
                    self._uno = (conexion._siguiente(conexion.mismo_numero),)
                elif "COUNT(*)" in sql:
                    self._uno = (len(conexion.detalle), sum(t for _, t, _ in conexion.detalle))
                elif "FROM CPRO_ContrasenasMaestro" in sql:
                    self._uno = ("VE", conexion._siguiente(conexion.numero_grabado), 1, "5596357-9", "ROBOT_STOD")
                elif "LTRIM(RTRIM(Referencia))" in sql:
                    self._todos = conexion.detalle

            def fetchone(self):
                return self._uno

            def fetchall(self):
                return self._todos

            def nextset(self):
                return False

        return Cursor()

    def commit(self):
        self.confirmada = True
        self.confirmaciones += 1

    def rollback(self):
        self.deshecha = True
        self.deshechas += 1

    def close(self):
        self.cerrada = True


def _grabador(conexion, servidor="128.1.200.70", grabar_desde=""):
    from app.modulos.contrasenas.stod_escritura import GrabadorStodPruebas
    config = configuracion.ConfiguracionStod(servidor=servidor, base="STOD_SAPBONE", usuario="u", contrasena="c",
                                             grabar_desde=grabar_desde)
    return GrabadorStodPruebas(config, conectar=lambda *a: conexion, pausa_reintento=0)


def test_grabar_crea_p1_y_una_p2_por_factura_y_verifica_lo_grabado():
    conexion = _ConexionGrabacion()
    generada = _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    assert generada == {"contrasena": 91300, "serie": "VE", "numero": 3343, "total": 1620.0, "facturas": 2}
    procedimientos = [sql.split("EXEC dbo.")[1].split(" ")[0] for sql, _ in conexion.ejecutadas if "EXEC dbo." in sql]
    assert procedimientos == ["CPRO_InsertarContrasenasP1", "CPRO_InsertarContrasenasP2", "CPRO_InsertarContrasenasP2"]
    p2 = [p for sql, p in conexion.ejecutadas if "P2" in sql and "EXEC" in sql]
    assert p2[0] == (91300, "A-928661614", Decimal("1120.00"), 42017333, "ROBOT_STOD")
    assert conexion.confirmada and not conexion.deshecha and conexion.cerrada


def test_grabar_toma_turno_por_proveedor_y_revisa_duplicados_antes_de_p1():
    """Robot y Aceptar a la vez con la misma solicitud: el segundo espera al primero y ve su contraseña (15/12/2026)."""
    conexion = _ConexionGrabacion()
    _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    consultas = [sql for sql, _ in conexion.ejecutadas]
    turno = next(i for i, sql in enumerate(consultas) if "sp_getapplock" in sql)
    duplicados = next(i for i, sql in enumerate(consultas) if "AS ya_vigente" in sql)
    p1 = next(i for i, sql in enumerate(consultas) if "InsertarContrasenasP1" in sql)
    assert turno < duplicados < p1
    assert conexion.ejecutadas[turno][1] == ("ORBIT contrasena 5596357-9",)
    assert conexion.ejecutadas[duplicados][1] == ("5596357-9", "A-928661614", "A-928661615")


def test_grabar_no_crea_otra_si_la_factura_ya_tiene_contrasena_vigente():
    conexion = _ConexionGrabacion(ya_vigente=("A", 88112, "A-928661614"))
    with pytest.raises(EscrituraBloqueada, match="A-928661614 ya tiene la contraseña A-88112"):
        _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    assert not any("InsertarContrasenas" in sql for sql, _ in conexion.ejecutadas)
    assert conexion.deshecha and not conexion.confirmada


def test_grabar_no_sigue_si_no_le_toca_el_turno():
    conexion = _ConexionGrabacion(turno=-1)
    with pytest.raises(EscrituraBloqueada, match="mismo proveedor"):
        _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    assert not any("InsertarContrasenas" in sql for sql, _ in conexion.ejecutadas) and not conexion.confirmada


def test_grabar_deshace_todo_si_el_detalle_no_coincide():
    conexion = _ConexionGrabacion(detalle=[("A-928661614", Decimal("1120.00"), 42017333),
                                           ("A-999", Decimal("500.00"), 42017333)])
    with pytest.raises(EscrituraBloqueada, match="no coincide con lo validado"):
        _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    assert conexion.deshecha and not conexion.confirmada


def test_grabar_revisa_numero_repetido_y_sesiones_en_espera_justo_antes_de_confirmar():
    conexion = _ConexionGrabacion()
    _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    consultas = [sql for sql, _ in conexion.ejecutadas]
    assert "AS mismo_numero" in consultas[-2] and "sys.dm_exec_requests" in consultas[-1]
    assert [p for sql, p in conexion.ejecutadas if "AS mismo_numero" in sql] == [("VE", 3343)]
    assert conexion.confirmaciones == 1 and conexion.deshechas == 0


def test_si_una_persona_espera_su_numero_el_robot_deshace_y_reintenta():
    """Caso 1: CPALACIOS graba a mano mientras el robot tiene abierta su grabación. Con lecturas de versión (RCSI)
    STOD le daría el mismo número; el robot la ve esperando, deshace la suya y la persona se queda con su número."""
    conexion = _ConexionGrabacion(esperando=(1, 0))
    generada = _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    assert generada["numero"] == 3343
    assert conexion.deshechas == 1 and conexion.confirmaciones == 1
    assert sum("InsertarContrasenasP1" in sql for sql, _ in conexion.ejecutadas) == 2


def test_si_el_numero_ya_lo_tiene_otra_contrasena_el_robot_deshace_y_reintenta():
    """Caso 2: la grabación manual confirmó primero con el mismo número que leyó el robot."""
    conexion = _ConexionGrabacion(mismo_numero=(2, 1))
    _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    assert conexion.deshechas == 1 and conexion.confirmaciones == 1


def test_si_el_contador_avanzo_antes_de_p1_el_robot_reintenta():
    conexion = _ConexionGrabacion(numero_grabado=(3344, 3343))
    _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    assert conexion.deshechas == 1 and conexion.confirmaciones == 1


def test_si_la_disputa_por_el_numero_sigue_no_graba_nada():
    conexion = _ConexionGrabacion(mismo_numero=(2,))
    with pytest.raises(EscrituraBloqueada, match="misma serie"):
        _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    assert conexion.confirmaciones == 0 and conexion.deshechas == 3


def test_grabar_exige_una_sola_serie_del_robot():
    conexion = _ConexionGrabacion(series=[("VE", 1), ("A", 2)])
    with pytest.raises(EscrituraBloqueada, match="exactamente una serie"):
        _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    assert not any("EXEC dbo." in sql for sql, _ in conexion.ejecutadas) and conexion.deshecha


def test_grabar_nunca_escribe_fuera_de_stod_de_pruebas_o_de_produccion():
    with pytest.raises(EscrituraBloqueada, match="no es el de STOD de pruebas ni el de producción"):
        _grabador(_ConexionGrabacion(), servidor="128.1.200.99").grabar_contrasena(
            reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    with pytest.raises(EscrituraBloqueada, match="falta la fecha y hora del pase"):
        _grabador(_ConexionGrabacion(), servidor="128.1.200.180").grabar_contrasena(
            reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    conexion = _ConexionGrabacion(servidor=("SRV-PRODUCCION", "STOD_SAPBONE"))
    with pytest.raises(EscrituraBloqueada, match="no es la base de STOD de pruebas"):
        _grabador(conexion).grabar_contrasena(reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    assert not any("EXEC" in sql for sql, _ in conexion.ejecutadas)


def test_con_la_fecha_del_pase_se_graba_en_stod_de_produccion():
    conexion = _ConexionGrabacion(servidor=("SRV-STOD2022", "STOD_SAPBONE"))
    generada = _grabador(conexion, servidor="128.1.200.180", grabar_desde="2026-12-02T08:00").grabar_contrasena(
        reglas.parametros_stod(_propuesta(), "ROBOT_STOD"))
    assert generada["numero"] == 3343 and conexion.confirmada


def test_la_grabacion_esta_apagada_salvo_que_se_encienda(config_stod, monkeypatch):
    assert configuracion.leer().grabar is False
    monkeypatch.setenv("CONTRASENAS_STOD_GRABAR", "1")
    assert configuracion.leer().grabar is True


# ---------------------------------------------------------------- pantalla: permisos

@pytest.mark.parametrize("nivel", ["supervisa"])
def test_quien_supervisa_no_valida_ni_registra_terceros(app, entrar_como, validar, nivel):
    c = entrar_como(_con_nivel(nivel))
    url = _pendiente()
    html = c.get(url).get_data(as_text=True)
    assert 'id="validar"' not in html and "Registrar tercero" not in html
    for accion in ("corregir", "aceptar", "rechazar", "reabrir"):
        assert c.post(f"{url}/validar", data={"accion": accion, "motivo": "x"}).status_code == 403
    assert c.post(f"{url}/tercero").status_code == 403
    assert db.session.get(Solicitud, 40).estado_contrasena == "PENDIENTE"


def test_quien_opera_ve_el_formulario_de_validacion(app, opera, validar):
    html = opera.get(_pendiente()).get_data(as_text=True)
    assert 'id="validar"' in html and "Simulación: Aceptar no graba en STOD" in html
    assert ">LUIS PAZ - VENTAS</option>" in html and "20 - LUIS PAZ" not in html and 'name="quitar"' in html and "Vista previa" in html


def test_las_ya_resueltas_no_muestran_el_formulario(app, opera, validar):
    html = opera.get(_pendiente(estado_contrasena="GENERADA")).get_data(as_text=True)
    assert 'id="validar"' not in html


def test_rechazar_empleado_nuevo_es_solo_para_quien_administra(app, opera, validar):
    assert opera.post(f"{INICIO}autorizadores/empleado/rechazar", data={"persona": "x", "registros": "40"}).status_code == 403


# ---------------------------------------------------------------- corregir y aceptar

def test_aplicar_cambios_guarda_las_correcciones_y_las_muestra(app, opera, validar):
    url = _pendiente()
    html = _accion(opera, url, "corregir", autorizador_codigo="20", fecha_cheque="2026-12-18", quitar="928661615")
    assert "Cambios aplicados" in html and "LUIS PAZ - VENTAS" in html and "1,120.00" in html
    s, v = _recargar()
    assert s.estado_contrasena == "PENDIENTE"
    assert v["correcciones"]["autorizador_codigo"] == "20" and v["correcciones"]["lineas_quitadas"] == ["928661615"]
    assert v["correcciones"]["revisado"]
    assert any(e["evento"] == "contrasenas.solicitud.corregida" for e in _eventos(app))


def _lineas_del_formulario(*lineas):
    return {"linea_original": [l[0] for l in lineas], "linea_referencia": [l[1] for l in lineas],
            "linea_oc": [l[2] for l in lineas], "linea_monto": [l[3] for l in lineas]}


def test_el_detalle_muestra_condicion_y_forma_de_pago_y_las_facturas_editables(app, opera, validar):
    html = opera.get(_pendiente(propuesta=_propuesta(condiciones_pago="30 dias", forma_pago="BI-TRANSF-GTQ"))).get_data(as_text=True)
    assert "Condición de pago" in html and "30 dias" in html and "BI-TRANSF-GTQ" in html
    assert 'name="linea_referencia" value="928661615"' in html and 'name="linea_monto" value="500.00"' in html
    sin_forma = opera.get(_pendiente(41, propuesta=_propuesta(forma_pago=""))).get_data(as_text=True)
    assert "Sin forma de pago en SAP" in sin_forma


def test_stod_se_nombra_de_pruebas_solo_mientras_el_servidor_es_el_de_pruebas(monkeypatch):
    base = {"base": "STOD_SAPBONE", "usuario": "u", "contrasena": "c"}
    assert configuracion.ConfiguracionStod(servidor="128.1.200.70", **base).nombre == "STOD de pruebas"
    assert configuracion.ConfiguracionStod(servidor="SRV-STOD2022", **base).nombre == "STOD"
    monkeypatch.delenv("CONTRASENAS_STOD_SERVIDOR", raising=False)
    assert configuracion.nombre_stod() == "STOD"


def test_en_produccion_la_pantalla_no_dice_stod_de_pruebas(app, opera, validar, monkeypatch):
    monkeypatch.setattr(configuracion, "leer", lambda: configuracion.ConfiguracionStod(
        servidor="SRV-STOD2022", base="STOD_SAPBONE", usuario="u", contrasena="c", grabar=True))
    html = opera.get(_pendiente()).get_data(as_text=True)
    assert "Aceptar graba en STOD<" in html and "de pruebas" not in html


def test_la_nota_de_facturas_corregidas_sale_solo_si_hay_alguna(app, opera, validar):
    assert "facturas corregidas a mano" not in opera.get(_pendiente()).get_data(as_text=True)
    con = opera.get(_pendiente(41, validacion={"correcciones": _editar(total="600.00")})).get_data(as_text=True)
    assert "facturas corregidas a mano" in con


def test_aplicar_cambios_guarda_solo_la_factura_corregida_y_la_marca(app, opera, validar):
    url = _pendiente()
    html = _accion(opera, url, "corregir", fecha_cheque="2026-12-11",
                   **_lineas_del_formulario(("928661614", "928661614", "42017333", "1,120.00"),
                                            ("928661615", "928661699", "42017333", "500")))
    assert "Cambios aplicados" in html and "corregida" in html and "928661615 → 928661699" in html
    _, v = _recargar()
    assert v["correcciones"]["lineas_editadas"] == {
        "928661615": {"referencia": "928661699", "orden_compra": "42017333", "total": "500"}}


def test_aceptar_graba_la_factura_corregida(app, opera, validar):
    validar.grabar = True
    url = _pendiente()
    _accion(opera, url, "aceptar", fecha_cheque="2026-12-11",
            **_lineas_del_formulario(("928661614", "928661614", "42017333", "1120.00"),
                                     ("928661615", "928661699", "42017333", "500.00")))
    p2 = validar.grabador.llamadas[-1][1]["p2"]
    assert [(l["@Referencia"], l["@Total"]) for l in p2] == [("A-928661614", 1120.0), ("A-928661699", 500.0)]


def test_aceptar_no_graba_si_el_monto_corregido_no_cuadra_con_la_oc(app, opera, validar):
    validar.grabar = True
    url = _pendiente()
    html = _accion(opera, url, "aceptar", fecha_cheque="2026-12-11",
                   **_lineas_del_formulario(("928661614", "928661614", "42017333", "1120.00"),
                                            ("928661615", "928661615", "42017333", "900.00")))
    assert "hay alertas que bloquean" in html and not validar.grabador.llamadas
    assert _recargar()[0].estado_contrasena == "PENDIENTE"


def test_rechazar_libera_tambien_el_numero_que_leyo_el_robot(app, opera, validar):
    db.session.add(FacturaAcumulada(id_transaccion="5596357-9_928661615", nit_proveedor="5596357-9",
                                    numero_factura="928661615", orden_compra="42017333", monto_esperado=Decimal("1620"),
                                    monto_recibido_acumulado=Decimal("500"), monto_pendiente=Decimal("0"), estado="COMPLETO"))
    url = _pendiente(validacion={"correcciones": _editar(referencia="928661699")})
    _accion(opera, url, "rechazar")
    assert db.session.get(FacturaAcumulada, "5596357-9_928661615") is None


def test_aceptar_en_simulacion_deja_validada_con_los_parametros_y_el_usuario(app, opera, validar):
    url = _pendiente()
    html = _accion(opera, url, "aceptar", fecha_cheque="2026-12-11")
    assert "VALIDADA (simulación)" in html
    s, v = _recargar()
    assert s.estado_contrasena == "VALIDADA" and v["modo"] == "SIMULACION" and v["usuario"] == "valida"
    assert v["parametros"]["p1"]["@usuario"] == "ROBOT_STOD" and len(v["parametros"]["p2"]) == 2
    assert v["propuesta_validada"]["total"] == 1620.0
    assert validar.grabador.llamadas == []   # simulación: nada en STOD
    assert "Datos exactos para STOD (P1 / P2)" in opera.get(url).get_data(as_text=True)


def test_aceptar_vuelve_a_consultar_stod_y_no_acepta_si_hay_bloqueo(app, opera, validar):
    validar.stod.anticipos = {"42017333": [{"DocNum": 9, "DocTotal": 1.0}]}
    html = _accion(opera, _pendiente(), "aceptar")
    assert "hay alertas que bloquean" in html
    assert _recargar()[0].estado_contrasena == "PENDIENTE"


def test_aceptar_crea_la_contrasena_aunque_el_proveedor_no_tenga_forma_de_pago(app, opera, validar):
    """Tesorería, 18/12/2026: sin forma de pago en SAP no se crea sola, pero quien valida la puede aceptar."""
    validar.grabar = True
    p = _propuesta(codigo_proveedor="P007242", forma_pago="")
    p["alertas"].append({"nivel": "bloqueo", "tipo": "forma_pago", "referencia": None, "mensaje": "Texto anterior."})
    p["estado"] = "BLOQUEADA"
    url = _pendiente(propuesta=p)
    html = opera.get(url).get_data(as_text=True)
    assert "Puede crearla con Aceptar" in html and "Bloqueada" not in html
    html = _accion(opera, url, "aceptar")
    assert "hay alertas que bloquean" not in html and "Contraseña VE-3343 generada" in html
    assert _recargar()[0].estado_contrasena == "GENERADA" and len(validar.grabador.llamadas) == 1


def test_aceptar_sin_gerente_pide_elegirlo(app, opera, validar):
    p = _propuesta(autorizador_codigo=None)
    p["alertas"] = [{"nivel": "gerente", "tipo": "autorizador", "referencia": None, "mensaje": "Sin gerente."}]
    html = _accion(opera, _pendiente(propuesta=p), "aceptar")
    assert "Elija el gerente autorizador" in html and _recargar()[0].estado_contrasena == "PENDIENTE"


def test_aceptar_dos_veces_solo_valida_una(app, opera, validar):
    url = _pendiente()
    _accion(opera, url, "aceptar")
    html = _accion(opera, url, "aceptar")
    assert "ya no se puede modificar" in html


def test_con_la_grabacion_encendida_aceptar_graba_en_stod_de_pruebas(app, opera, validar):
    validar.grabar = True
    url = _pendiente()
    assert "Aceptar graba en STOD de pruebas" in opera.get(url).get_data(as_text=True)
    html = _accion(opera, url, "aceptar")
    assert "Contraseña VE-3343 generada en STOD de pruebas" in html
    s, v = _recargar()
    assert s.estado_contrasena == "GENERADA" and v["stod"]["contrasena"] == 91300 and v["modo"] == "GRABACION"
    assert validar.grabador.llamadas[0][1]["p1"]["@Autorizador"] == 15
    assert any(e["evento"] == "contrasenas.solicitud.generada" for e in _eventos(app))


@pytest.mark.parametrize("desde, graba", [("", False), ("2026-12-02T10:00", False), ("2026-12-02T08:00", True)])
def test_en_stod_de_produccion_solo_se_aceptan_correos_desde_el_pase(app, opera, validar, monkeypatch, desde, graba):
    """Producción arranca desde cero: la solicitud llegó el 02/12 a las 09:00 de Guatemala."""
    validar.grabar = True
    monkeypatch.setattr(configuracion, "leer", lambda: configuracion.ConfiguracionStod(
        servidor="128.1.200.180", base="STOD_SAPBONE", usuario="u", contrasena="c", grabar=True, grabar_desde=desde))
    html = _accion(opera, _pendiente(), "aceptar")
    if graba:
        assert _recargar()[0].estado_contrasena == "GENERADA" and len(validar.grabador.llamadas) == 1
    else:
        assert "No se puede aceptar" in html and "STOD de producción" in html
        assert _recargar()[0].estado_contrasena == "PENDIENTE" and validar.grabador.llamadas == []


def test_si_stod_no_graba_queda_en_error_con_el_motivo(app, opera, validar):
    validar.grabar, validar.grabador.error = True, "P1 no creó la contraseña: proveedor inválido"
    html = _accion(opera, _pendiente(), "aceptar")
    assert "No se grabó en STOD" in html and "proveedor inválido" in html
    s, v = _recargar()
    assert s.estado_contrasena == "ERROR" and "proveedor inválido" in v["error_grabacion"]


def test_recordar_gerente_lo_guarda_en_autorizadores(app, opera, validar):
    p = _propuesta(autorizador_codigo=None, autorizador_nombre="", realizado_por="COMPRAS - Julissa Gomez")
    _accion(opera, _pendiente(propuesta=p), "corregir", autorizador_codigo="20", recordar_autorizador="1",
            persona_autorizador="Julissa Gomez")
    assert [(m.persona, m.gerente) for m in Autorizador.query.all()] == [("Julissa Gomez", "LUIS PAZ - VENTAS")]


# ---------------------------------------------------------------- rechazar, reabrir, terceros, vista previa

def _acumulada(nit, factura):
    db.session.add(FacturaAcumulada(id_transaccion=f"{nit}_{factura}", nit_proveedor=nit, numero_factura=factura,
                                    monto_esperado=1, monto_pendiente=0, estado="COMPLETA"))


def test_rechazar_sin_motivo_y_libera_solo_sus_facturas(app, opera, validar):
    url = _pendiente()
    assert 'name="motivo"' not in opera.get(url).get_data(as_text=True)
    for nit, factura in (("5596357-9", "928661614"), ("5596357-9", "928661615"), ("5596357-9", "otra"), ("111", "928661614")):
        _acumulada(nit, factura)
    db.session.commit()
    html = _accion(opera, url, "rechazar")
    assert "facturas quedaron liberadas" in html
    s, v = _recargar()
    assert (s.estado_contrasena, s.estado, s.motivo) == ("RECHAZADA", "Rechazada", "Rechazada al validar.")
    assert "motivo_rechazo" not in v and v["usuario"] == "valida"
    assert sorted(f.id_transaccion for f in FacturaAcumulada.query.all()) == ["111_928661614", "5596357-9_otra"]


def test_reabrir_solo_una_anulada(app, opera, validar):
    url = _pendiente(estado_contrasena="ANULADA")
    assert "Volver a generar" in opera.get(url).get_data(as_text=True)
    assert "volvió a revisión" in _accion(opera, url, "reabrir")
    assert _recargar()[0].estado_contrasena == "PENDIENTE"
    assert "Solo se puede volver a generar" in _accion(opera, url, "reabrir")


def test_registrar_tercero_desde_la_alerta(app, opera, validar):
    p = _propuesta()
    p["alertas"].append({"nivel": "revisar", "tipo": "tercero", "referencia": None,
                         "mensaje": "Factura de tercero (AEROLINEA SA)."})
    url = _pendiente(propuesta=p)
    assert "Registrar tercero" in opera.get(url).get_data(as_text=True)
    html = opera.post(f"{url}/tercero", data={"emisores": "AEROLINEA SA"}, follow_redirects=True).get_data(as_text=True)
    assert "registrado en Facturas de terceros" in html and "Proveedor en Facturas de terceros" in html
    t = db.session.get(ProveedorTercero, "5596357-9")
    assert t.motivo == "Registrado desde la solicitud #40 (factura de AEROLINEA SA)"


def test_vista_previa_es_un_pdf_con_los_datos_corregidos(app, opera, validar):
    url = _pendiente(validacion={"correcciones": {"lineas_quitadas": ["928661615"]}})
    r = opera.get(f"{url}/vista-previa.pdf")
    assert r.status_code == 200 and r.mimetype == "application/pdf"
    from pypdf import PdfReader
    texto = PdfReader(io.BytesIO(r.data)).pages[0].extract_text()
    assert "VISTA PREVIA" in texto and "A-928661614" in texto and "A-928661615" not in texto and "Q1,120.00" in texto


_APRENDER = {"departamentos": ["TIENDAS HOME OFFICE"], "gerentes": ["ANA LOPEZ - COMPRAS", "LUIS PAZ - VENTAS"]}


def test_aceptar_aprende_el_gerente_del_departamento(app, opera, validar):
    url = _pendiente(propuesta=_propuesta(aprender_departamento=_APRENDER))
    _accion(opera, url, "aceptar")
    assert [(d.departamento, d.gerente, d.origen, d.usuario) for d in DepartamentoGerente.query.all()] == [
        ("TIENDAS HOME OFFICE", "ANA LOPEZ - COMPRAS", "aprendido", "valida")]


def test_aceptar_no_cambia_un_departamento_ya_registrado(app, opera, validar):
    db.session.add(DepartamentoGerente(departamento="Tiendas Home Office", gerente="LUIS PAZ - VENTAS"))
    db.session.commit()
    _accion(opera, _pendiente(propuesta=_propuesta(aprender_departamento=_APRENDER)), "aceptar")
    assert [(d.departamento, d.gerente) for d in DepartamentoGerente.query.all()] == [("Tiendas Home Office",
                                                                                         "LUIS PAZ - VENTAS")]


def test_aceptar_sin_varios_gerentes_no_aprende(app, opera, validar):
    _accion(opera, _pendiente(), "aceptar")
    assert DepartamentoGerente.query.count() == 0


def test_alerta_de_condicion_que_se_crea_con_aceptar(app, opera, validar):
    p = _propuesta(condiciones_ocs=[["42017333", "8 días"]])
    html = opera.get(_pendiente(40, propuesta=p)).get_data(as_text=True)
    assert ("Condición de pago OC 42017333: 8 días: esta contraseña no se emite sola, se crea con Aceptar."
            in " ".join(html.split()))
    p30 = _propuesta(condiciones_ocs=[["42017333", "30 dias"]])
    assert "no se emite sola" not in opera.get(_pendiente(41, propuesta=p30)).get_data(as_text=True)
    generada = _pendiente(42, propuesta=p, estado_contrasena="GENERADA", validacion={"stod": {"contrasena": 1}})
    assert "no se emite sola" not in opera.get(generada).get_data(as_text=True)


def test_aviso_de_por_que_no_se_creo_sola(app, opera, validar):
    html = " ".join(opera.get(_pendiente(40, propuesta=_propuesta_cuenta_6())).get_data(as_text=True).split())
    assert "Información</span>No se crea sola: " + _MOTIVO_CUENTA_6 + " Se crea con Aceptar." in html
    generada = _pendiente(41, propuesta=_propuesta_cuenta_6(), estado_contrasena="GENERADA",
                          validacion={"stod": {"contrasena": 1}})
    assert "No se crea sola" not in opera.get(generada).get_data(as_text=True)


def test_rechazar_empleado_nuevo_rechaza_sus_pendientes(app, entrar_como, validar):
    c = entrar_como(_con_nivel("administra", "jefa_teso"))
    p = _propuesta(autorizador_codigo=None, autorizador_nombre="", realizado_por="TALLER - Pedro Perez")
    _pendiente(40, propuesta=p)
    _pendiente(41, propuesta=p, estado_contrasena="GENERADA")
    html = c.post(f"{INICIO}autorizadores/empleado/rechazar", data={"persona": "Pedro Perez", "registros": ["40", "41"]},
                  follow_redirects=True).get_data(as_text=True)
    assert "Se rechazaron 1 solicitud(es) de Pedro Perez: #40" in html and "Quedó en Excluidos" in html
    assert _recargar(40)[0].estado_contrasena == "RECHAZADA" and _recargar(41)[0].estado_contrasena == "GENERADA"
    assert [(p.persona, p.usuario) for p in PersonaExcluida.query.all()] == [("Pedro Perez", "jefa_teso")]
    # Rechazarla otra vez no la duplica
    c.post(f"{INICIO}autorizadores/empleado/rechazar", data={"persona": "pedro  PÉREZ", "registros": []})
    assert PersonaExcluida.query.count() == 1


def test_excluidos_se_ven_y_se_quitan(app, entrar_como, validar):
    c = entrar_como(_con_nivel("administra", "jefa_teso"))
    _pendiente(40, propuesta=_propuesta(autorizador_codigo=None, autorizador_nombre="", realizado_por="TALLER - Pedro Perez"))
    db.session.add(PersonaExcluida(persona="Pedro Perez", usuario="jefa_teso"))
    db.session.commit()
    assert "Pedro Perez" not in c.get(f"{INICIO}autorizadores?pestana=nuevos").get_data(as_text=True)
    html = c.get(f"{INICIO}autorizadores?pestana=excluidos").get_data(as_text=True)
    assert "Pedro Perez" in html and "jefa_teso" in html
    p = PersonaExcluida.query.one()
    html = c.post(f"{INICIO}autorizadores/excluidos/{p.id}/quitar", follow_redirects=True).get_data(as_text=True)
    assert "ya no está en Excluidos" in html and PersonaExcluida.query.count() == 0
    assert "Pedro Perez" in c.get(f"{INICIO}autorizadores?pestana=nuevos").get_data(as_text=True)


def test_quitar_excluido_es_solo_para_quien_administra(app, opera, validar):
    db.session.add(PersonaExcluida(persona="Pedro Perez"))
    db.session.commit()
    assert opera.post(f"{INICIO}autorizadores/excluidos/{PersonaExcluida.query.one().id}/quitar").status_code == 403
    assert PersonaExcluida.query.count() == 1


@pytest.mark.parametrize("realizado_por, excluida", [
    ("TALLER - Pedro Perez", "Pedro Perez"),
    ("ADMIN - Pedro Pérez - pperez @ejemplo .test", "Pedro Perez"),
    ("PEDRO PEREZ", "Pedro Perez"),
    ("TALLER - Pedro Perez Lopez", None),     # nombre parecido: no se excluye
    ("TALLER - Juan Perez", None),
])
def test_persona_excluida_compara_el_nombre_exacto(realizado_por, excluida):
    p = json.dumps({"encabezado": {"realizado_por": realizado_por}})
    assert reglas.persona_excluida(p, [], ["Pedro Perez"]) == excluida


def test_robot_rechaza_las_solicitudes_nuevas_de_excluidos(app):
    from app.modulos.contrasenas.robot import correo
    sin_gerente = dict(autorizador_codigo=None, autorizador_nombre="")
    _pendiente(40, propuesta=_propuesta(realizado_por="TALLER - Pedro Perez", **sin_gerente))
    _pendiente(41, propuesta=_propuesta(realizado_por="TALLER - Ana Ruiz", **sin_gerente))
    refs = [l["referencia"] for l in PENDIENTE["lineas"]]
    db.session.add_all([FacturaAcumulada(id_transaccion=f"5596357-9_{r}", nit_proveedor="5596357-9", numero_factura=r,
                                         monto_esperado=1, monto_pendiente=0, estado="COMPLETA") for r in refs])
    db.session.commit()
    solicitudes = [db.session.get(Solicitud, 40), db.session.get(Solicitud, 41)]
    assert correo._rechazar_excluidas(solicitudes) == []      # sin Excluidos no cambia nada
    db.session.add(PersonaExcluida(persona="Pedro Perez"))
    db.session.commit()
    assert correo._rechazar_excluidas(solicitudes) == [40]
    db.session.commit()
    s40, s41 = _recargar(40)[0], _recargar(41)[0]
    assert (s40.estado, s40.estado_contrasena) == ("Rechazada", "RECHAZADA") and "No es de Tesorería" in s40.motivo
    assert (s41.estado, s41.estado_contrasena) == ("Aceptada", "PENDIENTE")
    assert FacturaAcumulada.query.count() == 0   # sus facturas quedan libres para reenviarlas


# ================================================================ PDF con los formatos Crystal de STOD

from app.modulos.contrasenas import crystal  # noqa: E402


class CrystalFalso:
    def __init__(self, error=None):
        self.llamadas, self.error = [], error

    def pdf_contrasena(self, contrasena_id, id_empresa, salida):
        self.llamadas.append(("contrasena", contrasena_id, id_empresa, salida))
        if self.error:
            raise crystal.CrystalNoDisponible(self.error)
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_bytes(_pdf(f"Contraseña {contrasena_id}"))
        return salida

    def reporte_diario(self, moneda, desde, hasta, autorizador, id_empresa, usuario, salida):
        self.llamadas.append(("reporte", moneda, desde, hasta, autorizador, id_empresa, usuario))
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_bytes(_pdf("Reporte por gerente"))
        return salida


@pytest.fixture
def con_crystal(monkeypatch):
    generador = CrystalFalso()
    monkeypatch.setattr(views, "fuente_crystal", lambda: generador)
    return generador


def _carpeta_crystal(tmp_path):
    carpeta = tmp_path / "crystal"
    carpeta.mkdir()
    for nombre in (crystal.AYUDANTE_CONTRASENA, crystal.AYUDANTE_DIARIO, crystal.FORMATO_CONTRASENA,
                   *crystal.FORMATOS_DIARIO.values()):
        (carpeta / nombre).write_bytes(b"x")
    return carpeta


def _crystal_real(carpeta, formatos_stod=""):
    return crystal.CrystalStod(configuracion.ConfiguracionStod(servidor="128.1.200.70", base="STOD_SAPBONE",
                                                               usuario="robot", contrasena="secreta"),
                               configuracion.ConfiguracionCrystal(carpeta=str(carpeta), formatos_stod=formatos_stod))


def test_crystal_llama_al_ayudante_con_la_conexion_de_stod_de_pruebas(tmp_path, monkeypatch):
    carpeta, llamadas = _carpeta_crystal(tmp_path), []

    def ayudante(comando, entorno):
        llamadas.append((comando, entorno["STOD_CONN"]))
        open(comando[-1], "wb").write(_pdf("Contraseña"))
        return SimpleNamespace(returncode=0, stdout="", stderr="")
    monkeypatch.setattr(crystal, "_ejecutar_programa", ayudante)
    salida = _crystal_real(carpeta).pdf_contrasena(91300, 1, tmp_path / "tramite" / "Contrasena_STOD_VE-3343.pdf")
    assert salida.is_file() and not list((tmp_path / "tramite").glob("*.gen.pdf"))
    comando, conexion = llamadas[0]
    assert comando[:3] == [str(carpeta / crystal.AYUDANTE_CONTRASENA), "91300", "1"]
    assert comando[3] == str(carpeta / "CPRO_Contrasenas03.rpt")
    assert "Data Source=128.1.200.70;Initial Catalog=STOD_SAPBONE;" in conexion

    _crystal_real(carpeta).reporte_diario("$", date(2026, 12, 1), date(2026, 12, 2), 20, 3, "ROBOT_STOD",
                                          tmp_path / "reporte.pdf")
    assert llamadas[1][0][1:7] == ["USD", "2026-12-01", "2026-12-02", "20", "3", "ROBOT_STOD"]
    assert llamadas[1][0][7] == str(carpeta / "CPRO_Contrasenas022.rpt")


def test_si_el_ayudante_se_niega_se_muestra_su_motivo_y_no_queda_pdf(tmp_path, monkeypatch):
    monkeypatch.setattr(crystal, "_ejecutar_programa", lambda c, e: SimpleNamespace(
        returncode=3, stdout="", stderr="Bloqueado: no es la base de pruebas (SRV-PROD/STOD_SAPBONE)."))
    salida = tmp_path / "Contrasena_STOD_A-1.pdf"
    with pytest.raises(crystal.CrystalNoDisponible, match="no es la base de pruebas"):
        _crystal_real(_carpeta_crystal(tmp_path)).pdf_contrasena(1, 1, salida)
    assert not salida.exists() and not list(tmp_path.glob("*.gen.pdf"))


def test_sin_ayudante_o_sin_formato_avisa_sin_ejecutar_nada(tmp_path):
    carpeta = _carpeta_crystal(tmp_path)
    (carpeta / crystal.FORMATO_CONTRASENA).unlink()
    with pytest.raises(crystal.CrystalNoDisponible, match="CPRO_Contrasenas03.rpt"):
        _crystal_real(carpeta).pdf_contrasena(1, 1, tmp_path / "x.pdf")
    (carpeta / crystal.AYUDANTE_DIARIO).unlink()
    with pytest.raises(crystal.CrystalNoDisponible, match="GenerarReporteDiario.exe"):
        _crystal_real(carpeta).reporte_diario("Q", date(2026, 12, 1), date(2026, 12, 1), 0, 1, "R", tmp_path / "r.pdf")


def test_crystal_exige_su_carpeta_en_el_env(monkeypatch):
    with pytest.raises(configuracion.ConfiguracionIncompleta, match="CONTRASENAS_CRYSTAL_DIR"):
        configuracion.leer_crystal()
    monkeypatch.setenv("CONTRASENAS_CRYSTAL_DIR", r"C:\orbit\crystal")
    assert configuracion.leer_crystal().formatos_stod == ""


def test_el_formato_que_cambio_en_stod_se_copia_y_el_anterior_se_respalda(tmp_path):
    stod, local = tmp_path / "stod", tmp_path / "crystal" / "CPRO_Contrasenas03.rpt"
    stod.mkdir()
    local.parent.mkdir()
    local.write_bytes(b"viejo")
    (stod / local.name).write_bytes(b"formato nuevo")
    assert crystal.formato_vigente(local, str(stod)).read_bytes() == b"formato nuevo"
    assert [r.read_bytes() for r in (local.parent / "respaldos").iterdir()] == [b"viejo"]
    crystal.formato_vigente(local, str(stod))   # sin cambios: no se vuelve a copiar ni a respaldar
    assert len(list((local.parent / "respaldos").iterdir())) == 1
    assert crystal.formato_vigente(local, str(tmp_path / "no-responde")).read_bytes() == b"formato nuevo"


def _pdf_como_crystal(*montos: str) -> bytes:
    """Hojas que ubican el texto con Tm, como las exporta Crystal (fpdf usa Td)."""
    from pypdf import PageObject, PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
    escritor = PdfWriter()
    for monto in montos:
        hoja = PageObject.create_blank_page(width=612, height=792)
        flujo = DecodedStreamObject()
        flujo.set_data(f"BT /F1 9 Tf 1 0 0 1 300 100 Tm (Monto Total Contrase\\361a : {monto}) Tj ET".encode("latin-1"))
        hoja[NameObject("/Contents")] = escritor._add_object(flujo)
        hoja[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({
            NameObject("/F1"): DictionaryObject({
                NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica-Bold"),
                NameObject("/Encoding"): NameObject("/WinAnsiEncoding")})})})
        escritor.add_page(hoja)
    salida = io.BytesIO()
    escritor.write(salida)
    return salida.getvalue()


def test_las_hojas_intermedias_dicen_sub_total(tmp_path):
    from pypdf import PdfReader
    ruta = tmp_path / "c.pdf"
    ruta.write_bytes(_pdf_como_crystal("1,120.00", "1,620.00"))
    crystal.subtotal_en_hojas_intermedias(ruta)
    hojas = [p.extract_text() for p in PdfReader(str(ruta)).pages]
    assert "Sub-Total" in hojas[0] and "Sub-Total" not in hojas[1]


def test_aceptar_con_grabacion_genera_el_pdf_oficial_en_la_carpeta(app, opera, validar, con_crystal, tmp_path):
    validar.grabar = True
    url = _pendiente()
    s = db.session.get(Solicitud, 40)
    s.carpeta = str(tmp_path)
    db.session.commit()
    html = _accion(opera, url, "aceptar")
    assert "generada en STOD de pruebas" in html and "no se pudo generar su PDF" not in html
    assert con_crystal.llamadas == [("contrasena", 91300, 1, tmp_path / "Contrasena_STOD_VE-3343.pdf")]
    assert (tmp_path / "Contrasena_STOD_VE-3343.pdf").is_file()
    assert "Contraseña oficial" in opera.get(url).get_data(as_text=True)


def test_enviar_al_proveedor_busca_el_correo_en_stod_al_pulsar(app, opera, validar, con_crystal, tmp_path, monkeypatch):
    monkeypatch.setenv("CONTRASENAS_NOTIFICACIONES_MODO", "log")
    monkeypatch.delenv("CONTRASENAS_ENVIAR_CONTRASENA_PROVEEDOR", raising=False)
    validar.grabar = True
    url = _pendiente()
    db.session.get(Solicitud, 40).carpeta = str(tmp_path)
    db.session.commit()
    _accion(opera, url, "aceptar")
    correos = []
    validar.stod.datos_correo_proveedor = lambda *a: {"nombre": "PROVEEDOR", "correos": list(correos)}
    validar.stod.correo_usuario_stod = lambda usuario: None
    assert "Enviar al proveedor" in opera.get(url).get_data(as_text=True)
    html = opera.post(f"{url}/enviar-proveedor", follow_redirects=True).get_data(as_text=True)
    # Sin correo en STOD va a quien mandó el correo (Tesorería, 17/12/2026)
    assert "Solo log: no se envió" in html and "va a quien mandó el correo (ventas@proveedor.test)" in html
    correos.append("pagos@proveedor.test")      # se registró en STOD: el botón lo vuelve a buscar
    html = opera.post(f"{url}/enviar-proveedor", follow_redirects=True).get_data(as_text=True)
    assert "Solo log: no se envió" in html
    envios = _recargar(40)[1]["envios_proveedor"]
    assert [e["para"][:1] for e in envios] == [["ventas@proveedor.test"], ["pagos@proveedor.test"]]
    assert [e["destino"] for e in envios] == ["remitente", "stod"]
    assert envios[-1]["origen"] == "manual:valida" and list(tmp_path.glob("Correo_Contrasena_STOD_*.eml"))


def test_enviar_al_proveedor_solo_con_la_contrasena_grabada(app, opera, validar):
    url = _pendiente()
    assert "Solo se puede enviar" in opera.post(f"{url}/enviar-proveedor", follow_redirects=True).get_data(as_text=True)


def test_quien_supervisa_no_envia_al_proveedor(app, entrar_como, validar):
    c = entrar_como(_con_nivel("supervisa", "mira"))
    url = _pendiente(estado_contrasena="GENERADA", validacion={"stod": {"contrasena": 1, "serie": "A", "numero": 1}})
    assert "al proveedor</button>" not in c.get(url).get_data(as_text=True)
    assert c.post(f"{url}/enviar-proveedor").status_code == 403


def test_si_crystal_falla_la_contrasena_queda_generada_con_aviso(app, opera, validar, con_crystal):
    validar.grabar, con_crystal.error = True, "Falta el runtime de Crystal."
    html = _accion(opera, _pendiente(), "aceptar")
    assert "quedó grabada, pero no se pudo generar su PDF: Falta el runtime de Crystal." in html
    assert _recargar()[0].estado_contrasena == "GENERADA"


def test_la_contrasena_oficial_usa_la_que_ya_esta_y_solo_si_esta_grabada(tramite, tesoreria, con_crystal):
    r = tesoreria.get(f"{DOCS}/contrasena.pdf")
    assert r.status_code == 200 and r.data.startswith(b"%PDF") and con_crystal.llamadas == []
    _detallada(ident=22, estado_contrasena="VALIDADA")
    assert tesoreria.get("/m/contrasenas/solicitudes/22/contrasena.pdf").status_code == 404


def test_documentos_genera_la_contrasena_oficial_que_falta(tramite, tesoreria, con_crystal):
    (tramite / "Contrasena_STOD_A-87927.pdf").unlink()
    s = db.session.get(Solicitud, 20)
    v = json.loads(s.validacion)
    v["propuesta_validada"] = {"encabezado": {"id_empresa": 3}}
    s.validacion = json.dumps(v)
    db.session.commit()
    html = tesoreria.get(f"{DOCS}/documentos").get_data(as_text=True)
    assert con_crystal.llamadas == [("contrasena", 91234, 3, tramite / "Contrasena_STOD_A-87927.pdf")]
    assert "Contrasena_STOD_A-87927.pdf" in html and "no se pudo generar" not in html.lower()


def test_documentos_avisa_si_crystal_no_esta_configurado(tramite, tesoreria):
    (tramite / "Contrasena_STOD_A-87927.pdf").unlink()
    html = tesoreria.get(f"{DOCS}/documentos").get_data(as_text=True)
    assert "No se pudo generar el PDF de la contraseña: Faltan variables en .env" in html


def test_reporte_por_gerente_en_pdf_con_el_formato_de_stod(app, tesoreria, con_crystal):
    r = tesoreria.get(f"{REPORTE}/reporte.pdf?moneda=USD&empresa=3&desde=2026-12-02&hasta=2026-12-01&autorizador=20")
    assert r.status_code == 200 and r.mimetype == "application/pdf"
    assert con_crystal.llamadas == [("reporte", "$", date(2026, 12, 1), date(2026, 12, 2), 20, 3, "ROBOT_STOD")]
    assert "contrasenas.reporte.pdf" in {e["evento"] for e in _eventos(app)}


def test_cambiar_autorizador_vuelve_a_generar_el_pdf_oficial(app, administra, stod_acciones, con_crystal, tmp_path):
    (tmp_path / "Contrasena_STOD_A-87927.pdf").write_bytes(_pdf("con el gerente anterior"))
    _detallada(ident=8, carpeta=str(tmp_path), validacion=json.dumps(
        dict(VALIDACION_COMPLETA, propuesta_validada={"encabezado": {"id_empresa": 1}})))
    administra.post(CAMBIAR, data={"serie": "A", "numero": "87927", "contrasena_id": "91234", "autorizador": "20"})
    assert [l[:2] for l in con_crystal.llamadas] == [("contrasena", 91234)]


# ---------------------------------------------------------------- paquete del gerente

from app.modulos.contrasenas import paquete_gerente  # noqa: E402

PAQUETE_GERENTE = "/m/contrasenas/paquete-gerente"
RANGO = "gerente=20&desde=2026-12-01&hasta=2026-12-01"


def _fila_vigente(contrasena, numero, autorizador=20, nombre="LUIS PAZ - VENTAS"):
    return {"Contrasena": contrasena, "Estado": "P", "Fecha": datetime(2026, 12, 1, 10), "IdEmpresa": 1, "Moneda": "Q",
            "Serie": "A", "Numero": numero, "Autorizador": autorizador, "AutorizadorNombre": nombre}


@pytest.fixture
def gerente_con_dos(app, tmp_path, monkeypatch):
    """Dos contraseñas generadas del gerente 20 (A-2 llegó antes que A-1) y una del gerente 15, cada una con su
    carpeta: contraseña oficial, factura y OC."""
    for ident, contrasena, numero in ((30, 501, 2), (31, 502, 1), (32, 503, 3)):
        carpeta = tmp_path / str(ident)
        carpeta.mkdir()
        (carpeta / f"Contrasena_STOD_A-{numero}.pdf").write_bytes(_pdf(f"Contraseña A-{numero}"))
        (carpeta / f"FAC-{ident}.pdf").write_bytes(_pdf(f"FACTURA {ident}"))
        (carpeta / "OC-42017333.pdf").write_bytes(_pdf("Orden de compra numero 42017333"))
        validacion = {"stod": {"contrasena": contrasena, "serie": "A", "numero": numero},
                      "propuesta_validada": {"encabezado": {"id_empresa": 1, "proveedor_nombre": f"PROVEEDOR {ident}"}}}
        _detallada(ident=ident, carpeta=str(carpeta), validacion=json.dumps(validacion), ordenes_compra="42017333",
                   recibido=datetime(2026, 12, 1, 15, ident - 30))
    stod = StodSimulado(contrasenas={501: _fila_vigente(501, 2), 502: _fila_vigente(502, 1),
                                     503: _fila_vigente(503, 3, 15, "ANA LOPEZ - COMPRAS")})
    generador = CrystalFalso()
    monkeypatch.setattr(views, "fuente_stod", lambda: stod)
    monkeypatch.setattr(views, "fuente_crystal", lambda: generador)
    monkeypatch.setattr(paquete_gerente, "_guardados", {})
    return generador


def test_paquete_del_gerente_trae_su_reporte_y_sus_contrasenas_en_orden(gerente_con_dos, tesoreria):
    html = tesoreria.get(f"{PAQUETE_GERENTE}?{RANGO}").get_data(as_text=True)
    assert gerente_con_dos.llamadas == [("reporte", "Q", date(2026, 12, 1), date(2026, 12, 1), 20, 1, "ROBOT_STOD")]
    grupos = re.findall(r'<h4 class="mt-3 mb-2">([^<]+)</h4>', html)
    assert grupos == ["Reporte por gerente autorizador", "Contraseña A-1 · PROVEEDOR 31", "Contraseña A-2 · PROVEEDOR 30"]
    assert "LUIS PAZ - VENTAS" in html and "A-3" not in html
    assert "7 hojas" in html   # reporte + (contraseña, factura, OC) por cada una


def test_paquete_del_gerente_imprime_las_hojas_elegidas_sin_volver_a_correr_crystal(gerente_con_dos, tesoreria):
    from pypdf import PdfReader
    tesoreria.get(f"{PAQUETE_GERENTE}?{RANGO}")
    r = tesoreria.get(f"{PAQUETE_GERENTE}.pdf?{RANGO}&paginas=1,3")
    assert r.status_code == 200 and len(PdfReader(io.BytesIO(r.data)).pages) == 2
    assert tesoreria.get(f"{PAQUETE_GERENTE}/2.png?{RANGO}").mimetype == "image/png"
    assert tesoreria.get(f"{PAQUETE_GERENTE}/99.png?{RANGO}").status_code == 404
    assert len(gerente_con_dos.llamadas) == 1


def test_paquete_del_gerente_sin_contrasenas_o_sin_gerente_avisa(gerente_con_dos, tesoreria):
    html = tesoreria.get(f"{PAQUETE_GERENTE}?gerente=99&desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)
    assert "no tiene contraseñas generadas" in html
    assert "Elija un gerente autorizador" in tesoreria.get(PAQUETE_GERENTE).get_data(as_text=True)
    assert tesoreria.get(f"{PAQUETE_GERENTE}.pdf?gerente=99").status_code == 404


def test_paquete_del_gerente_avisa_si_crystal_falla(gerente_con_dos, tesoreria, monkeypatch):
    def falla(*_a, **_k):
        raise crystal.CrystalNoDisponible("Falta el runtime de Crystal.")
    monkeypatch.setattr(gerente_con_dos, "reporte_diario", falla)
    html = tesoreria.get(f"{PAQUETE_GERENTE}?{RANGO}").get_data(as_text=True)
    assert "No se pudo generar el Reporte por gerente autorizador: Falta el runtime de Crystal." in html


def test_la_lista_ofrece_el_paquete_al_filtrar_un_gerente(gerente_con_dos, tesoreria):
    html = tesoreria.get(f"{INICIO}?{RANGO}").get_data(as_text=True)
    assert "Paquete del gerente" in html and "paquete-gerente?gerente=20" in html
    assert "Paquete del gerente" not in tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01").get_data(as_text=True)

# ================================================================ misma experiencia que el prototipo (spec 006)

def test_ventana_de_archivos_de_la_lista(tramite, tesoreria, app):
    datos = tesoreria.get(f"{DOCS}/archivos.json").get_json()
    nombres = [a["nombre"] for a in datos["archivos"]]
    assert "OC-42017333.pdf" in nombres and "logo.png" not in nombres and "_paginas_oc.json" not in nombres
    assert datos["archivos"][0]["url"].startswith(f"{DOCS}/archivos/")
    _detallada(ident=21, carpeta=r"\servidor\no-existe\x")
    falla = tesoreria.get("/m/contrasenas/solicitudes/21/archivos.json").get_json()
    assert falla == {"error": "No se encontraron los archivos de esta solicitud.", "archivos": []}


def test_hojas_del_selector_compaginadas_y_sin_compaginar(tramite, tesoreria):
    datos = tesoreria.get(f"{DOCS}/paquete.json").get_json()
    assert [h["tipo"] for h in datos["hojas"]] == ["Contraseña", "Factura", "Orden de compra", "Factura", "Orden de compra"]
    primera = datos["hojas"][1]
    assert primera == {"n": 2, "tipo": "Factura", "documento": "FAC-928661614.pdf", "pagina": 1, "de": 1,
                       "oc": "42017333", "grupo": None, "clave": "FAC-928661614.pdf#0",
                       "miniatura": f"{DOCS}/paquete/2.png?compaginar=1"}
    assert datos["pdf"] == f"{DOCS}/paquete.pdf?compaginar=1"
    sin = tesoreria.get(f"{DOCS}/paquete.json?compaginar=0").get_json()
    assert [h["documento"] for h in sin["hojas"]][1:3] == ["FAC-555.pdf", "FAC-928661614.pdf"]
    assert sin["hojas"][1]["oc"] is None and sin["pdf"].endswith("compaginar=0")


def test_solo_los_pdf_del_modulo_se_muestran_dentro_de_sus_paginas(tramite, tesoreria):
    for url in (f"{DOCS}/archivos/OC-42017333.pdf", f"{DOCS}/paquete.pdf"):
        r = tesoreria.get(url)
        assert r.headers["X-Frame-Options"] == "SAMEORIGIN" and "frame-ancestors 'self'" in r.headers["Content-Security-Policy"]
    r = tesoreria.get(DOCS)
    assert r.headers["X-Frame-Options"] == "DENY" and "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]


def test_hojas_del_paquete_del_gerente_para_el_selector(gerente_con_dos, tesoreria):
    datos = tesoreria.get(f"{PAQUETE_GERENTE}.json?{RANGO}").get_json()
    assert datos["gerente"] == "LUIS PAZ - VENTAS" and len(datos["hojas"]) == 7
    assert list(dict.fromkeys(h["grupo"] for h in datos["hojas"])) == [
        "Reporte por gerente autorizador", "Contraseña A-1 · PROVEEDOR 31", "Contraseña A-2 · PROVEEDOR 30"]
    assert datos["hojas"][0]["miniatura"].startswith(f"{PAQUETE_GERENTE}/1.png?")
    assert datos["pdf"].startswith(f"{PAQUETE_GERENTE}.pdf?")
    sin = tesoreria.get(f"{PAQUETE_GERENTE}.json?gerente=99&desde=2026-12-01&hasta=2026-12-01").get_json()
    assert sin["hojas"] == [] and "no tiene contraseñas generadas" in sin["error"]

def test_la_lista_tiene_la_navegacion_del_prototipo(tramite, tesoreria, stod_vista):
    _detallada(ident=22, estado="Rechazada", estado_contrasena=None, propuesta=None, validacion=None,
               motivo="Faltan documentos base: Orden de Compra", ordenes_compra="42017399", facturas="F-9",
               recibido=datetime(2026, 12, 1, 16, 0))
    html = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&estado=").get_data(as_text=True)
    # Toda la fila abre el detalle con la pantalla de espera; la generada se distingue
    assert re.search(r'<tr data-fila-enlace="/m/contrasenas/solicitudes/20\?volver=[^"]*" tabindex="0"', html)
    assert 'data-cargando-pagina="Cargando el registro…"' in html and 'class="fila-generada"' in html
    # Docs: ojo, imprimir todo y elegir páginas en la aceptada; en la rechazada, qué mandó y por qué
    assert f'data-ver-archivos="{DOCS}/archivos.json"' in html
    assert f'data-imprimir-todo="{DOCS}/paquete.pdf"' in html
    assert f'data-selector-hojas="{DOCS}/paquete.json"' in html and f'href="{DOCS}/documentos?volver=' in html
    assert 'data-motivo="Faltan documentos base: Orden de Compra"' in html and 'data-oc="42017399"' in html
    # Estado y gerente se aplican al elegirlos; el total cuenta correos y contraseñas del rango
    assert re.search(r'<select class="form-select" name="estado" id="f-estado" data-enviar-al-cambiar>', html)
    assert "2 correos" in html and "(2 contraseñas) de hoy" in html   # hoy, en estas pruebas, es el 01/12/2026
    assert 'data-refrescar="tabla"' in html and 'id="ventana-selector"' in html
    con_estado = tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&estado=Rechazada").get_data(as_text=True)
    assert 'href="/m/contrasenas/?estado=Rechazada" class="btn btn-link">Hoy</a>' in con_estado


def test_la_actualizacion_automatica_no_se_anota_como_consulta(app, tesoreria, stod_vista):
    tesoreria.get(INICIO, headers={"X-Contrasenas-Refresco": "1"})
    assert not any(e["evento"] == "contrasenas.lista.consultada" for e in _eventos(app))
    tesoreria.get(INICIO)
    assert any(e["evento"] == "contrasenas.lista.consultada" for e in _eventos(app))


def test_con_un_gerente_la_lista_ofrece_su_reporte_y_su_paquete(gerente_con_dos, tesoreria):
    html = tesoreria.get(f"{INICIO}?{RANGO}").get_data(as_text=True)
    assert ("/m/contrasenas/reporte-gerentes/reporte.pdf?autorizador=20&amp;empresa=1&amp;moneda=Q"
            "&amp;desde=2026-12-01&amp;hasta=2026-12-01") in html
    assert f'data-selector-hojas="{PAQUETE_GERENTE}.json?{RANGO.replace("&", "&amp;")}" data-gerente' in html
    assert "Imprimir paquete del gerente (2)" in html


def test_el_detalle_muestra_los_documentos_junto_a_los_datos(tramite, tesoreria):
    html = tesoreria.get(DOCS).get_data(as_text=True)
    assert re.search(r'<iframe class="visor-documento" id="visor-documento"[^>]*\s+src="'
                     + re.escape(f"{DOCS}/archivos/Contrasena_STOD_A-87927.pdf#navpanes=0&amp;view=FitH") + '"', html)
    assert f'<option value="{DOCS}/archivos/OC-42017333.pdf#navpanes=0&amp;view=FitH">OC-42017333.pdf</option>' in html
    assert f'data-src="{DOCS}/contrasena.pdf"' in html and "Ver contraseña" in html
    assert f'data-selector-hojas="{DOCS}/paquete.json"' in html and f'data-imprimir-todo="{DOCS}/paquete.pdf"' in html
    sin_carpeta = tesoreria.get(_detallada(ident=23)).get_data(as_text=True)
    assert "visor-documento" not in sin_carpeta.split("</style>")[-1].split('id="ventana-archivos"')[0].replace(
        "contrasenas.css", "") and "Imprimir todo" not in sin_carpeta


# ---------------------------------------------------------------- número correlativo de aceptadas y rechazadas
# Tesorería, 16/12/2026: el panel numera a la izquierda las aceptadas y las rechazadas, cada una con su lista desde el 1.

REVISION_SIN_NUMEROS = "d8f1b3c5a702"
INDICES_NUMEROS = {f"UQ_{TABLA}_numero_aceptada", f"UQ_{TABLA}_numero_rechazada"}


def _fila_sin_numero(conexion, ident, estado, hora, numero_aceptada=None):
    conexion.execute(text(f'INSERT INTO "{TABLA}" (id, msg_id, sender, subject, date_received, status, numero_aceptada) '
                          "VALUES (:i, :m, 'p@x.test', 'Trámite', :f, :e, :n)"),
                     {"i": ident, "m": f"M{ident}", "f": datetime(2026, 12, 16, hora), "e": estado, "n": numero_aceptada})


def _numeros():
    with db.engine.connect() as conexion:
        return {i: (a, r) for i, a, r in conexion.execute(
            text(f'SELECT id, numero_aceptada, numero_rechazada FROM "{TABLA}"'))}


def test_la_migracion_numera_por_llegada_y_respeta_las_columnas_ya_agregadas(app_vacia):
    # En AUTOMATE_CANELLA las dos columnas se agregaron a mano (16/12/2026, 21:23), antes que esta migración
    upgrade(revision=REVISION_SIN_NUMEROS)
    with db.engine.begin() as conexion:
        conexion.execute(text(f'ALTER TABLE "{TABLA}" ADD numero_aceptada INTEGER'))
        conexion.execute(text(f'ALTER TABLE "{TABLA}" ADD numero_rechazada INTEGER'))
        for ident, estado, hora in [(3, "Aceptada", 12), (1, "Aceptada", 10), (2, "Rechazada", 11), (4, "Rechazada", 13)]:
            _fila_sin_numero(conexion, ident, estado, hora)
    upgrade()
    assert _numeros() == {1: (1, None), 3: (2, None), 2: (None, 1), 4: (None, 2)}
    assert INDICES_NUMEROS <= {i["name"] for i in inspect(db.engine).get_indexes(TABLA)}


def test_la_migracion_no_cambia_un_numero_ya_dado(app_vacia):
    upgrade(revision=REVISION_SIN_NUMEROS)
    with db.engine.begin() as conexion:
        conexion.execute(text(f'ALTER TABLE "{TABLA}" ADD numero_aceptada INTEGER'))
        conexion.execute(text(f'ALTER TABLE "{TABLA}" ADD numero_rechazada INTEGER'))
        _fila_sin_numero(conexion, 1, "Aceptada", 10)
        _fila_sin_numero(conexion, 2, "Aceptada", 11, numero_aceptada=1)
    upgrade()
    assert _numeros() == {2: (1, None), 1: (2, None)}


def test_deshacer_la_migracion_de_numeros_no_los_borra(app_vacia):
    upgrade()
    with db.engine.begin() as conexion:
        _fila_sin_numero(conexion, 1, "Aceptada", 10, numero_aceptada=1)
    downgrade(revision=REVISION_SIN_NUMEROS)
    assert _numeros() == {1: (1, None)}
    assert not INDICES_NUMEROS & {i["name"] for i in inspect(db.engine).get_indexes(TABLA)}


REVISION_SIN_DIA = "d1ccf4cf63f6"


def _dias():
    with db.engine.connect() as conexion:
        return {i: d for i, d in conexion.execute(text(f'SELECT id, dia_trabajo FROM "{TABLA}"'))}


def test_la_migracion_da_a_cada_solicitud_su_dia_de_llegada_en_guatemala(app_vacia):
    upgrade(revision=REVISION_SIN_DIA)
    with db.engine.begin() as conexion:
        _fila_sin_numero(conexion, 1, "Aceptada", 10)   # 04:00 del 16/12 en Guatemala
        _fila_sin_numero(conexion, 2, "Aceptada", 5)    # 23:00 del 15/12 en Guatemala
    upgrade()
    assert _dias() == {1: "2026-12-16", 2: "2026-12-15"}


def test_la_migracion_respeta_la_columna_ya_agregada_y_los_dias_que_tenga(app_vacia):
    upgrade(revision=REVISION_SIN_DIA)
    with db.engine.begin() as conexion:
        conexion.execute(text(f'ALTER TABLE "{TABLA}" ADD dia_trabajo DATE'))
        _fila_sin_numero(conexion, 1, "Aceptada", 10)
        _fila_sin_numero(conexion, 2, "Aceptada", 11)
        conexion.execute(text(f"UPDATE \"{TABLA}\" SET dia_trabajo = '2026-12-17' WHERE id = 2"))
    upgrade()
    assert _dias() == {1: "2026-12-16", 2: "2026-12-17"}


def test_deshacer_la_migracion_del_dia_no_lo_borra(app_vacia):
    upgrade()
    with db.engine.begin() as conexion:
        _fila_sin_numero(conexion, 1, "Aceptada", 10)
    downgrade(revision=REVISION_SIN_DIA)
    assert "dia_trabajo" in {c["name"] for c in inspect(db.engine).get_columns(TABLA)}


REVISION_SIN_IMPRESO = "3ae955fca8c3"


def test_la_migracion_de_impreso_respeta_las_columnas_ya_agregadas_y_no_las_borra(app_vacia):
    upgrade(revision=REVISION_SIN_IMPRESO)
    with db.engine.begin() as conexion:
        conexion.execute(text(f'ALTER TABLE "{TABLA}" ADD impreso_en DATETIME'))
        _fila_sin_numero(conexion, 1, "Aceptada", 10)
        conexion.execute(text(f"UPDATE \"{TABLA}\" SET impreso_en = '2026-12-17 09:10:00' WHERE id = 1"))
    upgrade()
    assert {"impreso_en", "impreso_por"} <= {c["name"] for c in inspect(db.engine).get_columns(TABLA)}
    downgrade(revision=REVISION_SIN_IMPRESO)
    with db.engine.connect() as conexion:
        assert conexion.execute(text(f'SELECT impreso_en, impreso_por FROM "{TABLA}"')).one() == (
            "2026-12-17 09:10:00", None)


def test_la_migracion_del_paquete_impreso_agrega_la_columna_y_no_la_borra(app_vacia):
    upgrade(revision="9e777c0d09a2")
    with db.engine.begin() as conexion:
        _fila_sin_numero(conexion, 1, "Aceptada", 10)
    upgrade()
    assert "paquete_impreso_en" in {c["name"] for c in inspect(db.engine).get_columns(TABLA)}
    downgrade(revision="9e777c0d09a2")
    assert "paquete_impreso_en" in {c["name"] for c in inspect(db.engine).get_columns(TABLA)}


def _nueva(ident, estado):
    s = Solicitud(id=ident, msg_id=f"N{ident}", remitente="p@x.test", asunto="Trámite",
                  recibido=datetime(2026, 12, 16, 10, ident), estado=estado)
    db.session.add(s)
    return s


def test_cada_estado_lleva_su_propia_lista_de_numeros(app):
    nuevas = [_nueva(i, e) for i, e in enumerate(["Aceptada", "Rechazada", "Aceptada", "Aceptada", "Rechazada"], 1)]
    for s in nuevas:
        s.numerar()
    db.session.commit()
    assert [(s.numero_aceptada, s.numero_rechazada) for s in nuevas] == [(1, None), (None, 1), (2, None), (3, None),
                                                                        (None, 2)]
    assert [s.correlativo for s in nuevas] == [1, 1, 2, 3, 2]
    nuevas[0].numerar()
    assert nuevas[0].numero_aceptada == 1


def test_la_base_no_deja_repetir_un_numero(app):
    from sqlalchemy.exc import IntegrityError
    a, b = _nueva(1, "Aceptada"), _nueva(2, "Aceptada")
    a.numero_aceptada = b.numero_aceptada = 1
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_las_pendientes_se_numeran_por_orden_de_llegada(app):
    for ident, estado in [(3, "Aceptada"), (1, "Aceptada"), (2, "Rechazada")]:
        _nueva(ident, estado)
    db.session.commit()
    assert Solicitud.numerar_pendientes() == 3
    db.session.commit()
    numeros = {s.id: (s.numero_aceptada, s.numero_rechazada) for s in Solicitud.query.all()}
    assert numeros == {1: (1, None), 3: (2, None), 2: (None, 1)}
    assert Solicitud.numerar_pendientes() == 0


def test_en_sql_server_la_numeracion_se_aparta_hasta_confirmar(app, monkeypatch):
    # Quien numera al mismo tiempo (el robot y quien rechaza en el panel) espera a que el otro confirme
    from app.modulos.contrasenas import models
    sentencias, modo = [], ["Exclusive"]
    monkeypatch.setattr(db.session, "get_bind", lambda *a, **k: SimpleNamespace(dialect=SimpleNamespace(name="mssql")))
    monkeypatch.setattr(db.session, "execute", lambda sql, parametros=None: sentencias.append(str(sql))
                        or SimpleNamespace(scalar=lambda: modo[0]))
    models.apartar_la_numeracion()
    assert "sp_getapplock" in sentencias[0] and "@LockOwner = 'Transaction'" in sentencias[0]
    modo[0] = "NoLock"
    with pytest.raises(models.NumeracionOcupada):
        models.apartar_la_numeracion()


def test_rechazar_en_el_panel_conserva_su_numero_y_toma_el_siguiente_de_rechazadas(app, opera, validar):
    rechazada = _nueva(30, "Rechazada")
    rechazada.numero_rechazada = 4
    url = _pendiente(40)
    db.session.get(Solicitud, 40).numerar()
    db.session.commit()
    _accion(opera, url, "rechazar")
    s, _ = _recargar(40)
    assert (s.estado, s.numero_aceptada, s.numero_rechazada, s.correlativo) == ("Rechazada", 1, 5, 5)


def test_la_lista_muestra_el_numero_a_la_izquierda(app, tesoreria, stod_vista):
    _guardar(1, hora=15), _guardar(2, hora=16, estado="Rechazada"), _guardar(3, hora=17)
    db.session.get(Solicitud, 1).numero_aceptada = 7
    db.session.get(Solicitud, 2).numero_rechazada = 3
    db.session.commit()
    html = " ".join(tesoreria.get(f"{INICIO}?desde=2026-12-01&hasta=2026-12-01&estado=").get_data(as_text=True).split())
    assert "<thead><tr><th>N.º</th><th>Fecha y hora</th>" in html
    assert re.findall(r'<td class="celda-correlativo[^"]*">([^<]*)</td>', html) == ["—", "3", "7"]
