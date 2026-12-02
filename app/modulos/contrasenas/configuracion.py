"""Configuración del módulo: variables ``CONTRASENAS_*`` del entorno (``.env``).

Se leen al usarse, no al importar: el hub carga el módulo aunque falten, y la pantalla avisa con un
mensaje claro. Las credenciales no tienen valor por defecto.

STOD es el de **pruebas** (128.1.200.70): ahí grabó el prototipo sus contraseñas. No es la conexión
del inicio de sesión del hub, que apunta a STOD de producción.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field


class ConfiguracionIncompleta(RuntimeError):
    pass


@dataclass(frozen=True)
class ConfiguracionStod:
    servidor: str
    base: str
    usuario: str
    contrasena: str = field(repr=False)
    driver: str = "ODBC Driver 17 for SQL Server"
    timeout: int = 10
    # Usuario con el que el robot graba en STOD: el reporte por gerente toma las contraseñas de su grupo.
    usuario_robot: str = "ROBOT_STOD"


def _valor(nombre: str) -> str:
    return (os.environ.get(nombre) or "").strip()


def leer() -> ConfiguracionStod:
    obligatorias = {nombre: _valor(nombre) for nombre in (
        "CONTRASENAS_STOD_SERVIDOR", "CONTRASENAS_STOD_BASE", "CONTRASENAS_STOD_USUARIO", "CONTRASENAS_STOD_CONTRASENA")}
    faltantes = [nombre for nombre, valor in obligatorias.items() if not valor]
    if faltantes:
        raise ConfiguracionIncompleta(f"Faltan variables en .env: {', '.join(faltantes)}")
    return ConfiguracionStod(
        servidor=obligatorias["CONTRASENAS_STOD_SERVIDOR"],
        base=obligatorias["CONTRASENAS_STOD_BASE"],
        usuario=obligatorias["CONTRASENAS_STOD_USUARIO"],
        contrasena=obligatorias["CONTRASENAS_STOD_CONTRASENA"],
        driver=_valor("CONTRASENAS_STOD_DRIVER") or "ODBC Driver 17 for SQL Server",
        timeout=int(_valor("CONTRASENAS_STOD_TIMEOUT") or "10"),
        usuario_robot=_valor("CONTRASENAS_STOD_USUARIO_ROBOT") or "ROBOT_STOD",
    )
