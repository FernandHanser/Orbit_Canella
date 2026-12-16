"""Configuración del módulo: qué persona (quien hace la OC) corresponde a qué gerente autorizador de STOD.

Traslado de «Autorizadores» del prototipo (``autorizadores`` de ``panel_views.py``). El gerente debe ser un
autorizador activo de STOD y se guarda con su nombre exacto; una persona puede tener varios gerentes, pero la
pareja no se repite. Al guardar, las solicitudes pendientes que esperaban gerente lo reciben. Es configuración:
pide el nivel *Administra* y cada cambio queda en el log.
"""
from __future__ import annotations

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.core.logs import get_logger
from app.core.permisos import solo_quien_administra
from app.extensions import db

from . import configuracion, consulta, reglas, views
from .models import Autorizador, DepartamentoGerente, PersonaExcluida, Solicitud
from .views import bp

log = get_logger("contrasenas")


def _volver(pestana: str = "mapeo", abrir: str | None = None):
    """``abrir``: el gerente que se acaba de tocar queda desplegado para ver el resultado."""
    return redirect(url_for("contrasenas.autorizadores", pestana=pestana, abrir=abrir))


def _gerente(texto: str, gerentes, actual: str | None = None) -> str | None:
    """El gerente elegido con su nombre exacto de STOD. Sin respuesta de STOD no se valida (como el prototipo);
    al editar se permite conservar el gerente que ya tenía."""
    texto = (texto or "").strip()
    if not texto or not gerentes or texto == actual:
        return texto or None
    exacto = reglas.gerente_valido(texto, gerentes)
    if not exacto:
        flash(f"«{texto}» no es un autorizador activo en STOD. Elíjalo de la lista.", "danger")
    return exacto


def _despues_de_guardar(stod) -> None:
    actualizadas = consulta.gerente_a_pendientes(stod, Autorizador.query.all()) if stod else []
    db.session.commit()
    if actualizadas:
        log.info("Gerente asignado a solicitudes pendientes", extra={"evento": "contrasenas.gerente.asignado_a_pendientes",
                                                                     "datos": {"solicitudes": actualizadas}})
        try:
            automatica = configuracion.leer_robot().emision_automatica
        except configuracion.ConfiguracionIncompleta:
            automatica = False
        flash("Solicitudes pendientes que esperaban gerente y ya lo tienen: "
              + ", ".join(f"#{i}" for i in actualizadas) + "."
              + (" Las que no tengan otras alertas se crearán solas en el próximo minuto; las demás quedan para Aceptar."
                 if automatica else ""), "success")


@bp.route("/autorizadores")
@solo_quien_administra
def autorizadores():
    stod = views.fuente_stod_o_nada()
    gerentes = consulta.gerentes_stod(stod) if stod else []
    mapeo = Autorizador.query.order_by(Autorizador.gerente, Autorizador.persona).all()
    agrupados: dict[str, list] = {}
    for m in mapeo:
        agrupados.setdefault(m.gerente, []).append(m)
    total_gerentes = len(agrupados)
    buscar = " ".join((request.args.get("buscar") or "").split())[:100]
    if buscar:   # sin JavaScript la búsqueda llega aquí; con él, contrasenas.js filtra mientras se escribe
        texto = reglas.normal(buscar)
        agrupados = {g: p for g, p in agrupados.items()
                     if texto in reglas.normal(g) or any(texto in reglas.normal(m.persona) for m in p)}
    pendientes = (Solicitud.query.filter(Solicitud.estado == "Aceptada",
                                         Solicitud.estado_contrasena.in_(("PENDIENTE", "ERROR")))
                  .order_by(Solicitud.id).all())
    excluidas = PersonaExcluida.query.order_by(PersonaExcluida.persona).all()
    return render_template(
        "contrasenas/autorizadores.html", pestana="autorizadores", vista=request.args.get("pestana", "mapeo"),
        abrir=request.args.get("abrir"),
        agrupados=agrupados, gerentes=gerentes, buscar=buscar, total_gerentes=total_gerentes,
        no_en_stod={g for g in agrupados if gerentes and not reglas.gerente_valido(g, gerentes)},
        nuevos=reglas.empleados_nuevos(pendientes, mapeo, [p.persona for p in excluidas]), excluidas=excluidas,
        departamentos=DepartamentoGerente.query.order_by(DepartamentoGerente.departamento).all(),
        sin_stod=not gerentes)


