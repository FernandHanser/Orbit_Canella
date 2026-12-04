"""Paquete de cierre de un gerente autorizador: su Reporte por gerente (formato de STOD) y luego cada contraseña
GENERADA del rango, cada una con sus facturas y OC compaginadas.

Traslado de ``_paquete_gerente`` y de las rutas ``paquete_gerente*`` de ``panel_views.py`` del prototipo. Solo lee:
STOD de pruebas (SELECT y el reporte de Crystal) y las carpetas de los trámites. Se guarda 10 minutos en memoria
para que las miniaturas y la impresión no vuelvan a correr Crystal; abrir la pantalla lo vuelve a armar.
"""
from __future__ import annotations

import tempfile
import threading
import time
from pathlib import Path

from flask import Response, abort, jsonify, render_template, request, url_for

from app.core.logs import get_logger

from . import consulta, documentos, reglas, views
from .configuracion import ConfiguracionIncompleta
from .crystal import CrystalNoDisponible
from .models import Solicitud
from .views import bp

log = get_logger("contrasenas")

VIGENCIA_SEGUNDOS = 600
_guardados: dict[tuple, tuple[float, list[dict], str]] = {}
_CANDADO = threading.Lock()


class PaqueteNoDisponible(RuntimeError):
    """No se pudo armar el paquete. El mensaje se puede mostrar."""


def _filtros():
    codigo = request.args.get("gerente", type=int)
    desde, hasta = reglas.rango(request.args.get("desde"), request.args.get("hasta"), reglas.hoy_guatemala())
    return codigo, desde, hasta


def generadas_del_gerente(codigo: int, desde, hasta) -> list[tuple[Solicitud, dict]]:
    """Solicitudes del rango (por la fecha en que llegó el correo, como la lista) cuya contraseña sigue vigente en
    STOD con este gerente, con su fila de STOD."""
    inicio, fin = reglas.limites_utc(desde, hasta)
    solicitudes = Solicitud.query.filter(Solicitud.recibido >= inicio, Solicitud.recibido < fin).all()
    try:
        stod = views.fuente_stod()
    except ConfiguracionIncompleta as exc:
        raise PaqueteNoDisponible(f"STOD de pruebas no está configurado ({exc}).") from exc
    g = consulta.gerentes_de(solicitudes, stod)
    if g.aviso:
        raise PaqueteNoDisponible(g.aviso)
    return [(s, g.vigentes[s.id]) for s in solicitudes if s.id in g.vigentes and g.gerentes[s.id][0] == codigo]


def armar(codigo: int, desde, hasta, refrescar: bool = False) -> tuple[list[dict], str]:
    """Hojas del paquete (las de ``documentos.paquete`` más su ``grupo``) y el nombre del gerente."""
    clave = (codigo, desde, hasta)
    with _CANDADO:
        guardado = _guardados.get(clave)
    if guardado and not refrescar and time.time() - guardado[0] < VIGENCIA_SEGUNDOS:
        return guardado[1], guardado[2]
    mias = generadas_del_gerente(codigo, desde, hasta)
    if not mias:
        raise PaqueteNoDisponible("Este gerente no tiene contraseñas generadas en las fechas elegidas.")
    nombre = (mias[0][1].get("AutorizadorNombre") or f"Autorizador {codigo}").strip()
    try:
        crystal = views.fuente_crystal()
    except ConfiguracionIncompleta as exc:
        raise PaqueteNoDisponible(f"No se pudo generar el Reporte por gerente autorizador: {exc}") from exc
    # El reporte de STOD va por empresa y moneda, sobre las fechas en que se grabaron las contraseñas.
    grupos: dict[tuple, list] = {}
    for s, fila in mias:
        moneda = "$" if str(fila["Moneda"]).strip() in ("$", "USD") else "Q"
        grupos.setdefault((fila["IdEmpresa"], moneda), []).append((s, fila))
    carpeta = Path(tempfile.gettempdir()) / "orbit_contrasenas_paquete_gerente"
    hojas: list[dict] = []
    for (id_empresa, moneda), lista in sorted(grupos.items()):
        fechas = [_dia(fila["Fecha"]) for _, fila in lista]
        sigla = "USD" if moneda == "$" else "Q"
        try:
            reporte = crystal.reporte_diario(moneda, min(fechas), max(fechas), codigo, id_empresa,
                                             views._usuario_robot(),
                                             carpeta / f"Reporte_{codigo}_{id_empresa}_{sigla}_{desde}_{hasta}.pdf")
        except CrystalNoDisponible as exc:
            raise PaqueteNoDisponible(f"No se pudo generar el Reporte por gerente autorizador: {exc}") from exc
        titulo = "Reporte por gerente autorizador" + ("" if len(grupos) == 1 else f" ({'Q' if moneda == 'Q' else 'US$'})")
        total = _hojas_de(reporte)
        hojas += [{"ruta": reporte, "i": i, "total": total, "nombre": reporte.name, "tipo": "Reporte", "oc": None,
                   "grupo": titulo} for i in range(total)]
        lista.sort(key=lambda par: (str(par[1]["Serie"]).strip(), par[1]["Numero"]))
        for s, fila in lista:
            numero = f"{str(fila['Serie']).strip()}-{fila['Numero']}"
            falla = views.generar_pdf_oficial(s)
            try:
                paginas, _ = documentos.paquete(s, compaginar=True)
            except documentos.CarpetaNoDisponible as exc:
                raise PaqueteNoDisponible(f"Contraseña {numero}: {exc}") from exc
            if falla and not any(p["tipo"] == "Contraseña" for p in paginas):
                raise PaqueteNoDisponible(f"Contraseña {numero}: no se pudo generar su PDF ({falla}).")
            e = ((reglas.json_cargar(s.validacion) or {}).get("propuesta_validada") or {}).get("encabezado") or {}
            grupo = f"Contraseña {numero} · {e.get('proveedor_nombre') or ''}".strip(" ·")
            hojas += [dict(p, grupo=grupo) for p in paginas]
    with _CANDADO:
        _guardados[clave] = (time.time(), hojas, nombre)
    return hojas, nombre


