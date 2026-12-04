"""Contraseñas de pago en un navegador real: las siete pestañas, como las usa Tesorería.

STOD simulado con los dobles de ``tests/test_contrasenas.py``: nada se graba de verdad.
"""
import re
from datetime import datetime

import pytest
from playwright.sync_api import Page, expect

from tests.test_contrasenas import GrabadorFalso, StodAcciones, _contrasena_stod, _fila_reporte

from .conftest import entrar

PESTANAS = ["Solicitudes", "Control de correos", "Reporte por gerente", "Cambiar autorizador", "Anular contraseña",
            "Autorizadores", "Facturas de terceros"]
CELULAR = {"width": 390, "height": 844}


@pytest.fixture
def stod(servidor, monkeypatch):
    """STOD simulado dentro del servidor de QA (corre en este mismo proceso)."""
    from app.modulos.contrasenas import views
    doble = StodAcciones(contrasenas=[_contrasena_stod()], creadores=["COMPRAS - Julissa Gomez"],
                         filas_q=[_fila_reporte(87927, 15, "ANA LOPEZ - COMPRAS", "F-1", 1500.0),
                                  _fila_reporte(87930, 20, "LUIS PAZ - VENTAS", "F-2", 250.5)])
    grabador = GrabadorFalso()
    monkeypatch.setattr(views, "fuente_stod", lambda: doble)
    monkeypatch.setattr(views, "fuente_stod_o_nada", lambda: doble)
    monkeypatch.setattr(views, "fuente_grabador", lambda: grabador)
    doble.grabador = grabador
    return doble


def _sembrar_noviembre(servidor) -> None:
    from app.extensions import db
    from app.modulos.contrasenas.models import Solicitud
    with servidor.app.app_context():
        if db.session.get(Solicitud, 9101):
            return
        for ident, estado, dia in ((9101, "Aceptada", 10), (9102, "Rechazada", 10), (9103, "Aceptada", 12)):
            db.session.add(Solicitud(id=ident, msg_id=f"QA-PEST-{ident}", remitente="qa@proveedor.test",
                                     asunto=f"Pestañas {estado} {ident}", recibido=datetime(2026, 11, dia, 16, 0),
                                     estado=estado, estado_contrasena="PENDIENTE" if estado == "Aceptada" else None,
                                     motivo=None if estado == "Aceptada" else "Falta la factura"))
        db.session.commit()


def _pestanas(page: Page):
    return page.locator("ul.nav-tabs")


def _gerente(page: Page, nombre: str, abierto: bool = False):
    """La tarjeta del gerente por su encabezado: dentro, cada lista de gerentes los nombra a todos."""
    return page.locator("details[open]" if abierto else "details").filter(has=page.locator("summary", has_text=nombre))


def test_las_siete_pestanas_se_recorren_sin_errores(page: Page, servidor, errores_js, stod):
    entrar(page, servidor.url, "qa_super")
    page.goto(f"{servidor.url}/m/contrasenas/")
    for nombre in PESTANAS:
        with page.expect_navigation():
            _pestanas(page).locator("a.nav-link", has_text=nombre).click()
        activa = page.locator('[aria-current="page"]', has_text=nombre)
        expect(activa).to_have_count(1)
        expect(page.locator("body")).not_to_contain_text("Error interno")


def test_quien_opera_solo_ve_las_pestanas_de_consulta(page: Page, servidor, errores_js, stod):
    entrar(page, servidor.url, "qa_operador")
    page.goto(f"{servidor.url}/m/contrasenas/")
    for nombre in PESTANAS[:3]:
        expect(_pestanas(page).locator("a.nav-link", has_text=nombre)).to_be_visible()
    for nombre in PESTANAS[3:]:
        expect(_pestanas(page).locator("a.nav-link", has_text=nombre)).to_have_count(0)
    assert page.request.get(f"{servidor.url}/m/contrasenas/anular").status == 403   # con su sesión, sin abrir la página


