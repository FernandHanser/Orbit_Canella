"""Armado de la consulta de solicitudes: lo que depende de STOD o de la base.

El gerente de cada solicitud sigue ``_gerentes_de_registros`` de ``panel_views.py`` del prototipo
(commit ``6e6193b``).
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from . import reglas
from .stod import FuenteStod, StodNoDisponible

AVISO_STOD = "No se pudo leer de STOD el gerente de las contraseñas generadas."


@dataclass
class Gerentes:
    gerentes: dict[int, tuple[int, str]] = field(default_factory=dict)   # id de solicitud → (código, nombre)
    vigentes: dict[int, dict] = field(default_factory=dict)              # id de solicitud → su fila en STOD
    aviso: str | None = None


def gerentes_de(solicitudes: Iterable, stod: FuenteStod) -> Gerentes:
    """Gerente autorizador de cada solicitud:

    * generada: el vigente en STOD, porque pudo cambiarse después de grabarla; si se anuló, ninguno;
    * aceptada pendiente: el de la propuesta, o el que eligió quien la validó.
    """
    r = Gerentes()
    generadas: dict[int, int] = {}
    sin_nombre: dict[int, list[int]] = {}
    for s in solicitudes:
        validacion = reglas.json_cargar(s.validacion) or {}
        contrasena = (validacion.get("stod") or {}).get("contrasena")
        if s.estado_contrasena == "GENERADA" and contrasena:
            generadas[s.id] = contrasena
            continue
        if s.estado != "Aceptada" or not s.propuesta:
            continue
        e = (reglas.json_cargar(s.propuesta) or {}).get("encabezado") or {}
        codigo = (validacion.get("correcciones") or {}).get("autorizador_codigo") or e.get("autorizador_codigo")
        if not codigo:
            continue
        nombre = e.get("autorizador_nombre") if str(codigo) == str(e.get("autorizador_codigo")) else None
        r.gerentes[s.id] = (int(codigo), (nombre or f"Autorizador {codigo}").strip().upper())
        if not nombre and e.get("id_empresa"):
            sin_nombre.setdefault(e["id_empresa"], []).append(s.id)

    if sin_nombre:
        try:
            for id_empresa, ids in sin_nombre.items():
                nombres = {int(a["Autorizador"]): a["Nombre"].strip().upper() for a in stod.autorizadores(id_empresa)}
                for i in ids:
                    codigo, actual = r.gerentes[i]
                    r.gerentes[i] = (codigo, nombres.get(codigo, actual))
        except StodNoDisponible:
            pass   # se queda «AUTORIZADOR <código>», como en el prototipo

    if generadas:
        try:
            actuales = stod.contrasenas_actuales(generadas.values())
        except StodNoDisponible:
            actuales, r.aviso = {}, AVISO_STOD
        for i, contrasena in generadas.items():
            fila = actuales.get(contrasena)
            if fila and str(fila["Estado"]).strip() == "P":
                r.vigentes[i] = fila
                r.gerentes[i] = (int(fila["Autorizador"]),
                                 (fila["AutorizadorNombre"] or f"Autorizador {fila['Autorizador']}").strip())
    return r
