"""Pantallas: buscar la llamada, visor de páginas, generar el paquete, descargarlo y enviarlo.

Sin decoradores de seguridad: el núcleo exige sesión y el permiso del módulo en todas las rutas
(incluidas las imágenes de las páginas, que contienen datos personales; CA-08).
"""
from __future__ import annotations

import time
from datetime import date, datetime, timezone
from datetime import time as dt_time
from urllib.parse import quote

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.core.logs import get_logger
from app.core.paginacion import POR_PAGINA, PaginaLista, pagina_actual
from app.core.permisos import puede_administrar
from app.extensions import db

from . import configuracion, documentos, panorama, reglas, servicios
from . import sellos as sellos_pdf
from .envio import CorreoNoEnviado
from .models import Paquete
from .sap import SapNoDisponible

bp = Blueprint("expedientes_seguros", __name__, template_folder="templates",
               static_folder="static", static_url_path="/static")
log = get_logger("expedientes_seguros")

MAX_FACTURA_BYTES = 20 * 1024 * 1024
ANCHOS = {"miniatura": documentos.ANCHO_MINIATURA, "ampliada": documentos.ANCHO_AMPLIADA}


@bp.context_processor
def _modo_envio():
    # Función, no valor: solo consulta la base en las pantallas que muestran el aviso.
    return {"modo_envio": servicios.modo_envio}


def _entero(valor) -> int | None:
    return int(valor) if str(valor or "").strip().isdigit() else None


@bp.route("/")
def inicio():
    ceco = request.args.get("ceco") or configuracion.ceco_por_defecto()
    aseguradora = request.args.get("aseguradora") or ""
    filas, aviso_bandeja, falta_config = [], None, None
    try:
        filas = servicios.bandeja(ceco)
    except configuracion.ConfiguracionIncompleta as exc:
        falta_config = str(exc)
    except SapNoDisponible as exc:
        log.error("Bandeja no disponible: %s", exc, extra={"evento": "expedientes.bandeja_no_disponible"})
        aviso_bandeja = "No se pudo consultar SAP para la bandeja. Puedes abrir una llamada con el buscador."
    aseguradoras = sorted({(f.pendiente.aseguradora_codigo, f.pendiente.aseguradora_nombre) for f in filas}, key=lambda a: a[1])
    visibles = [f for f in filas if not aseguradora or f.pendiente.aseguradora_codigo == aseguradora]
    bandeja = PaginaLista(visibles, pagina_actual(), POR_PAGINA)
    hoy = Paquete.query.filter(Paquete.creado_en >= _inicio_de_hoy_utc()).order_by(Paquete.creado_en.desc()).all()
    return render_template(
        "expedientes_seguros/inicio.html", bandeja=bandeja, total_pendientes=len(filas), aseguradoras=aseguradoras,
        aseguradora=aseguradora, aviso_bandeja=aviso_bandeja, paquetes_hoy=hoy, ceco=ceco,
        llamada=request.args.get("llamada", ""), falta_config=falta_config, puede_configurar=puede_administrar(),
        # El buscador revisa primero aquí (en el navegador) antes de ir a SAP.
        pendientes=[{"llamada": f.pendiente.call_id, "cliente": f.pendiente.aseguradora_nombre, "dias": f.dias,
                     "url": url_for("expedientes_seguros.visor", call_id=f.pendiente.call_id, ceco=ceco)} for f in filas],
    )


@bp.route("/paquetes")
def paquetes():
    pagina = Paquete.query.order_by(Paquete.creado_en.desc(), Paquete.id.desc()).paginate(
        page=pagina_actual(), per_page=POR_PAGINA, error_out=False)
    return render_template("expedientes_seguros/paquetes.html", paquetes=pagina.items, pagina=pagina)