@pytest.mark.parametrize("ruta", ["", "control-correos?mes=2026-11", "reporte-gerentes?desde=2026-12-01&hasta=2026-12-01",
                                  "cambiar-autorizador?serie=A&numero=87927", "anular?serie=A&numero=87927",
                                  "autorizadores", "terceros"])
def test_cada_pestana_cabe_en_un_celular(page: Page, servidor, errores_js, stod, ruta):
    _sembrar_noviembre(servidor)
    entrar(page, servidor.url, "qa_super")
    page.set_viewport_size(CELULAR)
    page.goto(f"{servidor.url}/m/contrasenas/{ruta}")
    assert not page.evaluate("document.documentElement.scrollWidth > innerWidth + 1"), f"{ruta} se desborda"


def test_control_de_correos_cambia_de_mes_elige_un_dia_y_filtra(page: Page, servidor, errores_js, stod):
    _sembrar_noviembre(servidor)
    entrar(page, servidor.url, "qa_operador")
    page.goto(f"{servidor.url}/m/contrasenas/control-correos?mes=2026-12")
    page.get_by_role("link", name="Mes anterior").click()
    expect(page).to_have_url(re.compile(r"mes=2026-11"))

    page.get_by_role("link", name="Día 10, 2 correos").click()
    expect(page.get_by_role("heading", name=re.compile("Correos del"))).to_contain_text("10")
    tabla = page.locator(".card", has=page.get_by_role("heading", name=re.compile("Correos del"))).locator("table")
    expect(tabla).to_contain_text("Pestañas Aceptada 9101")
    expect(tabla).to_contain_text("Pestañas Rechazada 9102")

    page.get_by_role("link", name=re.compile(r"^Rechazados")).click()
    expect(tabla).to_contain_text("Pestañas Rechazada 9102")
    expect(tabla).not_to_contain_text("Pestañas Aceptada 9101")
    page.get_by_role("link", name="Ver todos").click()
    expect(tabla).to_contain_text("Pestañas Aceptada 9101")


def test_reporte_por_gerente_consulta_un_rango_y_agrupa(page: Page, servidor, errores_js, stod):
    entrar(page, servidor.url, "qa_operador")
    page.goto(f"{servidor.url}/m/contrasenas/reporte-gerentes")
    page.get_by_label("Desde").fill("2026-12-01")
    page.get_by_label("Hasta").fill("2026-12-01")
    page.get_by_role("button", name="Consultar").click()
    expect(page).to_have_url(re.compile(r"desde=2026-12-01"))
    contenido = page.locator("main, .page-body").first
    expect(contenido).to_contain_text("ANA LOPEZ - COMPRAS")
    expect(contenido).to_contain_text("LUIS PAZ - VENTAS")
    expect(contenido).to_contain_text("1,500.00")


def test_facturas_de_terceros_agregar_cancelar_y_quitar(page: Page, servidor, errores_js, stod):
    entrar(page, servidor.url, "qa_super")
    page.goto(f"{servidor.url}/m/contrasenas/terceros")
    page.get_by_label("NIT del proveedor").fill("10947274-8")
    page.get_by_label("Nombre").fill("EMELY TOURS QA")
    page.get_by_role("button", name="Agregar").click()
    expect(page.get_by_text("Proveedor 10947274-8 agregado")).to_be_visible()
    fila = page.locator("tr", has_text="10947274-8")
    expect(fila).to_contain_text("EMELY TOURS QA")

    fila.get_by_role("button", name="Quitar 10947274-8").click()
    modal = page.locator("#modal-confirmar")
    expect(modal).to_contain_text("¿Quitar a 10947274-8 de la lista?")
    modal.get_by_role("button", name="Cancelar").click()
    expect(modal).to_be_hidden()
    expect(fila).to_be_visible()

    fila.get_by_role("button", name="Quitar 10947274-8").click()
    modal.get_by_role("button", name="Sí, quitar").click()
    expect(page.get_by_text("quitado de la lista")).to_be_visible()
    expect(page.locator("tr", has_text="10947274-8")).to_have_count(0)


