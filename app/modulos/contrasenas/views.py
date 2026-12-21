"""Pantallas del módulo Contraseñas de pago (solo lectura).

El núcleo verifica sesión y permiso del módulo antes de cualquier ruta de este Blueprint.
"""
from flask import Blueprint, abort, jsonify, render_template, request, url_for

from app.core.logs import get_logger
from app.extensions import db

from . import configuracion, consulta, reglas
from .models import Solicitud
from .stod import StodPruebas

bp = Blueprint("contrasenas", __name__, template_folder="templates",
               static_folder="static", static_url_path="/static")
log = get_logger("contrasenas")


# Los PDF y archivos del módulo se muestran dentro de sus propias páginas (visor del detalle e impresión sin salir de
# la lista, como el prototipo): solo desde el mismo origen. El resto del hub sigue sin poder mostrarse en un marco.
_CSP_MARCO = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; "
              "font-src 'self'; connect-src 'self'; frame-ancestors 'self'; form-action 'self'; base-uri 'self'; "
              "object-src 'none'")


def en_marco(respuesta):
    respuesta.headers["X-Frame-Options"] = "SAMEORIGIN"
    respuesta.headers["Content-Security-Policy"] = _CSP_MARCO
    return respuesta


def hojas_json(hojas: list[dict], miniatura) -> list[dict]:
    """Hojas del paquete para el selector: ``miniatura(n)`` da la dirección de la imagen de la hoja n."""
    return [{"n": n, "tipo": h["tipo"], "documento": h["nombre"], "pagina": h["i"] + 1, "de": h["total"],
             "oc": h.get("oc"), "grupo": h.get("grupo"), "clave": f"{h['nombre']}#{h['i']}", "miniatura": miniatura(n)}
            for n, h in enumerate(hojas, 1)]


def fuente_stod() -> StodPruebas:
    return StodPruebas(configuracion.leer())


@bp.route("/")
def inicio():
    hoy = reglas.hoy_guatemala()
    # Tesorería trabaja sobre las aceptadas: es lo que abre la lista si no se eligió estado. «Todas» llega como
    # estado vacío, así que sigue mostrando todas.
    args = request.args if "estado" in request.args else {**request.args.to_dict(), "estado": "Aceptada"}
    p = consulta.pantalla(args, hoy=hoy, obtener_stod=fuente_stod)
    # Registro de quién consulta qué (spec 001, RF-18): con los valores que de verdad se aplicaron. La actualización
    # automática de la lista (cada 3 s, spec 006) no es una consulta nueva: no se anota.
    if request.headers.get("X-Contrasenas-Refresco") != "1":
        log.info("Lista de solicitudes consultada", extra={"evento": "contrasenas.lista.consultada", "datos": {
            "desde": p.desde.isoformat(), "hasta": p.hasta.isoformat(), "estado": p.estado,
            "gerente": p.gerente["codigo"] if p.gerente else None, "oc": p.oc, "pagina": p.pagina.page}})
    filas = [{
        "s": s,
        "hora": reglas.a_hora_local(s.recibido),
        "paso_de_dia": reglas.dia_en_lista(s, hoy) > reglas.dia_de_llegada(s.recibido),
        "insignia": reglas.insignia_contrasena(s.estado_contrasena, s.propuesta, s.validacion),
        "numero": reglas.numero_contrasena(s.validacion),
    } for s in p.pagina.items]
    return render_template("contrasenas/inicio.html", p=p, filas=filas, hoy=hoy, volver=request.full_path,
                           pestana="solicitudes")


