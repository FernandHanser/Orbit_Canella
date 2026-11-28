"""Administración: usuarios, permisos por módulo, catálogo, ejecuciones y logs.

El acceso exige rol de administrador (y el catálogo de módulos, superadministrador); lo
verifica ``autorizacion.controlar_acceso`` para todo el Blueprint ``admin``.
"""
from __future__ import annotations

from datetime import date

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user

from app.core import notificaciones
from app.core.catalogo import sincronizar_catalogo
from app.core.formularios import FormPrerregistro, FormUsuario
from app.core.identidad import IdentidadNoDisponible, normalizar_usuario, proveedor_identidad
from app.core.logs import NIVELES, buscar_logs, get_logger
from app.core.roles import NIVELES as NIVELES_MODULO
from app.core.roles import NIVELES_POR_CLAVE, ROLES_ASIGNABLES_WEB
from app.core.models import Ejecucion, Modulo, Notificacion, PermisoModulo, Usuario
from app.core.paginacion import POR_PAGINA, PaginaLista, pagina_actual
from app.core.peticiones import es_url_segura
from app.core.registro import registro
from app.extensions import db

bp = Blueprint("admin", __name__, url_prefix="/admin")
log = get_logger("core")

MAX_EVENTOS_LOGS = 5000  # tope de lectura de archivos por consulta
# Logs abre sin el DEBUG (arranque, registro de módulos): es ruido para quien busca qué pasó.
# Sigue disponible eligiendo «Todos» en el filtro (nivel=""), que es distinto de no mandar nivel.
NIVEL_LOGS_POR_DEFECTO = "INFO"


# --------------------------------------------------------------------------- utilidades

OPCIONES_NIVEL = (("", "Sin acceso"), *((n.clave, n.nombre) for n in NIVELES_MODULO))


def _avisar_resultado(usuario: Usuario, aviso) -> None:
    """Dice en pantalla a quién se avisó por correo (o por qué la persona no recibió el aviso)."""
    if aviso is None:
        return
    if not usuario.email:
        flash(f"{usuario.nombre_completo} no tiene correo en STOD: el aviso solo les llegó a los administradores.", "warning")
    elif current_app.config["NOTIFICACIONES_MODO"] != "apagado":
        flash(f"Aviso por correo en camino a {usuario.email}, con copia a los administradores. Si no sale, queda en «Avisos por correo».", "info")


def niveles_permitidos(modulo_id: str) -> tuple[str, ...]:
    """Niveles que se pueden asignar en el módulo: «Supervisa» solo si sus pantallas lo admiten."""
    definicion = registro().obtener(modulo_id)
    admite = definicion is not None and definicion.admite_supervision
    return tuple(n.clave for n in NIVELES_MODULO if admite or n.clave != "supervisa")


def _niveles_solicitados() -> dict[str, str]:
    """Módulo → nivel elegido en el formulario (campo ``nivel_<módulo>``; vacío = sin acceso)."""
    return {
        m.id: valor for m in Modulo.query.all()
        if (valor := request.form.get(f"nivel_{m.id}", "")) in NIVELES_POR_CLAVE
    }


def _aplicar_permisos(usuario: Usuario, solicitados: dict[str, str]) -> list[dict]:
    """Deja los permisos del usuario como en ``solicitados`` y devuelve los cambios hechos.

    Un nivel que el módulo no admite (Supervisa sin ``admite_supervision``) solo se respeta si ya
    lo tenía: así el formulario no lo ofrece, pero tampoco se pierde al guardar otra cosa.
    """
    actuales = {p.modulo_id: p for p in usuario.permisos}
    cambios = []
    for modulo_id, nivel in solicitados.items():
        permiso = actuales.get(modulo_id)
        if nivel not in niveles_permitidos(modulo_id) and not (permiso and permiso.nivel == nivel):
            continue
        if permiso is None:
            usuario.permisos.append(PermisoModulo(modulo_id=modulo_id, nivel=nivel, asignado_por_id=current_user.id))
            cambios.append({"modulo": modulo_id, "antes": None, "despues": nivel})
        elif permiso.nivel != nivel:
            cambios.append({"modulo": modulo_id, "antes": permiso.nivel, "despues": nivel})
            permiso.nivel = nivel
    for modulo_id, permiso in actuales.items():
        if modulo_id not in solicitados:
            usuario.permisos.remove(permiso)
            cambios.append({"modulo": modulo_id, "antes": permiso.nivel, "despues": None})
    return cambios