@bp.route("/panorama")
def ver_panorama():
    hoy = date.today()
    mes = request.args.get("mes", hoy.strftime("%Y-%m"))
    ceco = request.args.get("ceco") or configuracion.ceco_por_defecto()
    try:
        inicio_mes = date.fromisoformat(mes + "-01")
    except ValueError:
        abort(400)
    if not (1900 <= inicio_mes.year <= 9998 and ceco.isdecimal() and len(ceco) <= 6):
        abort(400)
    try:
        filas = servicios.bandeja(ceco)
        pendientes = len(filas)
        antiguos = sum(1 for f in filas if f.pendiente.expediente and (hoy - f.pendiente.expediente).days > 7)
    except (configuracion.ConfiguracionIncompleta, SapNoDisponible):
        pendientes = None
        antiguos = 0
    dias_visibles = hoy.day if inicio_mes == hoy.replace(day=1) else (31 if inicio_mes < hoy else 0)
    return render_template("expedientes_seguros/panorama.html", mes=mes, ceco=ceco, antiguos=antiguos,
                           dias_visibles=dias_visibles, pendientes=pendientes, **panorama.resumen(inicio_mes, ceco))


def _inicio_de_hoy_utc() -> datetime:
    return datetime.combine(date.today(), dt_time.min).astimezone().astimezone(timezone.utc).replace(tzinfo=None)


@bp.route("/buscar")
def buscar():
    call_id = _entero(request.args.get("llamada"))
    ceco = (request.args.get("ceco") or "").strip()
    if call_id is None:
        flash("Escribe el número de la llamada de servicio (solo números).", "warning")
        return redirect(url_for("expedientes_seguros.inicio", ceco=ceco))
    return redirect(url_for("expedientes_seguros.visor", call_id=call_id, ceco=ceco))


def _cargar(call_id: int, ceco: str):
    """(llamada, secciones del expediente combinado, total de páginas) o una redirección con el motivo."""
    volver = redirect(url_for("expedientes_seguros.inicio", llamada=call_id, ceco=ceco))
    try:
        llamada, motivo = servicios.buscar(call_id, ceco)
        if llamada is None:
            flash(motivo, "warning")
            return None, volver
        bloques = servicios.bloques_de(llamada)
        secciones, mapa = servicios.paginas_combinadas(bloques)
        total = len(mapa)
    except configuracion.ConfiguracionIncompleta as exc:
        flash(f"El módulo no está configurado: {exc}", "danger")
        return None, volver
    except SapNoDisponible as exc:
        log.error("SAP no disponible: %s", exc, extra={"evento": "expedientes.sap_no_disponible"})
        flash("No se pudo consultar SAP. Intenta en unos minutos; si continúa, avisa a Informática.", "danger")
        return None, volver
    except FileNotFoundError as exc:
        log.error("%s", exc, extra={"evento": "expedientes.anexo_no_encontrado"})
        flash("SAP indica un expediente, pero no se pudo abrir en el servidor de archivos. Avisa a Informática.", "danger")
        return None, volver
    except documentos.PdfInvalido:
        flash("El anexo de la llamada no es un PDF válido.", "danger")
        return None, volver
    return (llamada, secciones, total), None


@bp.route("/llamadas/<int:call_id>")
def visor(call_id: int):
    ceco = (request.args.get("ceco") or "").strip()
    cargado, respuesta = _cargar(call_id, ceco)
    if respuesta:
        return respuesta
    llamada, secciones, total = cargado
    sugerido = servicios.correo_sugerido(llamada)
    aseguradora = servicios.aseguradora_de(llamada.aseguradora_codigo)
    return render_template(
        "expedientes_seguros/visor.html", llamada=llamada, secciones=secciones, total=total, ceco=ceco,
        correo=sugerido, seleccion=set(), errores=[], abierto_en=int(time.time()),
        documentos=servicios.checklist(aseguradora), asignaciones={},
        nombre_sugerido=reglas.nombre_paquete(llamada.call_id, llamada.aseguradora_nombre, date.today()),
        firma=servicios.vista_firma(current_user.id),
        sello=servicios.definicion_sello(aseguradora), sellos_enviados={},
    )