@bp.route("/solicitudes/<int:solicitud_id>")
def detalle(solicitud_id: int):
    s = db.session.get(Solicitud, solicitud_id) or abort(404)
    # Registro de quién abre cada solicitud: el detalle trae montos, facturas y proveedor (spec 001, RF-17).
    log.info("Solicitud consultada", extra={"evento": "contrasenas.solicitud.consultada",
                                            "datos": {"solicitud_id": s.id}})
    inicio_modulo = url_for("contrasenas.inicio")
    propuesta, validacion = reglas.json_cargar(s.propuesta), reglas.json_cargar(s.validacion)
    from . import documentos
    try:
        # El visor deja fuera el comprobante interno y el correo guardado, como el prototipo
        archivos = [n for n in (documentos.archivos(s) if s.carpeta else [])
                    if "Comprobante_STOD" not in n and not n.lower().endswith(".eml")]
    except documentos.CarpetaNoDisponible:
        archivos = []
    return render_template(
        "contrasenas/detalle.html", s=s, hora=reglas.a_hora_local(s.recibido),
        propuesta=propuesta, propuesta_ilegible=bool(s.propuesta) and propuesta is None,
        validacion=validacion, validacion_ilegible=bool(s.validacion) and validacion is None,
        insignia=reglas.insignia_contrasena(s.estado_contrasena, s.propuesta, s.validacion),
        numero=reglas.numero_contrasena(s.validacion), nivel_alerta=reglas.nivel_alerta,
        gerente=consulta.gerente_del_detalle(s, fuente_stod),
        fecha=reglas.fecha_legible, v=consulta.datos_del_detalle(s, propuesta, validacion, fuente_stod_o_nada),
        archivos=archivos,
        # CONTADO u 8 días: nunca se emite sola. Se calcula al mostrar, así lo ven también las ya guardadas
        condicion_manual=reglas.condiciones_manuales(propuesta) if s.estado_contrasena in ("PENDIENTE", "ERROR") else [],
        motivo_manual=reglas.motivo_emision_manual(s.estado_contrasena, s.propuesta, s.validacion),
        volver=reglas.volver_seguro(request.args.get("volver"), inicio_modulo, inicio_modulo))

@bp.route("/control-correos")
def control_correos():
    c = consulta.control(request.args, hoy=reglas.hoy_guatemala())
    log.info("Control de correos consultado", extra={"evento": "contrasenas.control.consultado",
                                                     "datos": {"mes": c["mes_valor"], "dia": c["dia"], "estado": c["estado"]}})
    return render_template("contrasenas/control.html", c=c, pestana="control")


@bp.route("/reporte-gerentes")
def reporte_gerentes():
    r = consulta.reporte(request.args, hoy=reglas.hoy_guatemala(), obtener_stod=fuente_stod)
    log.info("Reporte por gerente consultado", extra={"evento": "contrasenas.reporte.consultado", "datos": {
        "empresa": r["id_empresa"], "desde": r["desde"].isoformat(), "hasta": r["hasta"].isoformat(), "moneda": r["moneda"]}})
    return render_template("contrasenas/reporte.html", r=r, pestana="reporte",
                           r_usuario_robot=_usuario_robot())


def _usuario_robot() -> str:
    try:
        return configuracion.leer().usuario_robot.upper()
    except configuracion.ConfiguracionIncompleta:
        return "ROBOT_STOD"


def fuente_stod_o_nada():
    """STOD de pruebas, o ``None`` si falta su configuración (las pantallas siguen funcionando sin él)."""
    try:
        return fuente_stod()
    except configuracion.ConfiguracionIncompleta:
        return None


def fuente_grabador():
    """Escritura en STOD de pruebas (cambiar autorizador y anular). Lanza ConfiguracionIncompleta si falta."""
    from .stod_escritura import GrabadorStodPruebas
    return GrabadorStodPruebas(configuracion.leer())


def fuente_crystal():
    """PDF con los formatos Crystal de STOD de pruebas. Lanza ConfiguracionIncompleta si falta."""
    from .crystal import CrystalStod
    return CrystalStod(configuracion.leer(), configuracion.leer_crystal())


def generar_pdf_oficial(s: Solicitud, reutilizar: bool = True) -> str | None:
    """Genera el PDF oficial de la contraseña; devuelve el motivo si no se pudo (la contraseña sigue grabada)."""
    from . import documentos
    from .crystal import CrystalNoDisponible
    try:
        documentos.pdf_oficial(s, fuente_crystal, reutilizar)
    except (CrystalNoDisponible, configuracion.ConfiguracionIncompleta) as exc:
        return str(exc)
    except Exception:
        log.exception("No se generó el PDF oficial", extra={"evento": "contrasenas.crystal.error",
                                                            "datos": {"solicitud_id": s.id}})
        return "Crystal no respondió."
    return None


@bp.route("/solicitudes/<int:solicitud_id>/contrasena.pdf")
def contrasena_oficial(solicitud_id: int):
    """PDF oficial de la contraseña grabada: el que se generó al aceptar o, si no está, uno nuevo."""
    from flask import send_file
    from . import documentos
    from .crystal import CrystalNoDisponible
    s = db.session.get(Solicitud, solicitud_id) or abort(404)
    if s.estado_contrasena != "GENERADA":
        return "Esta contraseña todavía no está grabada en STOD.", 404
    try:
        ruta = documentos.pdf_oficial(s, fuente_crystal)
    except (CrystalNoDisponible, configuracion.ConfiguracionIncompleta) as exc:
        return f"No se pudo generar el PDF de la contraseña: {exc}", 503
    log.info("Contraseña oficial abierta", extra={"evento": "contrasenas.documentos.contrasena_oficial",
                                                  "datos": {"solicitud_id": s.id}})
    return en_marco(send_file(ruta, mimetype="application/pdf", download_name=ruta.name, max_age=0))