def _dia(fecha):
    return fecha.date() if hasattr(fecha, "date") else fecha


def _hojas_de(ruta: Path) -> int:
    from pypdf import PdfReader
    return len(PdfReader(str(ruta)).pages)


def _armado(refrescar: bool = False):
    codigo, desde, hasta = _filtros()
    if not codigo:
        return codigo, desde, hasta, None, None, "Elija un gerente autorizador."
    try:
        return (codigo, desde, hasta, *armar(codigo, desde, hasta, refrescar), None)
    except PaqueteNoDisponible as exc:
        return codigo, desde, hasta, None, None, str(exc)


@bp.route("/paquete-gerente")
def paquete_gerente():
    codigo, desde, hasta, hojas, nombre, error = _armado(refrescar=True)
    log.info("Paquete del gerente consultado", extra={"evento": "contrasenas.paquete_gerente.consultado", "datos": {
        "gerente": codigo, "desde": desde.isoformat(), "hasta": hasta.isoformat(), "hojas": len(hojas or [])}})
    filtros = {"gerente": codigo, "desde": desde.isoformat(), "hasta": hasta.isoformat()}
    volver = reglas.volver_seguro(request.args.get("volver"), url_for("contrasenas.inicio"),
                                  url_for("contrasenas.inicio", **filtros))
    grupos: list[tuple[str, list]] = []
    for n, h in enumerate(hojas or [], 1):
        if not grupos or grupos[-1][0] != h["grupo"]:
            grupos.append((h["grupo"], []))
        grupos[-1][1].append((n, h))
    return render_template("contrasenas/paquete_gerente.html", hojas=hojas or [], grupos=grupos, error=error, filtros=filtros,
                           desde=desde, hasta=hasta, volver=volver, gerente=nombre, nota_pt=documentos.NOTA_PT)


@bp.route("/paquete-gerente.pdf")
def paquete_gerente_pdf():
    codigo, _, _, hojas, _, error = _armado()
    if error:
        return error, 404
    try:
        elegidas = documentos.paginas_elegidas(request.args.get("paginas"), len(hojas))
        notas = documentos.notas_elegidas(request.args.get("notas"))
    except ValueError as exc:
        return str(exc), 400
    log.info("Paquete del gerente impreso", extra={"evento": "contrasenas.paquete_gerente.impreso", "datos": {
        "gerente": codigo, "hojas": [n + 1 for n in elegidas], "con_notas": sorted(notas)}})
    return views.en_marco(Response(documentos.armar_pdf(hojas, elegidas, notas), mimetype="application/pdf",
                                   headers={"Content-Disposition": f'inline; filename="Paquete_gerente_{codigo}.pdf"',
                                            "Cache-Control": "no-store"}))


@bp.route("/paquete-gerente.json")
def paquete_gerente_json():
    """Hojas del paquete del gerente para el selector de la lista: siempre se vuelve a armar (pudo generarse otra)."""
    codigo, desde, hasta, hojas, nombre, error = _armado(refrescar=True)
    if error:
        return jsonify(error=error, hojas=[])
    filtros = {"gerente": codigo, "desde": desde.isoformat(), "hasta": hasta.isoformat()}
    log.info("Paquete del gerente consultado", extra={"evento": "contrasenas.paquete_gerente.consultado", "datos": {
        **filtros, "hojas": len(hojas)}})
    return jsonify(gerente=nombre, pdf=url_for("contrasenas.paquete_gerente_pdf", **filtros), hojas=views.hojas_json(
        hojas, lambda n: url_for("contrasenas.paquete_gerente_miniatura", n=n, **filtros)))


@bp.route("/paquete-gerente/<int:n>.png")
def paquete_gerente_miniatura(n: int):
    _, _, _, hojas, _, error = _armado()
    if error or not 1 <= n <= len(hojas):
        abort(404)
    return Response(documentos.miniatura(hojas[n - 1], grande=request.args.get("grande") == "1"), mimetype="image/png")