def _registrar_cambios_permisos(usuario: Usuario, cambios: list[dict]) -> None:
    for c in cambios:
        if c["antes"] is None:
            mensaje, evento = "Acceso a módulo asignado", "admin.permiso_asignado"
        elif c["despues"] is None:
            mensaje, evento = "Acceso a módulo retirado", "admin.permiso_retirado"
        else:
            mensaje, evento = "Nivel en módulo cambiado", "admin.permiso_nivel"
        log.info(mensaje, extra={"evento": evento, "datos": {"usuario_objetivo": usuario.usuario_stod, **c}})


def _nombres_modulos() -> dict[str, str]:
    """Identificador → nombre visible, para que Ejecuciones y Logs digan «Corte de caja diario» como
    el menú y no ``corte_caja``. Incluye los módulos que ya no tienen código (quedan en el catálogo)."""
    nombres = {"core": "Hub"}
    nombres.update({m.id: m.nombre for m in Modulo.query.all()})
    nombres.update({d.id: d.nombre for d in registro().todos()})
    return nombres


# «Volver» regresa a la lista tal como se dejó (filtros y página), no a su primera página.
# Cada lista recuerda en la sesión su última dirección; el detalle la usa para su botón.
LISTAS = {"usuarios": "admin.usuarios", "ejecuciones": "admin.ejecuciones", "avisos": "admin.avisos"}


def _recordar_lista(clave: str) -> None:
    session[f"lista_{clave}"] = request.full_path.rstrip("?")


def url_volver(clave: str) -> str:
    base = url_for(LISTAS[clave])
    guardada = session.get(f"lista_{clave}")
    if guardada and es_url_segura(guardada) and guardada.split("?", 1)[0] == base:
        return guardada
    return base


@bp.context_processor
def _contexto_admin():
    return {"url_volver": url_volver, "niveles_permitidos": niveles_permitidos, "NIVELES_MODULO": NIVELES_MODULO,
            "OPCIONES_NIVEL": OPCIONES_NIVEL, "NIVELES_POR_CLAVE": NIVELES_POR_CLAVE}


# Reglas de la jerarquía (el superadministrador solo se asigna por consola):
def puede_editar(objetivo: Usuario) -> bool:
    """Los administradores no editan al superadministrador."""
    return current_user.es_superadmin or not objetivo.es_superadmin


def puede_cambiar_estado(objetivo: Usuario) -> bool:
    """Nadie se deshabilita a sí mismo ni al superadministrador; solo el superadministrador
    deshabilita administradores."""
    if objetivo.id == current_user.id or objetivo.es_superadmin:
        return False
    return current_user.es_superadmin or objetivo.rol == Usuario.ROL_USUARIO


def puede_asignar_rol() -> bool:
    """Solo el superadministrador elige el rol al registrar; un administrador registra usuarios."""
    return current_user.es_superadmin


def puede_cambiar_rol(objetivo: Usuario) -> bool:
    """Solo el superadministrador nombra o quita administradores."""
    return current_user.es_superadmin and objetivo.id != current_user.id and not objetivo.es_superadmin


# --------------------------------------------------------------------------- usuarios