def test_autorizadores_asignar_desde_stod_y_quitar(page: Page, servidor, errores_js, stod):
    entrar(page, servidor.url, "qa_super")
    page.goto(f"{servidor.url}/m/contrasenas/autorizadores")
    page.locator("#a-persona").fill("Persona QA Pestañas")
    page.get_by_role("button", name="Asignar").click()
    expect(page).to_have_url(re.compile(r"/autorizadores$"))   # sin gerente elegido, el navegador no deja enviar
    page.get_by_label("Gerente autorizador en STOD").select_option("LUIS PAZ - VENTAS")
    page.get_by_role("button", name="Asignar").click()
    expect(page.get_by_text("Persona QA Pestañas quedó asignada a LUIS PAZ - VENTAS")).to_be_visible()

    page.get_by_role("button", name="Quitar a Persona QA Pestañas").click()   # su gerente quedó desplegado
    page.locator("#modal-confirmar").get_by_role("button", name="Sí, quitar").click()
    expect(page.get_by_role("button", name="Quitar a Persona QA Pestañas")).to_have_count(0)


def test_autorizadores_buscar_gerente_y_desplegar_sus_personas(page: Page, servidor, errores_js, stod):
    from app.extensions import db
    from app.modulos.contrasenas.models import Autorizador
    with servidor.app.app_context():
        Autorizador.query.filter(Autorizador.persona.like("QA Busca%")).delete()
        db.session.add_all([Autorizador(persona="QA Busca Uno", gerente="ANA LOPEZ - COMPRAS"),
                            Autorizador(persona="QA Busca Dos", gerente="LUIS PAZ - VENTAS")])
        db.session.commit()
    entrar(page, servidor.url, "qa_super")
    page.goto(f"{servidor.url}/m/contrasenas/autorizadores")
    ana = _gerente(page, "ANA LOPEZ - COMPRAS")
    luis = _gerente(page, "LUIS PAZ - VENTAS")
    expect(page.get_by_role("button", name="Quitar a QA Busca Uno")).to_be_hidden()   # plegado
    ana.locator("summary").click()
    expect(page.get_by_role("button", name="Quitar a QA Busca Uno")).to_be_visible()
    ana.locator("summary").click()

    page.get_by_label("Buscar gerente o persona").fill("busca dos")
    expect(ana).to_be_hidden()
    expect(page.get_by_role("button", name="Quitar a QA Busca Dos")).to_be_visible()   # se despliega solo
    page.get_by_label("Buscar gerente o persona").fill("nadie así")
    expect(page.get_by_text("Ningún gerente ni persona coincide con la búsqueda.")).to_be_visible()
    page.get_by_label("Buscar gerente o persona").fill("")
    expect(ana).to_be_visible()
    expect(luis).to_be_visible()
    expect(page.get_by_role("button", name="Quitar a QA Busca Dos")).to_be_hidden()


def test_cambiar_autorizador_busca_confirma_y_graba_en_pruebas(page: Page, servidor, errores_js, stod):
    entrar(page, servidor.url, "qa_super")
    page.goto(f"{servidor.url}/m/contrasenas/cambiar-autorizador")
    page.get_by_label("Serie").fill("a")
    page.get_by_label("Número").fill("87927")
    page.get_by_role("button", name=re.compile("Buscar")).click()
    expect(page.get_by_role("heading", name=re.compile("Contraseña A-87927"))).to_be_visible()

    page.get_by_label("Nuevo autorizador").select_option(label="LUIS PAZ - VENTAS")
    page.get_by_role("button", name="Cambiar autorizador").click()
    modal = page.locator("#modal-confirmar")
    modal.get_by_role("button", name="Cancelar").click()
    assert stod.grabador.llamadas == []

    page.get_by_role("button", name="Cambiar autorizador").click()
    modal.get_by_role("button", name="Sí, cambiar").click()
    expect(page.get_by_text("cambiado a LUIS PAZ - VENTAS en STOD de pruebas")).to_be_visible()
    assert stod.grabador.llamadas[0][:3] == ("cambiar", 91234, 20)


