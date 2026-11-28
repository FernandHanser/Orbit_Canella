"""Roles de la plataforma y niveles dentro de un módulo: fuente única de su nombre y de lo que permite cada uno.

Las pantallas (lista y formulario de usuarios, menú) leen de aquí; ``docs/GLOSARIO.md`` repite
las descripciones y ``tests/test_acceso.py`` verifica que coincidan. Cambiar lo que hace un rol
empieza en este archivo.

La clave es lo que se guarda en ``HUB_USUARIOS.rol`` y no cambia. El nombre visible sí puede
cambiar: el rol ``usuario`` se muestra como **Operador** para no confundirlo con la identidad
("usuario STOD").
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Rol:
    clave: str
    nombre: str
    descripcion: str
    color: str            # color de Tabler para su etiqueta
    asignable_web: bool   # False: solo por consola
    resumen: str          # una línea, a la vista en la leyenda de la lista de usuarios


ROLES = (
    Rol("usuario", "Operador",
        "Opera los módulos que tenga asignados. No configura nada.",
        "secondary", True, "Usa los módulos que le asignes."),
    Rol("admin", "Administrador del hub",
        "Asigna módulos, habilita o deshabilita personas, configura los módulos y revisa ejecuciones y logs.",
        "primary", True, "Gestiona personas y módulos; ve ejecuciones y logs. Administra sus módulos."),
    Rol("superadmin", "Superadministrador",
        "Todo lo del administrador, más nombrar administradores y habilitar o deshabilitar módulos. Se asigna solo por consola.",
        "red", False, "Además nombra administradores. Solo por consola."),
)
ROLES_POR_CLAVE = {r.clave: r for r in ROLES}
ROLES_ASIGNABLES_WEB = tuple(r for r in ROLES if r.asignable_web)


@dataclass(frozen=True)
class Nivel:
    """Lo que una persona puede hacer dentro de un módulo que tiene asignado."""

    clave: str
    nombre: str
    descripcion: str
    rango: int            # para comparar: quien tiene un nivel tiene también los de menor rango
    icono: str            # Tabler Icons, sin el prefijo «ti-»
    color: str            # color de Tabler: el mismo en la leyenda, la tabla y el formulario


NIVELES = (
    Nivel("supervisa", "Supervisa", "Ve todo el módulo, sin ejecutar ni cambiar nada.", 1, "eye", "cyan"),
    Nivel("opera", "Opera", "Además, ejecuta y guarda trabajo en el módulo.", 2, "player-play", "green"),
    Nivel("administra", "Administra", "Además, cambia la configuración del módulo.", 3, "settings", "purple"),
)
NIVELES_POR_CLAVE = {n.clave: n for n in NIVELES}
NIVEL_POR_DEFECTO = "opera"   # lo que ya podía hacer quien tenía el módulo antes de existir los niveles


def alcanza(nivel: str | None, requerido: str) -> bool:
    """``nivel`` (el de la persona, o None sin acceso) alcanza el ``requerido``."""
    return nivel is not None and NIVELES_POR_CLAVE[nivel].rango >= NIVELES_POR_CLAVE[requerido].rango