@bp.route("/reporte-gerentes/reporte.pdf")
def reporte_gerentes_pdf():
    """Reporte por gerente con el formato de STOD (una hoja por gerente); con ``autorizador`` solo ese gerente."""
    import tempfile
    from pathlib import Path
    from flask import send_file
    from .crystal import CrystalNoDisponible
    desde, hasta = reglas.rango(request.args.get("desde"), request.args.get("hasta"), reglas.hoy_guatemala())
    moneda = "$" if request.args.get("moneda") in ("$", "USD") else "Q"
    id_empresa = request.args.get("empresa", 1, type=int)
    autorizador = request.args.get("autorizador", 0, type=int)
    nombre = f"Reporte_{'USD' if moneda == '$' else 'Q'}_{id_empresa}_{desde}_{hasta}_{autorizador}.pdf"
    try:
        ruta = fuente_crystal().reporte_diario(moneda, desde, hasta, autorizador, id_empresa, _usuario_robot(),
                                               Path(tempfile.gettempdir()) / "orbit_contrasenas_reportes" / nombre)
    except (CrystalNoDisponible, configuracion.ConfiguracionIncompleta) as exc:
        return f"No se pudo generar el reporte: {exc}", 503
    log.info("Reporte por gerente impreso", extra={"evento": "contrasenas.reporte.pdf", "datos": {
        "empresa": id_empresa, "desde": desde.isoformat(), "hasta": hasta.isoformat(), "moneda": moneda,
        "autorizador": autorizador}})
    return en_marco(send_file(ruta, mimetype="application/pdf", download_name=nombre, max_age=0))


# ---------------------------------------------------------------- documentos e impresión (spec 004, RF-13 a RF-20)

def _documentos_de(solicitud_id: int):
    return db.session.get(Solicitud, solicitud_id) or abort(404)


def _compaginar() -> bool:
    return request.args.get("compaginar", "1") != "0"


@bp.route("/solicitudes/<int:solicitud_id>/documentos")
def documentos_solicitud(solicitud_id: int):
    from . import documentos
    s = _documentos_de(solicitud_id)
    log.info("Documentos consultados", extra={"evento": "contrasenas.documentos.consultados",
                                              "datos": {"solicitud_id": s.id}})
    compaginar = _compaginar()
    falla_crystal = generar_pdf_oficial(s) if s.estado_contrasena == "GENERADA" and s.carpeta else None
    try:
        lista = documentos.archivos(s)
        hojas, avisos = documentos.paquete(s, compaginar)
        error = None
        if falla_crystal:
            avisos.append(f"No se pudo generar el PDF de la contraseña: {falla_crystal}")
    except documentos.CarpetaNoDisponible as exc:
        lista, hojas, avisos, error = [], [], [], str(exc)
    inicio_modulo = url_for("contrasenas.inicio")
    return render_template("contrasenas/documentos.html", s=s, archivos=lista, hojas=hojas, avisos=avisos, error=error,
                           compaginar=compaginar, nota_pt=documentos.NOTA_PT,
                           volver=reglas.volver_seguro(request.args.get("volver"), inicio_modulo, inicio_modulo))


@bp.route("/solicitudes/<int:solicitud_id>/archivos/<path:nombre>")
def archivo_solicitud(solicitud_id: int, nombre: str):
    from flask import send_file
    from . import documentos
    s = _documentos_de(solicitud_id)
    try:
        ruta = documentos.ruta_archivo(s, nombre)
    except documentos.CarpetaNoDisponible:
        ruta = None
    if not ruta:
        abort(404)
    log.info("Archivo abierto", extra={"evento": "contrasenas.documentos.archivo",
                                       "datos": {"solicitud_id": s.id, "archivo": nombre}})
    return en_marco(send_file(ruta, as_attachment=request.args.get("descargar") == "1", download_name=ruta.name, max_age=0))


