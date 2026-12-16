"""Acciones sobre contraseñas ya grabadas en STOD de PRUEBAS: cambiar el autorizador y anular.

Traslado de ``cambiar_autorizador`` y ``anular_contrasena`` de ``panel_views.py`` del prototipo (como las pantallas
``CPRO_CambiarAutorizadorContrasena.aspx`` y ``CPRO_AnularContrasenas.aspx`` de STOD). Escriben en STOD con
autorización del responsable (02/12/2026), solo en pruebas (``stod_escritura.py``). Piden el nivel *Administra*:
cambiar o anular un compromiso de pago es más delicado que crearlo. Cada acción queda en su historial y en el log.

Al cambiar el autorizador se vuelve a generar el PDF oficial de la contraseña para que muestre al nuevo gerente.
Diferencia con el prototipo: se genera dentro de la misma petición (el prototipo lo hacía en un hilo aparte), así
el aviso de que no se pudo llega a quien hizo el cambio.
"""
from __future__ import annotations

import json
import os
from datetime import datetime

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.core.logs import get_logger
from app.core.permisos import solo_quien_administra
from app.extensions import db

from . import configuracion, consulta, documentos, reglas, views
from .models import AnulacionContrasena, Autorizador, CambioAutorizador, Solicitud
from .stod import StodNoDisponible
from .stod_escritura import EscrituraBloqueada
from .views import bp

log = get_logger("contrasenas")


def _quien() -> str:
    """Quién hizo la acción: el usuario de ORBIT y su equipo (el prototipo solo guardaba el equipo)."""
    return f"{current_user.usuario_stod} · {request.remote_addr or ''}"[:60]


def _id_stod(nombre: str) -> int | None:
    """Un id de STOD (columna ``int``) del formulario; fuera de rango, el driver fallaría en vez de STOD."""
    valor = request.form.get(nombre, type=int)
    return valor if valor and 0 < valor < 2**31 else None


def _buscar(stod, serie: str, numero: str) -> tuple[list[dict], str | None]:
    if not (serie or numero):
        return [], None
    if not serie or not numero.isdigit():
        return [], "Escriba la serie y el número de la contraseña (ej. A y 87768)."
    if not stod:
        return [], "STOD no está configurado."
    try:
        resultados = stod.contrasenas_por_numero(serie, numero)
    except StodNoDisponible as exc:
        return [], str(exc)
    return resultados, (None if resultados else f"No existe la contraseña {serie}-{numero} en STOD.")


def _bloqueo(r: dict, cuantas: int, serie: str, numero: str, verbo: str, anulada: str, sin_pendientes: bool) -> str | None:
    estados = {int(l["Estado"] or 0) for l in r["lineas"]}
    if cuantas > 1:
        return (f"El número {serie}-{numero} está repetido en STOD ({cuantas} contraseñas): "
                f"el procedimiento de STOD {verbo}, así que no se puede hacer.")
    if str(r["Estado"]).strip() != "P":
        return anulada
    if estados & {1, 2}:
        return "Ya tiene facturas autorizadas o provisionadas: no se puede hacer."
    if sin_pendientes and 0 not in estados:
        return "No tiene facturas pendientes: el procedimiento de STOD no la anularía."
    return None


def _solicitud_de(contrasena_id: int) -> Solicitud | None:
    """La solicitud cuya contraseña GENERADA en STOD tiene ese id interno."""
    for s in Solicitud.query.filter_by(estado_contrasena="GENERADA").all():
        if ((reglas.json_cargar(s.validacion) or {}).get("stod") or {}).get("contrasena") == contrasena_id:
            return s
    return None