@bp.route("/autorizadores/excluidos/<int:excluida_id>/quitar", methods=["POST"])
@solo_quien_administra
def excluida_quitar(excluida_id: int):
    """La persona vuelve a entrar normal: sus próximas OC llegan a «Empleados nuevos por asignar». Lo ya rechazado
    no cambia."""
    p = db.session.get(PersonaExcluida, excluida_id)
    if p:
        persona = p.persona
        db.session.delete(p)
        db.session.commit()
        log.info("Persona quitada de Excluidos", extra={"evento": "contrasenas.excluida.quitada",
                                                        "datos": {"persona": persona}})
        flash(f"{persona} ya no está en Excluidos: sus próximas OC entrarán normal.", "success")
    return _volver("excluidos")


@bp.route("/autorizadores/agregar", methods=["POST"])
@solo_quien_administra
def autorizador_agregar():
    stod = views.fuente_stod_o_nada()
    gerentes = consulta.gerentes_stod(stod) if stod else []
    persona = " ".join((request.form.get("persona") or "").split())
    gerente = _gerente(request.form.get("gerente"), gerentes)
    pestana = request.form.get("pestana") or "mapeo"
    if not persona or not gerente:
        if not persona:
            flash("Escriba el nombre de la persona.", "danger")
        return _volver(pestana)
    if Autorizador.query.filter_by(persona=persona, gerente=gerente).first():
        flash(f"{persona} ya está asignada a {gerente}.", "danger")
        return _volver(pestana)
    db.session.add(Autorizador(persona=persona, gerente=gerente))
    log.info("Autorizador agregado", extra={"evento": "contrasenas.autorizador.agregado",
                                            "datos": {"persona": persona, "gerente": gerente}})
    flash(f"{persona} quedó asignada a {gerente}.", "success")
    _despues_de_guardar(stod)
    return _volver(pestana, abrir=gerente)


@bp.route("/autorizadores/<int:mapeo_id>/editar", methods=["POST"])
@solo_quien_administra
def autorizador_editar(mapeo_id: int):
    m = db.session.get(Autorizador, mapeo_id)
    if not m:
        return _volver()
    stod = views.fuente_stod_o_nada()
    gerentes = consulta.gerentes_stod(stod) if stod else []
    persona = " ".join((request.form.get("persona") or "").split()) or m.persona
    gerente = _gerente(request.form.get("gerente"), gerentes, actual=m.gerente)
    if not gerente:
        return _volver()
    repetida = Autorizador.query.filter(Autorizador.id != m.id, Autorizador.persona == persona,
                                        Autorizador.gerente == gerente).first()
    if repetida:
        flash(f"{persona} ya está asignada a {gerente}.", "danger")
        return _volver()
    antes = {"persona": m.persona, "gerente": m.gerente}
    m.persona, m.gerente = persona, gerente
    log.info("Autorizador modificado", extra={"evento": "contrasenas.autorizador.modificado",
                                              "datos": {"antes": antes, "despues": {"persona": persona, "gerente": gerente}}})
    flash("Asignación actualizada.", "success")
    _despues_de_guardar(stod)
    return _volver(abrir=gerente)


@bp.route("/autorizadores/<int:mapeo_id>/quitar", methods=["POST"])
@solo_quien_administra
def autorizador_quitar(mapeo_id: int):
    m = db.session.get(Autorizador, mapeo_id)
    if m:
        datos = {"persona": m.persona, "gerente": m.gerente}
        db.session.delete(m)
        db.session.commit()
        log.info("Autorizador quitado", extra={"evento": "contrasenas.autorizador.quitado", "datos": datos})
        flash(f"{datos['persona']} ya no está asignada a {datos['gerente']}.", "success")
        return _volver(abrir=datos["gerente"])
    return _volver()


