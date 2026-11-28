"""Permisos dentro de un módulo (contrato público del núcleo para los módulos).

El acceso a un módulo lo verifica ``autorizacion`` antes de cualquier ruta, y también el nivel
de la persona en ese módulo (``app/core/roles.py``): «supervisa» solo ve (GET), «opera» además
ejecuta y guarda, «administra» además configura. Lo único que marca el módulo es qué rutas son
de configuración, y qué botones ocultar en sus pantallas::

    from app.core.permisos import puede_administrar, puede_operar, solo_quien_administra

    @bp.route("/cajas/nueva", methods=["GET", "POST"])
    @solo_quien_administra
    def caja_nueva(): ...

    render_template(..., puede_editar=puede_administrar(), puede_ejecutar=puede_operar())

Un módulo no lee el rol ni el nivel del usuario por su cuenta. ``solo_administradores`` y
``es_administrador`` (administrador **del hub**) siguen disponibles para lo que no depende del
módulo, como abrir la ejecución y sus logs.
"""
from __future__ import annotations

from functools import wraps

from flask import g, request
from flask_login import current_user

from app.core.autorizacion import respuesta_denegada
from app.core.logs import get_logger
from app.core.roles import alcanza

log = get_logger("core")


def es_administrador() -> bool:
    """El usuario en sesión es administrador o superadministrador del hub."""
    return bool(current_user.is_authenticated and current_user.es_admin)


def solo_administradores(vista):
    """La ruta del módulo solo la usan administradores del hub (403 para los demás)."""

    @wraps(vista)
    def envoltura(*args, **kwargs):
        if not es_administrador():
            log.warning(
                "Acción de módulo reservada a administradores",
                extra={"evento": "acceso.denegado", "datos": {"ruta": request.path, "metodo": request.method}},
            )
            return respuesta_denegada("Esta acción es exclusiva de administradores del hub.")
        return vista(*args, **kwargs)

    return envoltura


def nivel_actual() -> str | None:
    """Nivel de la persona en el módulo de la petición en curso (None fuera de un módulo)."""
    return g.get("nivel_modulo")


def puede_operar() -> bool:
    """Puede ejecutar y guardar trabajo en el módulo actual (nivel «opera» o «administra»)."""
    return alcanza(nivel_actual(), "opera")


def puede_administrar() -> bool:
    """Puede cambiar la configuración del módulo actual (nivel «administra»)."""
    return alcanza(nivel_actual(), "administra")


def solo_quien_administra(vista):
    """La ruta es de configuración del módulo: solo nivel «administra» (403 para los demás)."""

    @wraps(vista)
    def envoltura(*args, **kwargs):
        if not puede_administrar():
            log.warning(
                "Configuración de módulo reservada a quien lo administra",
                extra={"evento": "acceso.denegado",
                       "datos": {"ruta": request.path, "metodo": request.method, "nivel": nivel_actual()}},
            )
            return respuesta_denegada("Esta configuración es solo para quien administra el módulo.")
        return vista(*args, **kwargs)

    return envoltura