@bp.route("/cambiar-autorizador", methods=["GET", "POST"])
@solo_quien_administra
def cambiar_autorizador():
    stod = views.fuente_stod_o_nada()
    serie = (request.values.get("serie") or "").strip().upper()
    numero = (request.values.get("numero") or "").strip()
    volver = redirect(url_for("contrasenas.cambiar_autorizador", serie=serie, numero=numero))

    if request.method == "POST":
        contrasena_id = _id_stod("contrasena_id")
        codigo = _id_stod("autorizador")
        if not contrasena_id or not codigo:
            flash("Elija el nuevo autorizador.", "danger")
            return volver
        try:
            cambio = views.fuente_grabador().cambiar_autorizador(contrasena_id, codigo, stod.usuario_robot)
        except (EscrituraBloqueada, StodNoDisponible) as exc:
            flash(f"No se cambió el autorizador (no quedó nada a medias): {exc}", "danger")
            return volver
        gerente = cambio["nombre_nuevo"]
        mapeo = Autorizador.query.all()
        personas = [consulta.asignar_gerente(u, gerente, mapeo) for u in request.form.getlist("persona") if u.strip()]
        fila = next((f for f in stod.contrasenas_por_numero(serie, numero) if f["Contrasena"] == contrasena_id), None) \
            if serie and numero.isdigit() else None
        db.session.add(CambioAutorizador(
            contrasena=f"{serie}-{numero}", id_contrasena=contrasena_id, id_empresa=fila["IdEmpresa"] if fila else None,
            proveedor=(f"{fila['Proveedor']} {fila['Nombre']}".strip() if fila else None),
            autorizador_anterior=(request.form.get("anterior") or "").strip() or str(cambio["anterior"]),
            autorizador_nuevo=f"{cambio['nuevo']} - {gerente}", personas=", ".join(personas)[:500] or None, equipo=_quien()))
        s = _solicitud_de(contrasena_id)
        if s:   # su detalle también debe mostrar al nuevo autorizador
            validacion = reglas.json_cargar(s.validacion) or {}
            validacion.setdefault("correcciones", {})["autorizador_codigo"] = str(cambio["nuevo"])
            encabezado = (validacion.get("propuesta_validada") or {}).get("encabezado")
            if encabezado is not None:
                encabezado["autorizador_codigo"], encabezado["autorizador_nombre"] = cambio["nuevo"], gerente
            s.validacion = json.dumps(validacion, ensure_ascii=False, default=str)
        db.session.commit()
        log.info(f"Autorizador cambiado en {configuracion.nombre_stod()}", extra={"evento": "contrasenas.stod.autorizador_cambiado", "datos": {
            "contrasena": f"{serie}-{numero}", "id": contrasena_id, "anterior": cambio["anterior"], "nuevo": cambio["nuevo"],
            "personas": personas, "solicitud": s.id if s else None}})
        flash(f"Autorizador de la contraseña {serie}-{numero} cambiado a {gerente} en {configuracion.nombre_stod()}.", "success")
        if personas:
            flash(f"Autorizadores: {', '.join(personas)} queda(n) con {gerente} para sus próximas OC.", "success")
        falla = views.generar_pdf_oficial(s, reutilizar=False) if s else None
        if falla:
            flash(f"No se pudo volver a generar el PDF de la contraseña: {falla}", "warning")
        return volver

    resultados, error = _buscar(stod, serie, numero)
    mapeo = Autorizador.query.all()
    for r in resultados:
        r["bloqueo"] = _bloqueo(r, len(resultados), serie, numero, "las cambiaría todas",
                                "La contraseña está anulada: no se puede cambiar su autorizador.", sin_pendientes=False)
        try:
            r["autorizadores"] = [] if r["bloqueo"] else sorted(stod.autorizadores(r["IdEmpresa"]), key=lambda a: a["Nombre"])
            creadores = stod.creadores_de_ocs([l["OrdenCompra"] for l in r["lineas"]], r["IdEmpresa"])
        except (StodNoDisponible, ValueError):
            r["autorizadores"], creadores = r.get("autorizadores", []), []
        r["personas"] = [{"usuario": u, "panel": reglas.asignaciones_de(u, mapeo)} for u in creadores]
    historial = CambioAutorizador.query.order_by(CambioAutorizador.fecha.desc(), CambioAutorizador.id.desc()).limit(15).all()
    return render_template("contrasenas/cambiar_autorizador.html", stod_nombre=configuracion.nombre_stod(), pestana="cambiar", serie=serie, numero=numero,
                           resultados=resultados, error=error, historial=historial)