@bp.route("/usuarios")
def usuarios():
    _recordar_lista("usuarios")
    modulo = request.args.get("modulo") or None
    nivel = request.args.get("nivel") if request.args.get("nivel") in NIVELES_POR_CLAVE else None
    consulta = Usuario.query
    if modulo or nivel:
        # Nivel efectivo (Usuario.nivel_en): un Administrador del hub administra sus módulos, sea cual
        # sea el nivel guardado, así que cuenta como «administra» y no como lo que diga la fila.
        es_admin_hub = Usuario.rol.in_([Usuario.ROL_ADMIN, Usuario.ROL_SUPERADMIN])
        condiciones = []
        if modulo:
            condiciones.append(PermisoModulo.modulo_id == modulo)
        if nivel == "administra":
            condiciones.append(db.or_(PermisoModulo.nivel == "administra", es_admin_hub))
        elif nivel:
            condiciones.append(db.and_(PermisoModulo.nivel == nivel, db.not_(es_admin_hub)))
        consulta = consulta.filter(Usuario.permisos.any(db.and_(*condiciones)))
    pagina = consulta.order_by(Usuario.usuario_stod).paginate(page=pagina_actual(), per_page=POR_PAGINA, error_out=False)
    return render_template("admin/usuarios.html", usuarios=pagina.items, paginacion=pagina,
                           modulos=Modulo.query.order_by(Modulo.nombre).all(), filtro={"modulo": modulo, "nivel": nivel})


@bp.route("/usuarios/nuevo", methods=["GET", "POST"])
def usuario_nuevo():
    """Prerregistro: permite asignar módulos a alguien antes de su primer ingreso."""
    form = FormPrerregistro()
    modulos = Modulo.query.order_by(Modulo.nombre).all()
    seleccionados = _niveles_solicitados()
    if form.validate_on_submit():
        clave = normalizar_usuario(form.usuario_stod.data)
        identidad = None
        if Usuario.query.filter_by(usuario_stod=clave).first():
            form.usuario_stod.errors.append("Ese usuario ya está registrado en ORBIT Canella.")
        else:
            try:
                identidad = proveedor_identidad().consultar(clave)
            except IdentidadNoDisponible:
                form.usuario_stod.errors.append("No se pudo consultar STOD. Intenta de nuevo en unos minutos.")
            else:
                if identidad is None:
                    form.usuario_stod.errors.append("Ese usuario no existe en STOD.")
        if identidad is not None:
            rol = request.form.get("rol")
            if not puede_asignar_rol() or rol not in {r.clave for r in ROLES_ASIGNABLES_WEB}:
                rol = Usuario.ROL_USUARIO
            usuario = Usuario(
                usuario_stod=clave, stod_user_id=identidad.user_id, nombre=identidad.nombre_visible,
                email=identidad.email, rol=rol, activo=True,
                nombres=form.nombres.data, apellidos=form.apellidos.data,
            )
            db.session.add(usuario)
            cambios_permisos = _aplicar_permisos(usuario, seleccionados)
            db.session.flush()   # el aviso guarda el id de la persona
            aviso = notificaciones.preparar("registrado", usuario, autor=current_user)
            db.session.commit()
            notificaciones.despachar(aviso)
            log.info("Usuario prerregistrado", extra={"evento": "admin.usuario_prerregistrado", "datos": {
                "usuario_objetivo": clave, "rol": rol, "nombre": usuario.nombre_completo}})
            _registrar_cambios_permisos(usuario, cambios_permisos)
            if identidad.activo:
                flash(f"{usuario.nombre_completo} ({clave}) registrado.", "success")
            else:
                flash(f"{usuario.nombre_completo} ({clave}) registrado. Atención: está inactivo o bloqueado en STOD y no podrá entrar hasta que lo activen allá.", "warning")
            _avisar_resultado(usuario, aviso)
            return redirect(url_for("admin.usuario_editar", usuario_id=usuario.id))
    return render_template(
        "admin/usuario_form.html", form=form, usuario=None, modulos=modulos, seleccionados=seleccionados, registro=registro(),
        puede_cambiar_rol=puede_asignar_rol(), rol_actual=request.form.get("rol", Usuario.ROL_USUARIO),
    )


