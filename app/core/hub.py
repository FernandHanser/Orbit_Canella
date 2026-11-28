"""Pantallas generales del hub."""
from __future__ import annotations

from dataclasses import dataclass

from flask import Blueprint, jsonify, render_template
from flask_login import current_user
from sqlalchemy import func

from app.core.catalogo import ModuloDisponible, modulos_de_usuario
from app.core.ejecuciones import ResumenEjecucion, ultimas_ejecuciones
from app.core.models import Ejecucion, Modulo
from app.core.permisos import es_administrador
from app.core.registro import registro
from app.extensions import db

bp = Blueprint("hub", __name__)

ESTADOS_QUE_REQUIEREN_ATENCION = ("error", "interrumpida")


@dataclass(frozen=True)
class Tarjeta:
    """Lo que muestra la tarjeta de un módulo en el inicio: qué es y cuándo corrió por última vez."""

    modulo: ModuloDisponible
    ultima: ResumenEjecucion | None       # incluye "sin_cambios": muestra que el robot sigue vivo


@dataclass(frozen=True)
class Atencion:
    """Un módulo habilitado cuya última ejecución falló o quedó interrumpida."""

    nombre_modulo: str
    ejecucion: ResumenEjecucion


def requiere_atencion() -> list[Atencion]:
    """Módulos habilitados cuya ejecución más reciente terminó en error o interrumpida.

    Se mira solo la última de cada módulo: si después de un fallo hubo una corrida buena
    (aunque sea «sin cambios»), el problema ya se resolvió y no se avisa. Todos los módulos,
    no solo los asignados: lo ve el administrador del hub.
    """
    ultima = (
        db.session.query(Ejecucion.modulo_id, func.max(Ejecucion.inicio).label("inicio"))
        .group_by(Ejecucion.modulo_id)
        .subquery()
    )
    filas = (
        Ejecucion.query
        .join(ultima, (Ejecucion.modulo_id == ultima.c.modulo_id) & (Ejecucion.inicio == ultima.c.inicio))
        .join(Modulo, Modulo.id == Ejecucion.modulo_id)
        .filter(Modulo.activo == True, Ejecucion.estado.in_(ESTADOS_QUE_REQUIEREN_ATENCION))  # noqa: E712
        .order_by(Ejecucion.inicio.desc())
        .all()
    )
    nombres = {d.id: d.nombre for d in registro().todos()}
    avisos: dict[str, Atencion] = {}
    for f in filas:
        # Sin código registrado no hay pantalla que revisar. setdefault: dos corridas con el mismo
        # inicio (DATETIME de SQL Server redondea a 3 ms) darían el módulo dos veces.
        if f.modulo_id in nombres:
            avisos.setdefault(f.modulo_id, Atencion(nombres[f.modulo_id], ResumenEjecucion.desde_fila(f)))
    return list(avisos.values())


@bp.route("/")
def inicio():
    tarjetas = []
    for m in modulos_de_usuario(current_user):
        ultimas = ultimas_ejecuciones(m.definicion.id, limite=1, incluir_sin_cambios=True)
        tarjetas.append(Tarjeta(m, ultimas[0] if ultimas else None))
    atencion = requiere_atencion() if es_administrador() else []
    return render_template("hub/inicio.html", tarjetas=tarjetas, atencion=atencion)


@bp.route("/salud")
def salud():
    # Público y sin detalles internos: solo para monitoreo de disponibilidad.
    return jsonify(estado="ok")
