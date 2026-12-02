"""Contraseñas de pago en un navegador real: filtrar, abrir un detalle y volver con los filtros."""
import json
from datetime import datetime

from playwright.sync_api import Page, expect

from .conftest import entrar

DIA = "2026-11-15"


def _sembrar(servidor) -> None:
    from app.extensions import db
    from app.modulos.contrasenas.models import Solicitud

    propuesta = json.dumps({"estado": "LISTA", "alertas": [], "lineas": [],
                            "encabezado": {"empresa": "CANELLA QA", "proveedor_nombre": "PROVEEDOR QA"}})
    with servidor.app.app_context():
        if db.session.get(Solicitud, 9001):
            return
        for ident, estado, hora in ((9001, "Aceptada", 15), (9002, "Aceptada", 16), (9003, "Rechazada", 17)):
            db.session.add(Solicitud(
                id=ident, msg_id=f"QA-E2E-{ident}", remitente="qa@proveedor.test", asunto=f"QA E2E {estado} {ident}",
                recibido=datetime(2026, 11, 15, hora, 0), estado=estado, estado_contrasena="PENDIENTE",
                propuesta=propuesta if estado == "Aceptada" else None,
                motivo=None if estado == "Aceptada" else "Falta la factura"))
        db.session.commit()


def test_filtrar_abrir_un_detalle_y_volver_con_los_filtros(page: Page, servidor, errores_js):
    _sembrar(servidor)
    entrar(page, servidor.url, "qa_operador")
    page.goto(f"{servidor.url}/m/contrasenas/")

    page.get_by_label("Desde").fill(DIA)
    page.get_by_label("Hasta").fill(DIA)
    page.get_by_label("Estado").select_option("Aceptada")
    page.get_by_role("button", name="Filtrar").click()

    filas = page.locator("tbody tr", has_text="QA E2E")
    expect(filas).to_have_count(2)
    expect(page.locator("tbody")).not_to_contain_text("QA E2E Rechazada")

    page.locator("tr", has_text="QA E2E Aceptada 9001").get_by_role("link", name="Detalle").click()
    expect(page.get_by_text("PROVEEDOR QA")).to_be_visible()

    page.get_by_role("link", name="Volver a la lista").click()
    expect(page).to_have_url(f"{servidor.url}/m/contrasenas/?desde={DIA}&hasta={DIA}&estado=Aceptada&gerente=")
    expect(page.get_by_label("Estado")).to_have_value("Aceptada")
    expect(filas).to_have_count(2)
