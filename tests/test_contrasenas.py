"""Módulo Contraseñas de pago: consulta de solicitudes (specs/001-contrasenas-consulta).

Nunca se conectan a STOD, a la base compartida ni a la carpeta de red: SQLite temporal y STOD simulado.
"""
from datetime import datetime

import pytest
from flask_migrate import downgrade, upgrade
from sqlalchemy import inspect, text

from app.extensions import db
from app.modulos.contrasenas.models import Solicitud

from .conftest import crear_usuario
from .test_migraciones import app_vacia  # noqa: F401  (hub sin tablas: las crean las migraciones)

INICIO = "/m/contrasenas/"
TABLA = "CONTRASENAS_SOLICITUDES"
REVISION_ANTERIOR = "c2e8b5a41f07"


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
    upgrade()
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