@bp.route("/usuarios/<int:usuario_id>", methods=["GET", "POST"])
def usuario_editar(usuario_id: int):
    usuario = db.session.get(Usuario, usuario_id) or abort(404)
    if not puede_editar(usuario):
        abort(403)
    form = FormUsuario(obj=usuario)
    modulos = Modulo.query.order_by(Modulo.nombre).all()
    seleccionados = _niveles_solicitados() if request.method == "POST" else {p.modulo_id: p.nivel for p in usuario.permisos}

    if form.validate_on_submit():
        cambios = {}
        if (form.nombres.data, form.apellidos.data) != (usuario.nombres, usuario.apellidos):
            usuario.nombres, usuario.apellidos = form.nombres.data, form.apellidos.data
            cambios["nombre"] = usuario.nombre_completo
        if puede_cambiar_estado(usuario) and usuario.activo != form.activo.data:
            usuario.activo = form.activo.data
            cambios["activo"] = usuario.activo
        rol = request.form.get("rol")
        if puede_cambiar_rol(usuario) and rol in {r.clave for r in ROLES_ASIGNABLES_WEB} and rol != usuario.rol:
            usuario.rol = rol
            cambios["rol"] = rol
        if cambios.get("activo") is False or "rol" in cambios:
            usuario.invalidar_sesiones()
        cambios_permisos = _aplicar_permisos(usuario, seleccionados)
        if cambios.get("activo") is False:
            aviso = notificaciones.preparar("deshabilitado", usuario, autor=current_user)
        else:
            aviso = notificaciones.preparar("accesos", usuario, notificaciones.describir(cambios_permisos, cambios),
                                            autor=current_user)
        db.session.commit()
        notificaciones.despachar(aviso)
        if cambios:
            log.info("Usuario actualizado", extra={"evento": "admin.usuario_actualizado", "datos": {"usuario_objetivo": usuario.usuario_stod, "cambios": cambios}})
        _registrar_cambios_permisos(usuario, cambios_permisos)
        flash("Cambios guardados.", "success")
        _avisar_resultado(usuario, aviso)
        return redirect(url_for("admin.usuario_editar", usuario_id=usuario.id))

    return render_template(
        "admin/usuario_form.html", form=form, usuario=usuario, modulos=modulos, seleccionados=seleccionados, registro=registro(),
        puede_cambiar_estado=puede_cambiar_estado(usuario), puede_cambiar_rol=puede_cambiar_rol(usuario), rol_actual=usuario.rol,
    )


# --------------------------------------------------------------------------- avisos por correo

@bp.route("/avisos")
def avisos():
    """Historial de avisos por correo (HUB_NOTIFICACIONES): qué se avisó, a quién y si salió."""
    from app.core.notificaciones import ASUNTOS

    _recordar_lista("avisos")
    filtro = {
        "estado": request.args.get("estado") if request.args.get("estado") in Notificacion.ESTADOS else None,
        "evento": request.args.get("evento") if request.args.get("evento") in ASUNTOS else None,
        "texto": (request.args.get("texto") or "").strip(),
        "usuario_id": request.args.get("usuario_id", type=int),
    }
    consulta = Notificacion.query
    if filtro["estado"]:
        consulta = consulta.filter_by(estado=filtro["estado"])
    if filtro["evento"]:
        consulta = consulta.filter_by(evento=filtro["evento"])
    if filtro["usuario_id"]:
        consulta = consulta.filter_by(usuario_id=filtro["usuario_id"])
    if filtro["texto"]:
        patron = f"%{filtro['texto'].lower()}%"
        consulta = consulta.filter(db.or_(db.func.lower(Notificacion.para).like(patron), db.func.lower(Notificacion.cc).like(patron)))
    pagina = consulta.order_by(Notificacion.creado_en.desc(), Notificacion.id.desc()).paginate(
        page=pagina_actual(), per_page=POR_PAGINA, error_out=False)
    persona = db.session.get(Usuario, filtro["usuario_id"]) if filtro["usuario_id"] else None
    return render_template("admin/avisos.html", avisos=pagina.items, paginacion=pagina, filtro=filtro, asuntos=ASUNTOS,
                           estados=Notificacion.ESTADOS, persona=persona)