@bp.route("/autorizadores/gerente/cambiar", methods=["POST"])
@solo_quien_administra
def gerente_cambiar():
    """Todas las personas de un gerente pasan a otro. Quien ya tenía también al nuevo no se duplica."""
    stod = views.fuente_stod_o_nada()
    gerentes = consulta.gerentes_stod(stod) if stod else []
    anterior = request.form.get("anterior") or ""
    nuevo = _gerente(request.form.get("nuevo"), gerentes)
    if not anterior or not nuevo:
        return _volver()
    ya_con_nuevo = {m.persona for m in Autorizador.query.filter_by(gerente=nuevo)}
    for m in Autorizador.query.filter_by(gerente=anterior).all():
        if m.persona in ya_con_nuevo:
            db.session.delete(m)
        else:
            m.gerente = nuevo
    log.info("Gerente reemplazado", extra={"evento": "contrasenas.gerente.reemplazado",
                                           "datos": {"anterior": anterior, "nuevo": nuevo}})
    flash(f"Gerente actualizado a {nuevo}.", "success")
    _despues_de_guardar(stod)
    return _volver(abrir=nuevo)


@bp.route("/autorizadores/gerente/quitar", methods=["POST"])
@solo_quien_administra
def gerente_quitar():
    gerente = request.form.get("gerente") or ""
    if gerente:
        personas = [m.persona for m in Autorizador.query.filter_by(gerente=gerente)]
        Autorizador.query.filter_by(gerente=gerente).delete()
        db.session.commit()
        log.info("Gerente quitado", extra={"evento": "contrasenas.gerente.quitado",
                                           "datos": {"gerente": gerente, "personas": personas}})
        flash(f"Se quitó a {gerente} y a sus {len(personas)} persona(s).", "success")
    return _volver()


@bp.route("/autorizadores/departamentos/agregar", methods=["POST"])
@solo_quien_administra
def departamento_agregar():
    """Gerente de las OC de un departamento, para quien tiene varios gerentes (ver reglas.gerente_por_departamento)."""
    stod = views.fuente_stod_o_nada()
    gerentes = consulta.gerentes_stod(stod) if stod else []
    departamento = " ".join((request.form.get("departamento") or "").split()).upper()[:150]
    gerente = _gerente(request.form.get("gerente"), gerentes)
    if not departamento or not gerente:
        if not departamento:
            flash("Escriba el departamento como aparece en la OC.", "danger")
        return _volver("departamentos")
    if any(reglas.normal(d.departamento) == reglas.normal(departamento) for d in DepartamentoGerente.query.all()):
        flash(f"El departamento {departamento} ya está registrado: cambie su gerente en la lista.", "danger")
        return _volver("departamentos")
    db.session.add(DepartamentoGerente(departamento=departamento, gerente=gerente, origen="manual",
                                       usuario=current_user.usuario_stod))
    db.session.commit()
    log.info("Departamento registrado", extra={"evento": "contrasenas.departamento.agregado",
                                               "datos": {"departamento": departamento, "gerente": gerente}})
    flash(f"Las OC de {departamento} irán a {gerente} cuando quien las hizo tenga varios gerentes.", "success")
    return _volver("departamentos")


@bp.route("/autorizadores/departamentos/<int:departamento_id>/editar", methods=["POST"])
@solo_quien_administra
def departamento_editar(departamento_id: int):
    d = db.session.get(DepartamentoGerente, departamento_id)
    if not d:
        return _volver("departamentos")
    stod = views.fuente_stod_o_nada()
    gerente = _gerente(request.form.get("gerente"), consulta.gerentes_stod(stod) if stod else [], actual=d.gerente)
    if gerente and gerente != d.gerente:
        antes, d.gerente, d.origen, d.usuario = d.gerente, gerente, "manual", current_user.usuario_stod
        db.session.commit()
        log.info("Gerente de departamento cambiado", extra={"evento": "contrasenas.departamento.modificado",
                                                            "datos": {"departamento": d.departamento, "antes": antes,
                                                                      "despues": gerente}})
        flash(f"{d.departamento}: ahora {gerente}.", "success")
    return _volver("departamentos")


@bp.route("/autorizadores/departamentos/<int:departamento_id>/quitar", methods=["POST"])
@solo_quien_administra
def departamento_quitar(departamento_id: int):
    d = db.session.get(DepartamentoGerente, departamento_id)
    if d:
        datos = {"departamento": d.departamento, "gerente": d.gerente}
        db.session.delete(d)
        db.session.commit()
        log.info("Departamento quitado", extra={"evento": "contrasenas.departamento.quitado", "datos": datos})
        flash(f"Se quitó {datos['departamento']}: sus OC volverán a pedir que se confirme el gerente.", "success")
    return _volver("departamentos")