@bp.route("/llamadas/<int:call_id>/anexos/<int:linea>/paginas/<int:pagina>.jpg")
def imagen_pagina(call_id: int, linea: int, pagina: int):
    ancho = ANCHOS.get(request.args.get("tamano"), documentos.ANCHO_MINIATURA)
    try:
        ruta = servicios.ruta_anexo(call_id, linea)
        if ruta is None:
            abort(404)
        return Response(servicios.imagen(ruta, pagina, ancho), mimetype="image/jpeg")
    except IndexError:
        abort(404)
    except (SapNoDisponible, FileNotFoundError, configuracion.ConfiguracionIncompleta):
        abort(503)


def _sellos_enviados(formulario, total: int) -> dict[str, str]:
    """Los sellos tal como llegaron, para devolverlos al visor si hay que corregir algo."""
    enviados = {f"sello_{n}": formulario.get(f"sello_{n}") for n in range(1, total + 1)}
    enviados["sello_factura"] = formulario.get("sello_factura")
    enviados["sello_definicion"] = formulario.get("sello_definicion")
    return {k: v for k, v in enviados.items() if v}


def _leer_sellos(formulario, total: int, paginas: list[int], asignaciones: dict, checklist: list[dict],
                 hay_factura: bool) -> tuple[dict, sellos_pdf.Sello | None, tuple | None, list[str]]:
    """Sellos que se pueden poner y los avisos de los que no. Un sello mal formado o en una página
    que no corresponde se ignora: no impide generar, igual que un id de documento ajeno."""
    definicion = reglas.definicion_sello_valida(formulario.get("sello_definicion"))
    pedidos = {n: formulario.get(f"sello_{n}") for n in range(1, total + 1) if formulario.get(f"sello_{n}")}
    pedido_factura = formulario.get("sello_factura")
    if definicion is None:
        return {}, None, None, (["Se ignoraron los sellos: no se reconoció el sello de la aseguradora."]
                                if pedidos or pedido_factura else [])
    campos = definicion[0]
    con_sello = {d["id"] for d in checklist if d["lleva_sello"]}
    avisos, leidos = [], {}
    for pagina, texto in pedidos.items():
        dato = reglas.sello_valido(texto, len(campos))
        if dato:
            leidos[pagina] = sellos_pdf.Sello(*dato)
        else:
            avisos.append(f"Se ignoró el sello de la página {pagina}: sus datos no son válidos.")
    validos, ignorados = reglas.sellos_por_pagina(leidos, asignaciones, paginas, con_sello)
    avisos += [f"Se ignoró el sello de la página {p}: la página no va en el paquete o su documento no lleva sello."
               for p in ignorados]
    sello_factura = None
    if pedido_factura:
        dato = reglas.sello_valido(pedido_factura, len(campos))
        factura_con_sello = any(d["es_factura"] and d["lleva_sello"] for d in checklist)
        if dato and hay_factura and factura_con_sello:
            sello_factura = sellos_pdf.Sello(*dato)
        else:
            avisos.append("Se ignoró el sello de la factura adjunta.")
    avisos += [f"«{nombre}» tiene páginas en el paquete pero quedó sin sello."
               for nombre in reglas.documentos_sin_sello(checklist, asignaciones, paginas, set(validos),
                                                         factura_sellada=sello_factura is not None)]
    return validos, sello_factura, definicion, avisos


@bp.route("/llamadas/<int:call_id>/factura/vista", methods=["POST"])
def vista_factura(call_id: int):
    """Imagen de la primera página de la factura que Caja va a adjuntar, para ponerle el sello
    encima. No se guarda: se lee, se dibuja y se descarta."""
    archivo = request.files.get("factura")
    if not archivo or not archivo.filename:
        abort(400)
    datos = archivo.read(MAX_FACTURA_BYTES + 1)
    if len(datos) > MAX_FACTURA_BYTES:
        abort(413)
    try:
        documentos.contar_paginas(datos)
        imagen = documentos.imagen_pagina(datos, 1, documentos.ANCHO_AMPLIADA)
    except (documentos.PdfInvalido, IndexError):
        return Response("La factura no es un PDF válido.", status=422, mimetype="text/plain")
    return Response(imagen, mimetype="image/jpeg", headers={"Cache-Control": "no-store"})