@bp.route("/anular", methods=["GET", "POST"])
@solo_quien_administra
def anular_contrasena():
    stod = views.fuente_stod_o_nada()
    serie = (request.values.get("serie") or "").strip().upper()
    numero = (request.values.get("numero") or "").strip()
    volver = redirect(url_for("contrasenas.anular_contrasena", serie=serie, numero=numero))

    if request.method == "POST":
        contrasena_id = _id_stod("contrasena_id")
        motivo = (request.form.get("motivo") or "").strip()
        if not contrasena_id or not motivo:
            flash("Escriba el motivo de la anulación.", "danger")
            return volver
        fila = next((f for f in stod.contrasenas_por_numero(serie, numero) if f["Contrasena"] == contrasena_id), None) \
            if stod and serie and numero.isdigit() else None
        try:
            anulada = views.fuente_grabador().anular_contrasena(contrasena_id, motivo, stod.usuario_robot)
        except (EscrituraBloqueada, StodNoDisponible) as exc:
            flash(f"No se anuló la contraseña (no quedó nada a medias): {exc}", "danger")
            return volver
        s = _solicitud_de(contrasena_id)
        if s:   # queda ANULADA y se puede volver a generar más adelante
            validacion = reglas.json_cargar(s.validacion) or {}
            stod_info = validacion.pop("stod")
            validacion.setdefault("anulaciones", []).append(
                {**stod_info, "motivo": motivo, "fecha_anulacion": datetime.now().isoformat(timespec="seconds")})
            s.estado_contrasena = "ANULADA"
            s.validacion = json.dumps(validacion, ensure_ascii=False, default=str)
            # El PDF de la contraseña anulada se conserva, marcado, para que no se confunda con una nueva.
            carpeta = documentos.ubicar_carpeta(s.carpeta)
            pdf = os.path.join(carpeta or "", f"Contrasena_STOD_{stod_info['serie']}-{stod_info['numero']}.pdf")
            if carpeta and os.path.isfile(pdf):
                try:
                    os.replace(pdf, pdf[:-4] + "_ANULADA.pdf")
                except OSError:
                    pass
        db.session.add(AnulacionContrasena(
            contrasena=anulada["contrasena"], id_contrasena=contrasena_id, id_empresa=fila["IdEmpresa"] if fila else None,
            proveedor=(f"{fila['Proveedor']} {fila['Nombre']}".strip() if fila else None),
            total=(f"{(fila['Moneda'] or '').strip()} {sum(l['Total'] or 0 for l in fila['lineas']):,.2f}" if fila else None),
            autorizador=(f"{fila['Autorizador']} - {(fila['AutorizadorNombre'] or '').strip()}" if fila else None),
            motivo=motivo[:250], log_id=s.id if s else None, equipo=_quien()))
        db.session.commit()
        log.info(f"Contraseña anulada en {configuracion.nombre_stod()}", extra={"evento": "contrasenas.stod.contrasena_anulada", "datos": {
            "contrasena": anulada["contrasena"], "id": contrasena_id, "motivo": motivo, "solicitud": s.id if s else None}})
        flash(f"Contraseña {anulada['contrasena']} anulada en {configuracion.nombre_stod()}.", "success")
        if s:
            flash(f"La solicitud #{s.id} quedó como ANULADA.", "success")
        return volver

    resultados, error = _buscar(stod, serie, numero)
    for r in resultados:
        r["bloqueo"] = _bloqueo(r, len(resultados), serie, numero, "podría anular otra",
                                "La contraseña ya está anulada.", sin_pendientes=True)
        r["total"] = sum(l["Total"] or 0 for l in r["lineas"])
        s = _solicitud_de(r["Contrasena"])
        r["solicitud"] = s.id if s else None
    historial = AnulacionContrasena.query.order_by(AnulacionContrasena.fecha.desc(), AnulacionContrasena.id.desc()).limit(15).all()
    return render_template("contrasenas/anular.html", stod_nombre=configuracion.nombre_stod(), pestana="anular", serie=serie, numero=numero,
                           resultados=resultados, error=error, historial=historial)