def test_anular_exige_motivo_y_confirma(page: Page, servidor, errores_js, stod):
    entrar(page, servidor.url, "qa_super")
    page.goto(f"{servidor.url}/m/contrasenas/anular?serie=A&numero=87927")
    boton = page.get_by_role("button", name="Anular contraseña")
    boton.click()
    expect(page.locator("#modal-confirmar")).to_be_hidden()   # sin motivo, el navegador no deja enviar
    assert stod.grabador.llamadas == []

    page.get_by_label("Motivo de la anulación").fill("Prueba de aceptación QA")
    boton.click()
    page.locator("#modal-confirmar").get_by_role("button", name="Sí, anular").click()
    expect(page.get_by_text("Contraseña A-87927 anulada en STOD de pruebas")).to_be_visible()
    assert stod.grabador.llamadas == [("anular", 91234, "Prueba de aceptación QA", "ROBOT_STOD")]


def test_autorizadores_cambiar_el_gerente_de_una_persona_desde_la_lista(page: Page, servidor, errores_js, stod):
    from app.extensions import db
    from app.modulos.contrasenas.models import Autorizador
    with servidor.app.app_context():
        Autorizador.query.filter(Autorizador.persona == "QA Lista").delete()
        db.session.add(Autorizador(persona="QA Lista", gerente="ANA LOPEZ - COMPRAS"))
        db.session.commit()
    entrar(page, servidor.url, "qa_super")
    page.goto(f"{servidor.url}/m/contrasenas/autorizadores")
    _gerente(page, "ANA LOPEZ - COMPRAS").locator("summary").click()
    lista = page.get_by_label("Gerente de QA Lista")
    expect(lista).to_have_value("ANA LOPEZ - COMPRAS")
    lista.select_option("LUIS PAZ - VENTAS")
    page.locator("tr", has=lista).get_by_role("button", name="Guardar").click()
    expect(page.get_by_text("Asignación actualizada.")).to_be_visible()
    expect(_gerente(page, "LUIS PAZ - VENTAS", abierto=True).get_by_label("Gerente de QA Lista")).to_have_value("LUIS PAZ - VENTAS")


def test_autorizadores_cambiar_todas_las_personas_a_otro_gerente_desde_la_lista(page: Page, servidor, errores_js, stod):
    from app.extensions import db
    from app.modulos.contrasenas.models import Autorizador
    with servidor.app.app_context():
        Autorizador.query.filter(Autorizador.persona.like("QA Mover%")).delete()
        db.session.add(Autorizador(persona="QA Mover", gerente="ANA LOPEZ - COMPRAS"))
        db.session.commit()
    entrar(page, servidor.url, "qa_super")
    page.goto(f"{servidor.url}/m/contrasenas/autorizadores")
    _gerente(page, "ANA LOPEZ - COMPRAS").locator("summary").click()
    lista = page.get_by_label("Nuevo gerente para las personas de ANA LOPEZ - COMPRAS")
    expect(lista.locator("option", has_text="ANA LOPEZ - COMPRAS")).to_be_disabled()
    lista.select_option("LUIS PAZ - VENTAS")
    lista.locator("xpath=..").get_by_role("button", name="Cambiar").click()
    expect(page.get_by_text("Gerente actualizado a LUIS PAZ - VENTAS.")).to_be_visible()
    expect(_gerente(page, "LUIS PAZ - VENTAS", abierto=True).get_by_label("Gerente de QA Mover")).to_have_value("LUIS PAZ - VENTAS")