@bp.route("/llamadas/<int:call_id>/paquetes", methods=["POST"])
def generar(call_id: int):
    ceco = (request.form.get("ceco") or "").strip()
    cargado, respuesta = _cargar(call_id, ceco)
    if respuesta:
        return respuesta
    llamada, secciones, total = cargado
    f = request.form
    paginas = reglas.paginas_elegidas(f.getlist("paginas"), total)
    correo = {k: (f.get(k) or "").strip() for k in ("para", "cc", "asunto", "cuerpo", "serie", "numero")}
    correo["factura_separada"] = f.get("factura_separada") == "1"
    aseguradora = servicios.aseguradora_de(llamada.aseguradora_codigo)
    correo["aseguradora_configurada"] = aseguradora is not None
    checklist = servicios.checklist(aseguradora)
    validos = {d["id"] for d in checklist}
    asignaciones = {}
    for n in range(1, total + 1):
        # Una página puede tener varios documentos: "3,7". Se ignoran ids ajenos a la aseguradora.
        ids = [int(v) for v in (f.get(f"doc_{n}") or "").split(",") if v.strip().isdigit() and int(v) in validos]
        if ids:
            asignaciones[n] = sorted(set(ids))

    errores = []
    if not paginas:
        errores.append("Selecciona al menos una página del expediente.")
    if not correo["serie"] or not correo["numero"]:
        errores.append("Falta la Serie o el Número de la factura: complétalos antes de generar.")
    if not reglas.direcciones(correo["para"]):
        errores.append("Indica al menos un destinatario en «Para».")
    for campo in ("para", "cc"):
        invalido = reglas.correo_invalido(correo[campo])
        if invalido:
            errores.append(f"La dirección «{invalido}» no es válida.")
    if not correo["asunto"]:
        errores.append("El asunto está vacío.")

    factura = None
    archivo = request.files.get("factura")
    if archivo and archivo.filename:
        factura = archivo.read(MAX_FACTURA_BYTES + 1)
        if len(factura) > MAX_FACTURA_BYTES:
            errores.append("La factura supera 20 MB.")
        else:
            try:
                documentos.contar_paginas(factura)
            except documentos.PdfInvalido:
                errores.append("La factura adjunta no es un PDF válido.")

    if errores:
        definicion = reglas.definicion_sello_valida(f.get("sello_definicion"))
        return render_template(
            "expedientes_seguros/visor.html", llamada=llamada, secciones=secciones, total=total, ceco=ceco,
            correo=correo, seleccion=set(paginas), errores=errores, abierto_en=_entero(f.get("abierto_en")) or int(time.time()),
            documentos=checklist, asignaciones=asignaciones,
            nombre_sugerido=reglas.nombre_paquete(llamada.call_id, llamada.aseguradora_nombre, date.today()),
            firma=servicios.vista_firma(current_user.id),
            sello=({"campos": list(definicion[0]), "columnas": definicion[1]} if definicion
                   else servicios.definicion_sello(aseguradora)),
            sellos_enviados=_sellos_enviados(f, total),
        ), 422

    sellos, sello_factura, definicion, avisos = _leer_sellos(f, total, paginas, asignaciones, checklist,
                                                             factura is not None)
    documentos_aparte = {d["id"]: d["nombre"] for d in checklist if d["separado"]}
    paquete = servicios.armar_paquete(llamada, servicios.Solicitud(
        paginas=paginas, serie=correo["serie"], numero=correo["numero"], para=correo["para"], cc=correo["cc"],
        asunto=correo["asunto"], cuerpo=correo["cuerpo"], factura=factura, factura_separada=correo["factura_separada"],
        abierto_en=_entero(f.get("abierto_en")), asignaciones=asignaciones, documentos_aparte=documentos_aparte,
        checklist=reglas.evaluar_checklist(checklist, asignaciones, paginas, factura is not None) if checklist else None,
        sellos=sellos, sello_factura=sello_factura, definicion_sello=definicion,
        documentos_con_sello={d["id"]: d["nombre"] for d in checklist if d["lleva_sello"]},
    ), usuario_id=current_user.id)
    flash(f"Paquete {paquete.nombre_archivo} generado con {paquete.cantidad_paginas} páginas.", "success")
    for aviso in avisos:
        flash(aviso, "warning")
    return redirect(url_for("expedientes_seguros.paquete", paquete_id=paquete.id))


