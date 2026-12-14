"""Limpieza del panel el día del pase (docs/PASE_PRODUCCION_CONTRASENAS.md §5): revisar, respaldar y limpiar.
BD temporal (SQLite); nunca la base real."""
import json
from datetime import datetime
from decimal import Decimal

import pytest

from app.modulos.contrasenas import pase
from app.modulos.contrasenas.models import (AnulacionContrasena, Autorizador, CambioAutorizador, CorreoProcesado,
                                            FacturaAcumulada, Solicitud)


@pytest.fixture
def datos(bd):
    ahora = datetime(2026, 12, 13, 10, 0)
    bd.session.add_all([
        Solicitud(msg_id="ID-1", remitente="a@p.com", asunto="OC 1", recibido=ahora, estado="Aceptada",
                  estado_contrasena="PENDIENTE"),
        Solicitud(msg_id="ID-2", remitente="b@p.com", asunto="OC 2", recibido=ahora, estado="Rechazada"),
        FacturaAcumulada(id_transaccion="1_F1", nit_proveedor="1", numero_factura="F1", monto_esperado=Decimal("100.00"),
                         monto_pendiente=Decimal("0.00"), estado="COMPLETO"),
        AnulacionContrasena(contrasena="A-1", id_contrasena=1, motivo="prueba"),
        CambioAutorizador(contrasena="A-2", id_contrasena=2, autorizador_nuevo="JUAN"),
        CorreoProcesado(msg_id="ID-1"), CorreoProcesado(msg_id="ID-2"),
        Autorizador(persona="Ursula Morales", gerente="JUAN PEREZ - COMPRAS"),
    ])
    bd.session.commit()
    return bd


def test_revisar_no_cambia_nada(datos):
    r = pase.revisar()
    assert r["se_borran"] == {"CONTRASENAS_SOLICITUDES": 2, "CONTRASENAS_FACTURAS_BACKLOG": 1,
                              "CONTRASENAS_ANULACIONES": 1, "CONTRASENAS_CAMBIOS_AUTORIZADOR": 1}
    assert r["se_conservan"]["CONTRASENAS_CORREOS_PROCESADOS"] == 2
    assert r["se_conservan"]["CONTRASENAS_MAPEO_AUTORIZADOR"] == 1
    assert Solicitud.query.count() == 2


def test_respaldar_guarda_todas_las_filas(datos, tmp_path):
    ruta = pase.respaldar(tmp_path)
    r = json.loads(ruta.read_text(encoding="utf-8"))
    assert r["conteo"]["CONTRASENAS_SOLICITUDES"] == 2
    assert [f["msg_id"] for f in r["tablas"]["CONTRASENAS_SOLICITUDES"]] == ["ID-1", "ID-2"]
    assert r["tablas"]["CONTRASENAS_FACTURAS_BACKLOG"][0]["monto_esperado"] == "100.00"
    assert "CONTRASENAS_CORREOS_PROCESADOS" not in r["tablas"]
    assert Solicitud.query.count() == 2


def test_limpiar_borra_lo_operativo_y_conserva_correos_y_configuracion(datos, tmp_path):
    ruta = pase.respaldar(tmp_path)
    borrados = pase.limpiar(ruta, "sale a produccion")
    assert borrados == {"CONTRASENAS_SOLICITUDES": 2, "CONTRASENAS_FACTURAS_BACKLOG": 1,
                        "CONTRASENAS_ANULACIONES": 1, "CONTRASENAS_CAMBIOS_AUTORIZADOR": 1}
    assert Solicitud.query.count() == FacturaAcumulada.query.count() == 0
    assert AnulacionContrasena.query.count() == CambioAutorizador.query.count() == 0
    assert CorreoProcesado.query.count() == 2 and Autorizador.query.count() == 1


@pytest.mark.parametrize("frase", ["", "si", "SALE A PRODUCCIÓN DE UNA"])
def test_sin_la_frase_no_borra(datos, tmp_path, frase):
    ruta = pase.respaldar(tmp_path)
    with pytest.raises(pase.PaseNoPermitido, match="confirmación"):
        pase.limpiar(ruta, frase)
    assert Solicitud.query.count() == 2


