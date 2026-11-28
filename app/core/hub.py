"""Pantallas generales del hub."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user
from sqlalchemy import func

from app.core.catalogo import ModuloDisponible, guardar_orden, modulos_de_usuario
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
class Cifras:
    """Las tres cifras de la portada del inicio, sobre los módulos del usuario."""

    automatizaciones: int
    ejecuciones_hoy: int      # sin las «sin cambios»: como la lista de Ejecuciones por defecto
    con_falla: int            # módulos cuya última ejecución falló o quedó interrumpida


def _inicio_del_dia_utc() -> datetime:
    """Medianoche de hoy en la hora del servidor, en UTC sin zona (como se guardan las fechas)."""
    local = datetime.now().astimezone().replace(hour=0, minute=0, second=0, microsecond=0)
    return local.astimezone(timezone.utc).replace(tzinfo=None)


DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre")


def saludo_y_fecha(ahora: datetime) -> tuple[str, str]:
    """«Buenos días» y «Sábado 28 de noviembre», sin depender del idioma del sistema operativo."""
    saludo = "Buenos días" if ahora.hour < 12 else "Buenas tardes" if ahora.hour < 19 else "Buenas noches"
    fecha = f"{DIAS[ahora.weekday()].capitalize()} {ahora.day} de {MESES[ahora.month - 1]}"
    return saludo, fecha


def cifras(tarjetas: list[Tarjeta]) -> Cifras:
    ids = [t.modulo.definicion.id for t in tarjetas]
    hoy = 0
    if ids:
        hoy = (Ejecucion.query
               .filter(Ejecucion.modulo_id.in_(ids), Ejecucion.inicio >= _inicio_del_dia_utc(),
                       Ejecucion.estado != "sin_cambios")
               .count())
    falla = sum(1 for t in tarjetas if t.ultima and t.ultima.estado in ESTADOS_QUE_REQUIEREN_ATENCION)
    return Cifras(len(tarjetas), hoy, falla)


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
    saludo, fecha_hoy = saludo_y_fecha(datetime.now())
    return render_template("hub/inicio.html", tarjetas=tarjetas, atencion=atencion, cifras=cifras(tarjetas),
                           saludo=saludo, fecha_hoy=fecha_hoy)


@bp.route("/inicio/orden", methods=["POST"])
def orden():
    """Guarda el orden de las tarjetas del inicio (lo llama static/js/inicio.js al soltar una)."""
    datos = request.get_json(silent=True) or {}
    modulos = datos.get("modulos")
    if not isinstance(modulos, list) or not all(isinstance(m, str) for m in modulos):
        return jsonify(error="orden_invalido"), 400
    try:
        guardar_orden(current_user, modulos)
    except ValueError:
        return jsonify(error="orden_invalido"), 400
    return "", 204


@bp.route("/salud")
def salud():
    # Público y sin detalles internos: solo para monitoreo de disponibilidad.
    return jsonify(estado="ok")