@bp.route("/avisos/<int:aviso_id>")
def aviso_detalle(aviso_id: int):
    aviso = db.session.get(Notificacion, aviso_id) or abort(404)
    return render_template("admin/aviso_detalle.html", aviso=aviso)


@bp.route("/avisos/<int:aviso_id>/correo")
def aviso_correo(aviso_id: int):
    """El correo tal como salió (el logo, que va incrustado, se toma del servidor)."""
    aviso = db.session.get(Notificacion, aviso_id) or abort(404)
    return aviso.html.replace("cid:logo-orbit", url_for("static", filename="img/logo_canella_blanco.png"))


@bp.route("/avisos/<int:aviso_id>/reintentar", methods=["POST"])
def aviso_reintentar(aviso_id: int):
    """Vuelve a enviar ahora un aviso que no salió (y espera el resultado para decirlo en pantalla)."""
    aviso = db.session.get(Notificacion, aviso_id) or abort(404)
    if aviso.estado not in ("pendiente", "fallida"):
        flash("Ese aviso no está pendiente: no hay nada que reintentar.", "info")
    else:
        aviso.estado = "pendiente"
        if notificaciones.enviar(aviso):
            flash(f"Aviso enviado a {aviso.para}.", "success")
        else:
            flash(f"Sigue sin salir: {aviso.error}", "danger")
    return redirect(url_for("admin.aviso_detalle", aviso_id=aviso.id))


@bp.route("/notificaciones/vista-previa")
def notificacion_vista_previa():
    """El aviso por correo tal como se verá, con datos de muestra (no se envía nada)."""
    from app.core.notificaciones import ASUNTOS, ejemplo

    evento = request.args.get("evento") if request.args.get("evento") in ASUNTOS else "accesos"
    html = render_template("correo/aviso.html", **ejemplo(evento))
    # En el correo el logo va incrustado (cid); en el navegador se toma del servidor.
    return html.replace("cid:logo-orbit", url_for("static", filename="img/logo_canella_blanco.png"))


# --------------------------------------------------------------------------- módulos

@bp.route("/modulos")
def modulos():
    catalogo = {m.id: m for m in Modulo.query.all()}
    registrados = {d.id: d for d in registro().todos()}
    ids = sorted(set(catalogo) | set(registrados), key=lambda i: (catalogo.get(i) or registrados.get(i)).nombre.lower())
    usuarios_por_modulo = dict(
        db.session.query(PermisoModulo.modulo_id, db.func.count(PermisoModulo.usuario_id)).group_by(PermisoModulo.modulo_id).all()
    )
    filas = [
        {"id": i, "catalogo": catalogo.get(i), "definicion": registrados.get(i), "usuarios": usuarios_por_modulo.get(i, 0)}
        for i in ids
    ]
    return render_template("admin/modulos.html", filas=filas)


@bp.route("/modulos/sincronizar", methods=["POST"])
def modulos_sincronizar():
    resultado = sincronizar_catalogo()
    flash(f"Catálogo sincronizado. Nuevos: {len(resultado['creados'])}; actualizados: {len(resultado['actualizados'])}.", "success")
    return redirect(url_for("admin.modulos"))


@bp.route("/modulos/<modulo_id>/estado", methods=["POST"])
def modulo_estado(modulo_id: str):
    modulo = db.session.get(Modulo, modulo_id) or abort(404)
    modulo.activo = request.form.get("activo") == "1"
    db.session.commit()
    evento = "admin.modulo_habilitado" if modulo.activo else "admin.modulo_deshabilitado"
    log.info("Estado de módulo actualizado", extra={"evento": evento, "datos": {"modulo": modulo.id}})
    flash(f"Módulo «{modulo.nombre}» {'habilitado' if modulo.activo else 'deshabilitado'}.", "success")
    return redirect(url_for("admin.modulos"))