def test_sin_respaldo_no_borra(datos, tmp_path):
    with pytest.raises(pase.PaseNoPermitido, match="No existe"):
        pase.limpiar(tmp_path / "no.json", pase.FRASE_CONFIRMACION)
    (tmp_path / "otro.json").write_text("{}", encoding="utf-8")
    with pytest.raises(pase.PaseNoPermitido, match="no es un respaldo"):
        pase.limpiar(tmp_path / "otro.json", pase.FRASE_CONFIRMACION)
    assert Solicitud.query.count() == 2


def test_si_entro_algo_despues_del_respaldo_no_borra(datos, tmp_path):
    ruta = pase.respaldar(tmp_path)
    datos.session.add(Solicitud(msg_id="ID-3", remitente="c@p.com", asunto="OC 3", recibido=datetime(2026, 12, 13),
                                estado="Aceptada"))
    datos.session.commit()
    with pytest.raises(pase.PaseNoPermitido, match="vuelva a respaldar"):
        pase.limpiar(ruta, pase.FRASE_CONFIRMACION)
    assert Solicitud.query.count() == 3


def test_comando_completo(datos, app, tmp_path):
    runner = app.test_cli_runner()
    r = runner.invoke(args=["contrasenas", "pase-produccion", "revisar"])
    assert r.exit_code == 0 and "CONTRASENAS_SOLICITUDES" in r.output and "Se conservan" in r.output
    r = runner.invoke(args=["contrasenas", "pase-produccion", "respaldar", "--carpeta", str(tmp_path)])
    assert r.exit_code == 0 and "Respaldo guardado" in r.output
    [ruta] = list(tmp_path.glob("respaldo_pase_contrasenas_*.json"))
    r = runner.invoke(args=["contrasenas", "pase-produccion", "limpiar", "--respaldo", str(ruta)], input="no\n")
    assert r.exit_code != 0 and "No se borró nada" in r.output and Solicitud.query.count() == 2
    r = runner.invoke(args=["contrasenas", "pase-produccion", "limpiar", "--respaldo", str(ruta),
                            "--confirmar", pase.FRASE_CONFIRMACION])
    assert r.exit_code == 0 and "Listo" in r.output and Solicitud.query.count() == 0
    assert CorreoProcesado.query.count() == 2


@pytest.mark.parametrize("recibido, es_pruebas, desde, bloquea", [
    (datetime(2026, 12, 2, 15), True, "", False),                     # STOD de pruebas: no aplica
    (datetime(2026, 12, 2, 15), False, "", True),                     # producción sin fecha del pase: nada
    (datetime(2026, 12, 2, 15), False, "no es fecha", True),
    (datetime(2026, 12, 2, 15), False, "2026-12-02T09:01", True),     # llegó 09:00 de Guatemala
    (datetime(2026, 12, 2, 15), False, "2026-12-02T09:00", False),
    (None, False, "2026-12-02T09:00", True),
])
def test_fecha_de_corte_del_pase(recibido, es_pruebas, desde, bloquea):
    from app.modulos.contrasenas import reglas
    assert bool(reglas.motivo_anterior_al_pase(recibido, es_pruebas, desde)) is bloquea


def test_la_fecha_del_pase_se_lee_del_env(monkeypatch):
    from app.modulos.contrasenas import configuracion
    for nombre, valor in {"CONTRASENAS_STOD_SERVIDOR": "128.1.200.180", "CONTRASENAS_STOD_BASE": "STOD_SAPBONE",
                          "CONTRASENAS_STOD_USUARIO": "u", "CONTRASENAS_STOD_CONTRASENA": "c",
                          "CONTRASENAS_STOD_GRABAR_DESDE": "2027-01-04T08:00"}.items():
        monkeypatch.setenv(nombre, valor)
    c = configuracion.leer()
    assert c.grabar_desde == "2027-01-04T08:00" and c.es_pruebas is False


def test_nunca_borra_si_la_base_no_es_la_de_pruebas(datos, tmp_path, monkeypatch):
    ruta = pase.respaldar(tmp_path)
    monkeypatch.setattr(pase, "base_de_pruebas", lambda: False)
    with pytest.raises(pase.PaseNoPermitido, match="prohibido borrar"):
        pase.limpiar(ruta, pase.FRASE_CONFIRMACION)
    assert Solicitud.query.count() == 2 and FacturaAcumulada.query.count() == 1
