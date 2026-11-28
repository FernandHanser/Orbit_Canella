"""Inicio: las tarjetas se ordenan arrastrando el asa o con el teclado, y el orden queda guardado."""
from playwright.sync_api import Page, expect

from .conftest import entrar


def _orden(page: Page) -> list[str]:
    return page.locator(".tarjeta-celda").evaluate_all("cs => cs.map(c => c.dataset.modulo)")


def _orden_menu(page: Page) -> list[str]:
    return page.locator("[data-menu-modulo]").evaluate_all("ls => ls.map(l => l.dataset.menuModulo)")


def test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(page: Page, servidor_aparte, errores_js):
    srv = servidor_aparte()
    entrar(page, srv.url, "qa_operador")
    inicial = _orden(page)
    assert len(inicial) >= 2

    ultima = page.locator(".tarjeta-celda").last
    primera = page.locator(".tarjeta-modulo").first.bounding_box()
    asa = ultima.locator("[data-tarjeta-asa]").bounding_box()
    with page.expect_response(lambda r: r.url.endswith("/inicio/orden") and r.status == 204):
        page.mouse.move(asa["x"] + asa["width"] / 2, asa["y"] + asa["height"] / 2)
        page.mouse.down()
        page.mouse.move(primera["x"] + 20, primera["y"] + primera["height"] / 2, steps=8)
        page.mouse.up()

    esperado = [inicial[-1], *inicial[:-1]]
    assert _orden(page) == esperado
    assert _orden_menu(page) == esperado          # el menú lateral sigue el orden sin recargar
    page.reload()
    assert _orden(page) == esperado and _orden_menu(page) == esperado


def test_con_el_teclado_tambien_se_ordena(page: Page, servidor_aparte, errores_js):
    srv = servidor_aparte()
    entrar(page, srv.url, "qa_operador")
    inicial = _orden(page)

    with page.expect_response(lambda r: r.url.endswith("/inicio/orden") and r.status == 204):
        page.locator("[data-tarjeta-asa]").first.focus()
        page.keyboard.press("End")
    expect(page.locator("[data-tarjetas-aviso]")).to_contain_text(f"posición {len(inicial)} de {len(inicial)}")
    expect(page.locator("[data-tarjeta-asa]").last).to_be_focused()   # el foco sigue con la tarjeta movida

    page.reload()
    assert _orden(page) == [*inicial[1:], inicial[0]]