# --------------------------------------------------------------------------- ejecuciones y logs

@bp.route("/ejecuciones")
def ejecuciones():
    _recordar_lista("ejecuciones")
    modulo = request.args.get("modulo") or None
    estado = request.args.get("estado") or None
    consulta = Ejecucion.query
    if modulo:
        consulta = consulta.filter_by(modulo_id=modulo)
    if estado is None:
        # Por defecto se ocultan las corridas sin nada que procesar; "todas" las incluye.
        consulta = consulta.filter(Ejecucion.estado != "sin_cambios")
    elif estado != "todas":
        consulta = consulta.filter_by(estado=estado)
    pagina = consulta.order_by(Ejecucion.inicio.desc()).paginate(page=pagina_actual(), per_page=POR_PAGINA, error_out=False)
    return render_template(
        "admin/ejecuciones.html", ejecuciones=pagina.items, paginacion=pagina, modulos=Modulo.query.order_by(Modulo.nombre).all(),
        estados=Ejecucion.ESTADOS, filtro={"modulo": modulo, "estado": estado}, nombres_modulos=_nombres_modulos(),
    )


@bp.route("/ejecuciones/<ejecucion_id>")
def ejecucion_detalle(ejecucion_id: str):
    ejecucion = db.session.get(Ejecucion, ejecucion_id)
    if ejecucion is None:
        # Las ejecuciones «sin cambios» antiguas se purgan; sus eventos pueden seguir en los logs.
        flash("Esa ejecución ya no está registrada; se muestran los eventos que quedan de ella.", "info")
        return redirect(url_for("admin.logs", ejecucion_id=ejecucion_id, nivel="", dias=current_app.config["LOG_RETENCION_DIAS"]))
    # Se buscan los logs desde el día en que empezó (hasta donde alcance la retención), no solo el último mes.
    retencion = current_app.config["LOG_RETENCION_DIAS"]
    dias = min((date.today() - ejecucion.inicio.date()).days + 2, retencion)
    eventos = buscar_logs(current_app.config["LOG_DIR"], ejecucion_id=ejecucion.id, dias=dias, limite=1000)
    return render_template("admin/ejecucion_detalle.html", ejecucion=ejecucion, eventos=list(reversed(eventos)),
                           nombres_modulos=_nombres_modulos())


@bp.route("/logs")
def logs():
    filtro = {
        "modulo": request.args.get("modulo") or None,
        "ejecucion_id": (request.args.get("ejecucion_id") or "").strip() or None,
        "nivel_minimo": request.args.get("nivel", NIVEL_LOGS_POR_DEFECTO) or None,
        "usuario": (request.args.get("usuario") or "").strip() or None,
        "texto": (request.args.get("texto") or "").strip() or None,
        "dias": request.args.get("dias", default=1, type=int),
    }
    filtro["dias"] = min(max(filtro["dias"], 1), current_app.config["LOG_RETENCION_DIAS"])
    eventos = buscar_logs(current_app.config["LOG_DIR"], limite=MAX_EVENTOS_LOGS, **filtro)
    pagina = PaginaLista(eventos, pagina_actual(), POR_PAGINA)
    nombres = _nombres_modulos()
    # El hub primero; después los módulos por nombre, como en el menú.
    modulos_ids = ["core"] + sorted((i for i in nombres if i != "core"), key=lambda i: nombres[i].lower())
    return render_template("admin/logs.html", eventos=pagina.items, paginacion=pagina, tope=MAX_EVENTOS_LOGS, filtro=filtro,
                           niveles=NIVELES, modulos_ids=modulos_ids, nombres_modulos=nombres)