@bp.route("/solicitudes/<int:solicitud_id>/archivos.json")
def archivos_json(solicitud_id: int):
    """Archivos del trámite para la ventana del ojo en la lista (como /api/archivos del prototipo)."""
    from . import documentos
    s = _documentos_de(solicitud_id)
    try:
        lista = documentos.archivos(s)
    except documentos.CarpetaNoDisponible as exc:
        return jsonify(error=str(exc), archivos=[])
    log.info("Archivos consultados", extra={"evento": "contrasenas.documentos.archivos", "datos": {"solicitud_id": s.id}})
    return jsonify(archivos=[{"nombre": n, "url": url_for("contrasenas.archivo_solicitud", solicitud_id=s.id, nombre=n)}
                             for n in lista])


@bp.route("/solicitudes/<int:solicitud_id>/paquete.json")
def paquete_json(solicitud_id: int):
    """Hojas del paquete para el selector de hojas (ventana de la lista y del detalle)."""
    from . import documentos
    s = _documentos_de(solicitud_id)
    compaginar = _compaginar()
    try:
        hojas, avisos = documentos.paquete(s, compaginar)
    except documentos.CarpetaNoDisponible as exc:
        return jsonify(error=str(exc), hojas=[])
    c = "1" if compaginar else "0"
    return jsonify(avisos=avisos, pdf=url_for("contrasenas.paquete_pdf", solicitud_id=s.id, compaginar=c), hojas=hojas_json(
        hojas, lambda n: url_for("contrasenas.paquete_miniatura", solicitud_id=s.id, n=n, compaginar=c)))


def _marcar_impreso(s: Solicitud, con_contrasena: bool) -> None:
    """La lista muestra «Impreso» (Tesorería, 17/12/2026) y, si entre lo impreso va la contraseña generada, pinta la
    fila de amarillo (18/12/2026). Si no se puede anotar, la impresión sale igual."""
    from datetime import datetime, timezone
    from flask_login import current_user
    try:
        s.impreso_en = reglas.a_hora_local(datetime.now(timezone.utc).replace(tzinfo=None))
        s.impreso_por = current_user.usuario_stod
        if con_contrasena:
            s.paquete_impreso_en = s.impreso_en
        db.session.commit()
    except Exception:
        db.session.rollback()
        log.exception("No se anotó la impresión", extra={"evento": "contrasenas.documentos.impreso_sin_anotar",
                                                         "datos": {"solicitud_id": s.id}})


@bp.route("/solicitudes/<int:solicitud_id>/paquete.pdf")
def paquete_pdf(solicitud_id: int):
    from flask import Response
    from . import documentos
    s = _documentos_de(solicitud_id)
    try:
        hojas, _ = documentos.paquete(s, _compaginar())
        if not hojas:
            return "No hay hojas para imprimir en esta solicitud.", 404
        elegidas = documentos.paginas_elegidas(request.args.get("paginas"), len(hojas))
        notas = documentos.notas_elegidas(request.args.get("notas"))
    except documentos.CarpetaNoDisponible as exc:
        return str(exc), 404
    except ValueError as exc:
        return str(exc), 400
    pdf = documentos.armar_pdf(hojas, elegidas, notas)
    log.info("Paquete impreso", extra={"evento": "contrasenas.documentos.paquete", "datos": {
        "solicitud_id": s.id, "hojas": [n + 1 for n in elegidas], "con_notas": sorted(notas)}})
    if s.estado == "Aceptada":
        # Amarillo si va la hoja de la contraseña oficial (sin generar, el paquete no la trae). No se exigen todas las
        # hojas: Tesorería deja fuera las que sobran, como las hojas en blanco de una OC (N.º 103 del 19/12/2026)
        _marcar_impreso(s, any(hojas[n].get("tipo") == "Contraseña" for n in elegidas))
    return en_marco(Response(pdf, mimetype="application/pdf",
                             headers={"Content-Disposition": f'inline; filename="Paquete_{s.id}.pdf"',
                                      "Cache-Control": "no-store"}))


@bp.route("/solicitudes/<int:solicitud_id>/paquete/<int:n>.png")
def paquete_miniatura(solicitud_id: int, n: int):
    from flask import Response
    from . import documentos
    s = _documentos_de(solicitud_id)
    try:
        hojas, _ = documentos.paquete(s, _compaginar())
    except documentos.CarpetaNoDisponible:
        abort(404)
    if not 1 <= n <= len(hojas):
        abort(404)
    return Response(documentos.miniatura(hojas[n - 1], grande=request.args.get("grande") == "1"), mimetype="image/png")