@bp.route("/paquetes/<int:paquete_id>")
def paquete(paquete_id: int):
    fila = db.session.get(Paquete, paquete_id) or abort(404)
    archivos = servicios.adjuntos_de(fila)
    return render_template("expedientes_seguros/paquete.html", paquete=fila, archivos=archivos,
                           checklist=servicios.checklist_de(fila), sellos=servicios.sellos_de(fila),
                           vencido=not archivos, retencion=configuracion.retencion_dias(),
                           firma=servicios.vista_firma(current_user.id))


@bp.route("/paquetes/<int:paquete_id>/archivos/<path:nombre>")
def descargar(paquete_id: int, nombre: str):
    fila = db.session.get(Paquete, paquete_id) or abort(404)
    for adjunto in servicios.adjuntos_de(fila):
        if adjunto.nombre == nombre:
            log.info("Paquete descargado", extra={"evento": "expedientes.descarga", "datos": {"paquete": fila.id, "archivo": nombre}})
            return Response(adjunto.contenido, mimetype="application/pdf",
                            headers={"Content-Disposition": _disposicion(nombre)})
    abort(404)


@bp.route("/paquetes/<int:paquete_id>/correo.eml")
def correo(paquete_id: int):
    fila = db.session.get(Paquete, paquete_id) or abort(404)
    contenido = servicios.eml(fila, current_user.id)
    if contenido is None:
        abort(404)
    log.info("Correo preparado", extra={"evento": "expedientes.correo", "datos": {"paquete": fila.id}})
    return Response(contenido, mimetype="message/rfc822",
                    headers={"Content-Disposition": _disposicion(f"{fila.nombre_archivo[:-4]}.eml")})


@bp.route("/paquetes/<int:paquete_id>/enviar", methods=["POST"])
def enviar(paquete_id: int):
    fila = db.session.get(Paquete, paquete_id) or abort(404)
    volver = redirect(url_for("expedientes_seguros.paquete", paquete_id=fila.id))
    try:
        destino_prueba = servicios.enviar(fila, current_user.id, responder_a=current_user.email)
    except configuracion.ConfiguracionIncompleta as exc:
        flash(f"El envío de correo no está configurado: {exc}. Puedes abrirlo en Outlook mientras tanto.", "danger")
        return volver
    except CorreoNoEnviado as exc:
        log.error("%s", exc, extra={"evento": "expedientes.correo_no_enviado", "datos": {"paquete": fila.id}})
        flash(f"{exc} Puedes reintentar o abrirlo en Outlook.", "danger")
        return volver
    if destino_prueba:
        flash(f"Correo de PRUEBA enviado solo a {destino_prueba} (no a Cobros). "
              "El paquete sigue pendiente de enviar en producción.", "warning")
    else:
        flash(f"Correo enviado a {fila.para}.", "success")
    return volver


def _disposicion(nombre: str) -> str:
    ascii_ = nombre.encode("ascii", "ignore").decode().replace('"', "")
    return f'attachment; filename="{ascii_}"; filename*=UTF-8\'\'{quote(nombre)}'
