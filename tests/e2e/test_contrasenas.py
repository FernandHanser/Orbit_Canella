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

    # Como en el prototipo, toda la fila abre el detalle
    page.locator("tr", has_text="QA E2E Aceptada 9001").locator("td").first.click()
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


def _tramite_con_documentos(servidor, tmp_path, ident=9020, estado="Aceptada", motivo=None):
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
        if not db.session.get(Solicitud, ident):
            db.session.add(Solicitud(id=ident, msg_id=f"QA-E2E-{ident}", remitente="qa@proveedor.test",
                                     asunto=f"QA E2E navegacion {ident}", recibido=datetime(2026, 11, 16, 15, 0),
                                     estado=estado, estado_contrasena="PENDIENTE" if estado == "Aceptada" else None,
                                     carpeta=str(tmp_path), ordenes_compra="42017333", facturas="1", motivo=motivo))
            db.session.commit()


def test_el_ojo_muestra_los_archivos_y_el_rechazo(page: Page, servidor, errores_js, tmp_path):
    _tramite_con_documentos(servidor, tmp_path)
    rechazos = tmp_path / "rechazo"
    rechazos.mkdir()
    _tramite_con_documentos(servidor, rechazos, ident=9021, estado="Rechazada", motivo="Faltan documentos base: Factura")
    entrar(page, servidor.url, "qa_operador")
    # Con «estado» vacío («Todas»): sin él la lista abre solo con las aceptadas y no se ve la rechazada
    page.goto(f"{servidor.url}/m/contrasenas/?desde=2026-11-16&hasta=2026-11-16&estado=")

    page.get_by_role("button", name="Ver los documentos de la solicitud 9020").click()
    ventana = page.locator("#ventana-archivos")
    expect(ventana).to_be_visible()
    expect(ventana.get_by_role("link", name="OC-42017333.pdf")).to_have_attribute("target", "_blank")
    ventana.get_by_role("button", name="Cerrar").click()
    expect(ventana).to_be_hidden()

    page.get_by_role("button", name="Ver qué mandó y por qué se rechazó la solicitud 9021").click()
    correo = page.locator("#ventana-correo")
    expect(correo).to_contain_text("Faltan documentos base: Factura")
    expect(correo).to_contain_text("OC 42017333")
    expect(correo.get_by_role("link", name="FAC-1.pdf")).to_be_visible()


def test_elegir_paginas_desde_la_lista_con_el_lapiz(page: Page, servidor, errores_js, tmp_path):
    _tramite_con_documentos(servidor, tmp_path, ident=9022)
    entrar(page, servidor.url, "qa_operador")
    page.goto(f"{servidor.url}/m/contrasenas/?desde=2026-11-16&hasta=2026-11-16")

    page.get_by_role("link", name="Elegir qué páginas imprimir de la solicitud 9022").click()
    selector = page.locator("#ventana-selector")
    expect(selector).to_be_visible()
    hojas = selector.locator(".hoja-boton")
    expect(hojas).to_have_count(2)
    expect(selector.locator("[data-selector-conteo]")).to_have_text("2 hojas seleccionadas")
    hojas.first.click()
    expect(selector.locator("[data-selector-conteo]")).to_have_text("1 hoja seleccionada")

    selector.get_by_role("button", name=re.compile("Ver en grande")).last.click()
    ampliada = page.locator("#ventana-ampliada")
    expect(ampliada.locator("[data-ampliada-imagen]")).to_have_js_property("complete", True)
    ampliada.get_by_role("button", name="Escribir").click()
    ampliada.locator("[data-ampliada-imagen]").click(position={"x": 60, "y": 60})
    ampliada.get_by_label("Texto para escribir en la hoja").fill("Recibido QA")
    ampliada.get_by_label("Texto para escribir en la hoja").press("Enter")
    expect(ampliada.locator("span.nota-en-hoja")).to_contain_text("Recibido QA")
    expect(ampliada).to_be_focused()   # tras la nota, Esc y las flechas siguen actuando sobre la hoja
    ampliada.get_by_role("button", name="Cerrar vista ampliada").click()

    with page.expect_request(lambda r: "paquete.pdf" in r.url) as peticion:
        selector.get_by_role("button", name="Imprimir las seleccionadas").click()
    url = unquote_plus(peticion.value.url)
    assert "paginas=2" in url and "Recibido QA" in url


def test_el_detalle_muestra_el_documento_y_la_fila_abre_con_espera(page: Page, servidor, errores_js, tmp_path):
    _tramite_con_documentos(servidor, tmp_path, ident=9023)
    entrar(page, servidor.url, "qa_operador")
    page.goto(f"{servidor.url}/m/contrasenas/?desde=2026-11-16&hasta=2026-11-16")
    with page.expect_response(lambda r: "/archivos/FAC-1.pdf" in r.url and r.status == 200):
        page.locator("tr", has_text="QA E2E navegacion 9023").locator("td").first.click()
    expect(page.get_by_role("heading", name="Documentos")).to_be_visible()
    visor = page.locator("#visor-documento")
    with page.expect_response(lambda r: "/archivos/OC-42017333.pdf" in r.url and r.status == 200):
        page.get_by_label("Documento que se muestra").select_option(label="OC-42017333.pdf")
    expect(visor).to_have_attribute("src", re.compile("OC-42017333.pdf"))


def test_elegir_el_estado_filtra_sin_pulsar_filtrar(page: Page, servidor, errores_js):
    _sembrar(servidor)
    entrar(page, servidor.url, "qa_operador")
    page.goto(f"{servidor.url}/m/contrasenas/?desde={DIA}&hasta={DIA}")
    page.get_by_label("Estado").select_option("Rechazada")
    expect(page).to_have_url(re.compile(r"estado=Rechazada"))
    expect(page.locator("tbody tr", has_text="QA E2E")).to_have_count(1)


def test_en_la_vista_ampliada_esc_y_las_flechas_actuan_sobre_ella(page: Page, servidor, errores_js, tmp_path):
    _tramite_con_documentos(servidor, tmp_path, ident=9024)
    entrar(page, servidor.url, "qa_operador")
    page.goto(f"{servidor.url}/m/contrasenas/?desde=2026-11-16&hasta=2026-11-16")
    page.get_by_role("link", name="Elegir qué páginas imprimir de la solicitud 9024").click()
    selector, ampliada = page.locator("#ventana-selector"), page.locator("#ventana-ampliada")
    selector.get_by_role("button", name=re.compile("Ver en grande")).first.click()
    expect(ampliada).to_be_focused()
    page.keyboard.press("ArrowRight")
    expect(ampliada.locator(".modal-title")).to_contain_text("Fac. 1 · Pág. 1")
    page.keyboard.press("Escape")
    expect(ampliada).to_be_hidden()
    expect(selector).to_be_visible()
