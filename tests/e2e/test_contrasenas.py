"""Contraseñas de pago en un navegador real: filtrar, abrir un detalle y volver con los filtros."""
import json
import re
from urllib.parse import unquote_plus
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


def test_elegir_un_gerente_filtra_sin_pulsar_filtrar(page: Page, servidor, errores_js):
    _sembrar(servidor)
    from app.extensions import db
    from app.modulos.contrasenas.models import Solicitud

    with servidor.app.app_context():
        for ident in (9001, 9002):
            s = db.session.get(Solicitud, ident)
            s.propuesta = json.dumps({"estado": "LISTA", "alertas": [], "lineas": [], "encabezado": {
                "autorizador_codigo": 15 if ident == 9001 else 20,
                "autorizador_nombre": "ANA QA" if ident == 9001 else "LUIS QA"}})
        db.session.commit()
    entrar(page, servidor.url, "qa_operador")
    page.goto(f"{servidor.url}/m/contrasenas/?desde={DIA}&hasta={DIA}")
    page.get_by_label("Gerente autorizador").select_option("15")
    expect(page).to_have_url(re.compile(r"gerente=15"))
    expect(page.locator("tbody tr", has_text="QA E2E")).to_have_count(1)


def test_pulsar_una_tarjeta_filtra_y_volver_a_pulsarla_quita_el_filtro(page: Page, servidor, errores_js):
    _sembrar(servidor)
    entrar(page, servidor.url, "qa_operador")
    page.goto(f"{servidor.url}/m/contrasenas/?desde={DIA}&hasta={DIA}")
    page.get_by_role("link", name=re.compile("Correos rechazados")).click()
    expect(page.locator("tbody tr", has_text="QA E2E")).to_have_count(1)
    page.get_by_role("link", name=re.compile("Correos rechazados")).click()
    expect(page.locator("tbody tr", has_text="QA E2E")).to_have_count(3)


def test_elegir_hojas_escribir_una_nota_e_imprimir(page: Page, servidor, errores_js, tmp_path):
    from fpdf import FPDF

    from app.extensions import db
    from app.modulos.contrasenas.models import Solicitud

    for nombre, texto in (("FAC-1.pdf", "FACTURA ELECTRONICA 1"), ("OC-42017333.pdf", "Orden de compra numero 42017333")):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("helvetica", size=12)
        pdf.cell(0, 10, texto)
        (tmp_path / nombre).write_bytes(bytes(pdf.output()))
    with servidor.app.app_context():
        if not db.session.get(Solicitud, 9010):
            db.session.add(Solicitud(id=9010, msg_id="QA-E2E-9010", remitente="qa@proveedor.test", asunto="QA E2E documentos",
                                     recibido=datetime(2026, 11, 15, 18, 0), estado="Aceptada", estado_contrasena="PENDIENTE",
                                     carpeta=str(tmp_path), ordenes_compra="42017333"))
            db.session.commit()
    entrar(page, servidor.url, "qa_operador")
    page.goto(f"{servidor.url}/m/contrasenas/solicitudes/9010/documentos")
    expect(page.get_by_text("Paquete de impresión")).to_be_visible()
    expect(page.locator("[data-hoja] img").first).to_have_js_property("complete", True)

    page.locator("[data-hoja='2']").get_by_role("button", name="Ver en grande").click()
    expect(page.locator("#modal-hoja")).to_be_visible()
    page.get_by_label("Nota (escriba y luego haga clic en la hoja donde quiere ponerla)").fill("Recibido QA")
    page.locator("[data-imagen-hoja]").click(position={"x": 40, "y": 40})
    expect(page.locator("#modal-hoja .nota-hoja")).to_have_text("Recibido QA")
    page.locator("#modal-hoja").get_by_role("button", name="Cerrar").click()
    expect(page.locator("[data-notas-de='2']")).to_contain_text("1 nota")

    page.get_by_label("1. Orden de compra").uncheck()   # la factura sin OC conocida queda al final
    # El PDF se abre en otra pestaña; se verifica la petición que la llena (hojas y nota elegidas).
    with page.context.expect_event("request", lambda r: "paquete.pdf" in r.url) as peticion:
        page.get_by_role("button", name="Imprimir seleccionadas").click()
    url = unquote_plus(peticion.value.url)
    assert "paginas=2" in url and "Recibido QA" in url
