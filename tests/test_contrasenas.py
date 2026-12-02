"""Módulo Contraseñas de pago: consulta de solicitudes (specs/001-contrasenas-consulta).

Nunca se conectan a STOD, a la base compartida ni a la carpeta de red: SQLite temporal y STOD simulado.
"""
import pytest

from .conftest import crear_usuario

INICIO = "/m/contrasenas/"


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
