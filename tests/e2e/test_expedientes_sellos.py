"""Sello de aseguradora en el visor de Expedientes (spec 003, T7 y T8), en un navegador real.

Servidor de QA propio con SAP simulado: la llamada 51595 de La Ceiba, con un expediente de 4
páginas en blanco y el sello de La Ceiba en «Factura original».
"""
import io
import json
import re

import pytest
from playwright.sync_api import Page, expect
from pypdf import PdfReader, PdfWriter

from .conftest import entrar
from .servidor import ServidorQA, crear_app_qa

PLACA = "P-765KQB"


class SapFalso:
    def __init__(self, llamadas):
        self.llamadas = llamadas

    def pendientes(self, ceco):
        return []

    def buscar_llamada(self, call_id):
        return self.llamadas.get(call_id)


@pytest.fixture
def visor(tmp_path, monkeypatch):
    from app.extensions import db
    from app.modulos.expedientes_seguros import servicios
    from app.modulos.expedientes_seguros.models import Aseguradora, CodigoAseguradora, Documento, Parametro
    from app.modulos.expedientes_seguros.sap import Anexo, Factura, Llamada

    app = crear_app_qa(tmp_path)
    escritor = PdfWriter()
    for _ in range(4):
        escritor.add_blank_page(612, 792)
    anexo = tmp_path / "51595.pdf"
    with anexo.open("wb") as f:
        escritor.write(f)
    sap = SapFalso({51595: Llamada(
        call_id=51595, orden=100129274, aseguradora_codigo="C000078", aseguradora_nombre="ASEGURADORA LA CEIBA, S. A.",
        reclamo="202604763", poliza="0224103497-14", ceco="1602", ceco_nombre="SERVICIOS AUTO TALLER PINTURA",
        anexos=(Anexo(1, str(anexo), "51595.pdf", None),), factura=Factura(55, "E4C46263", "3713157398"))})
    monkeypatch.setattr(servicios, "crear_repositorio", lambda: sap)
    monkeypatch.setattr(servicios, "_anexos", {})
    with app.app_context():
        for clave, valor in {"para": "gestrada@canella.com.gt", "cc": "", "asunto": "CEIBA {serie}",
                             "cuerpo": "Adjunto"}.items():
            db.session.add(Parametro(clave=clave, valor=valor))
        ceiba = Aseguradora(nombre="CEIBA", sello_campos=json.dumps(["Placa", "Reclamo"]), sello_columnas=1)
        ceiba.codigos.append(CodigoAseguradora(codigo="C000078"))
        # Dos obligatorios: con uno solo, asignarlo abre «Checklist completo» encima de la vista grande.
        ceiba.documentos = [Documento(orden=1, nombre="Factura original", obligatorio=True, lleva_sello=True),
                            Documento(orden=2, nombre="Finiquito", obligatorio=True)]
        db.session.add(ceiba)
        db.session.commit()
    servidor = ServidorQA(app, puerto=0).iniciar()
    yield servidor.url
    servidor.detener()


def _valor_sello(page: Page, pagina: int) -> dict:
    return json.loads(page.locator(f'input[name="sello_{pagina}"]').input_value() or "null")


def test_poner_escribir_mover_recargar_y_generar_con_sello(visor, page: Page, errores_js):
    entrar(page, visor, "qa_super")
    page.goto(f"{visor}/m/expedientes_seguros/llamadas/51595?ceco=1602")

    page.locator('.pagina-abrir[data-pagina="1"]').click()
    modal = page.locator("#modal-pagina")
    expect(modal).to_be_visible()
    poner = page.locator("#modal-pagina-poner-sello")
    expect(poner).to_be_hidden()                                    # sin documento con sello, no se ofrece
    modal.locator("[data-asignar]", has_text="Factura original").click()
    expect(poner).to_be_visible()

    poner.click()
    expect(page.locator('[data-panel-sello="pagina"]')).to_be_visible()
    expect(page.locator("#modal-checklist")).to_be_hidden()
    page.locator("#sello-pagina-0").press_sequentially(PLACA)
    sello = modal.locator(".sello-aseg-capa .sello-aseg")
    expect(sello).to_contain_text(PLACA)                            # cambia al escribir
    assert _valor_sello(page, 1)["valores"] == [PLACA, ""]

    caja = sello.bounding_box()
    page.mouse.move(caja["x"] + 20, caja["y"] + 10)
    page.mouse.down()
    page.mouse.move(caja["x"] + 120, caja["y"] + 90, steps=5)
    page.mouse.up()
    movido = _valor_sello(page, 1)
    assert movido["x"] > 0.1 and movido["y"] > 0.36

    sello.focus()
    page.keyboard.press("ArrowLeft")                                # mueve el sello, no cambia de página
    expect(page.locator("#modal-pagina-titulo")).to_have_text(re.compile(r"Página 1 "))
    assert _valor_sello(page, 1)["x"] < movido["x"]
    page.locator('[data-panel-sello="pagina"] [data-sello-listo]').click()
    expect(page.locator("#modal-checklist")).to_be_visible()
    page.keyboard.press("Escape")

    # El borrador conserva el sello (RF-14).
    page.reload()
    expect(page.locator(".pagina-expediente").first.locator(".sello-aseg-marca")).to_be_visible()
    assert _valor_sello(page, 1)["valores"][0] == PLACA

    page.locator("#correo button[type=submit]").click()
    page.get_by_role("button", name="Generar de todos modos").click()
    expect(page).to_have_url(re.compile(r"/paquetes/\d+$"))
    expect(page.get_by_text("Sellos puestos")).to_be_visible()

    enlace = page.locator('a[href*="/archivos/"]').first.get_attribute("href")
    pdf = page.request.get(f"{visor}{enlace}" if enlace.startswith("/") else enlace).body()
    assert PLACA in PdfReader(io.BytesIO(pdf)).pages[0].extract_text()


def test_sello_en_la_factura_adjunta(visor, page: Page, errores_js, tmp_path):
    escritor = PdfWriter()
    escritor.add_blank_page(612, 792)
    factura = tmp_path / "factura.pdf"
    with factura.open("wb") as f:
        escritor.write(f)

    entrar(page, visor, "qa_super")
    page.goto(f"{visor}/m/expedientes_seguros/llamadas/51595?ceco=1602")
    abrir = page.locator("[data-sello-factura-abrir]")
    expect(abrir).to_be_hidden()
    page.set_input_files("#factura", str(factura))
    expect(abrir).to_be_visible()

    abrir.click()
    modal = page.locator("#modal-sello-factura")
    expect(modal.locator(".sello-factura-imagen")).to_have_js_property("naturalWidth", 1400)
    expect(modal.locator(".sello-aseg-capa .sello-aseg")).to_be_visible()
    page.locator("#sello-factura-0").press_sequentially(PLACA)
    expect(modal.locator(".sello-aseg-capa .sello-aseg")).to_contain_text(PLACA)
    modal.locator("[data-sello-listo]").click()
    page.keyboard.press("Escape")
    expect(abrir).to_contain_text("Editar el sello de la factura")

    page.locator('.pagina-check[value="2"]').check()
    page.locator("#correo button[type=submit]").click()
    page.get_by_role("button", name="Generar de todos modos").click()
    expect(page).to_have_url(re.compile(r"/paquetes/\d+$"))
    enlace = page.locator('a[href*="/archivos/"]').first.get_attribute("href")
    pdf = PdfReader(io.BytesIO(page.request.get(f"{visor}{enlace}" if enlace.startswith("/") else enlace).body()))
    assert PLACA in pdf.pages[0].extract_text() and PLACA not in pdf.pages[1].extract_text()