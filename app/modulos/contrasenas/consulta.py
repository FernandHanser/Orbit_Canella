"""Armado de la consulta de solicitudes: lo que depende de STOD o de la base.

Sigue el panel del prototipo (``dashboard`` y ``_gerentes_de_registros`` de ``panel_views.py``,
commit ``6e6193b``).
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date

from app.core.paginacion import POR_PAGINA, PaginaLista
from app.extensions import db

from . import configuracion, reglas
from .configuracion import ConfiguracionIncompleta
from .models import Solicitud
from .stod import FuenteStod, StodNoDisponible

AVISO_STOD = "No se pudo leer de STOD el gerente de las contraseñas generadas."


@dataclass
class Gerentes:
    gerentes: dict[int, tuple[int, str]] = field(default_factory=dict)   # id de solicitud → (código, nombre)
    vigentes: dict[int, dict] = field(default_factory=dict)              # id de solicitud → su fila en STOD
    aviso: str | None = None


def gerentes_de(solicitudes: Iterable, stod: FuenteStod) -> Gerentes:
    """Gerente autorizador de cada solicitud:

    * generada: el vigente en STOD, porque pudo cambiarse después de grabarla; si se anuló, ninguno;
    * aceptada pendiente: el de la propuesta, o el que eligió quien la validó.
    """
    r = Gerentes()
    generadas: dict[int, int] = {}
    sin_nombre: dict[int, list[int]] = {}
    for s in solicitudes:
        validacion = reglas.json_cargar(s.validacion) or {}
        contrasena = (validacion.get("stod") or {}).get("contrasena")
        if s.estado_contrasena == "GENERADA" and contrasena:
            generadas[s.id] = contrasena
            continue
        if s.estado != "Aceptada" or not s.propuesta:
            continue
        e = (reglas.json_cargar(s.propuesta) or {}).get("encabezado") or {}
        codigo = (validacion.get("correcciones") or {}).get("autorizador_codigo") or e.get("autorizador_codigo")
        if not codigo:
            continue
        nombre = e.get("autorizador_nombre") if str(codigo) == str(e.get("autorizador_codigo")) else None
        r.gerentes[s.id] = (int(codigo), (nombre or f"Autorizador {codigo}").strip().upper())
        if not nombre and e.get("id_empresa"):
            sin_nombre.setdefault(e["id_empresa"], []).append(s.id)

    if sin_nombre:
        try:
            for id_empresa, ids in sin_nombre.items():
                nombres = {int(a["Autorizador"]): a["Nombre"].strip().upper() for a in stod.autorizadores(id_empresa)}
                for i in ids:
                    codigo, actual = r.gerentes[i]
                    r.gerentes[i] = (codigo, nombres.get(codigo, actual))
        except StodNoDisponible:
            pass   # se queda «AUTORIZADOR <código>», como en el prototipo

    if generadas:
        try:
            actuales = stod.contrasenas_actuales(generadas.values())
        except StodNoDisponible:
            actuales, r.aviso = {}, AVISO_STOD
        for i, contrasena in generadas.items():
            fila = actuales.get(contrasena)
            if fila and str(fila["Estado"]).strip() == "P":
                r.vigentes[i] = fila
                r.gerentes[i] = (int(fila["Autorizador"]),
                                 (fila["AutorizadorNombre"] or f"Autorizador {fila['Autorizador']}").strip())
    return r


class _SinStod:
    """STOD sin configurar: se comporta como caído, sin intentar conectarse."""

    def contrasenas_actuales(self, ids):
        raise StodNoDisponible(AVISO_STOD)

    def autorizadores(self, id_empresa):
        raise StodNoDisponible(AVISO_STOD)

    def contrasenas_de_facturas(self, referencias):
        raise StodNoDisponible(AVISO_STOD)


@dataclass
class Pantalla:
    desde: date
    hasta: date
    estado: str | None
    gerente: dict | None
    opciones: list[dict]
    pagina: PaginaLista
    conteos: dict[str, int]
    correos_tabla: int
    gerentes: dict[int, tuple[int, str]]
    vigentes: dict[int, dict]
    aviso: str | None
    reportes: list[dict] = field(default_factory=list)
    oc: str | None = None
    otras: list[dict] = field(default_factory=list)   # dónde está la OC buscada, si no aparece en la tabla


def reportes_del_gerente(solicitudes, g: Gerentes, codigo: int) -> list[dict]:
    """Un «Reporte del gerente» por empresa y moneda, sobre las fechas en que se grabaron sus contraseñas generadas
    (como el paquete del gerente)."""
    grupos: dict[tuple, list] = {}
    for s in solicitudes:
        fila = g.vigentes.get(s.id)
        if fila and g.gerentes.get(s.id, (None,))[0] == codigo:
            moneda = "$" if str(fila.get("Moneda") or "").strip() in ("$", "USD") else "Q"
            fecha = fila.get("Fecha")
            grupos.setdefault((fila.get("IdEmpresa") or 1, moneda), []).append(fecha.date() if hasattr(fecha, "date") else fecha)
    return [{"empresa": empresa, "moneda": "USD" if moneda == "$" else "Q", "desde": min(f for f in fechas if f),
             "hasta": max(f for f in fechas if f)} for (empresa, moneda), fechas in sorted(grupos.items()) if any(fechas)]


def _gerentes_con_aviso(solicitudes, obtener_stod: Callable[[], FuenteStod]) -> tuple[Gerentes, str | None]:
    """Gerentes y el aviso que corresponde: STOD caído o, si ni siquiera está configurado, qué falta."""
    aviso_configuracion = None
    try:
        stod = obtener_stod()
    except ConfiguracionIncompleta as exc:
        stod, aviso_configuracion = _SinStod(), f"STOD no está configurado ({exc})."
    g = gerentes_de(solicitudes, stod)
    return g, (aviso_configuracion if g.aviso and aviso_configuracion else g.aviso)


@dataclass
class GerenteDetalle:
    actual: tuple[int, str] | None        # el mismo con que la solicitud aparece en la lista
    propuesta: tuple[int, str] | None     # el que traía la contraseña propuesta
    aviso: str | None

    @property
    def cambio(self) -> bool:
        return bool(self.actual and self.propuesta and self.actual[0] != self.propuesta[0])


def gerente_del_detalle(solicitud, obtener_stod: Callable[[], FuenteStod]) -> GerenteDetalle:
    """El detalle muestra el mismo gerente que la lista (spec 001, RF-14); sin él, el de la propuesta."""
    e = (reglas.json_cargar(solicitud.propuesta) or {}).get("encabezado") or {}
    original = None
    if e.get("autorizador_codigo"):
        codigo = e["autorizador_codigo"]
        original = (int(codigo), (e.get("autorizador_nombre") or f"Autorizador {codigo}").strip().upper())
    g, aviso = _gerentes_con_aviso([solicitud], obtener_stod)
    return GerenteDetalle(actual=g.gerentes.get(solicitud.id) or original, propuesta=original, aviso=aviso)


def _entero(texto) -> int | None:
    try:
        return int(texto)
    except (TypeError, ValueError):
        return None


def _oc_buscada(texto) -> str | None:
    """Solo los dígitos de lo escrito («OC 44022721» → "44022721"); sin dígitos no se busca."""
    return re.sub(r"\D", "", str(texto or "")) or None


def _tiene_oc(s, oc: str) -> bool:
    return any(oc in numero for numero in re.findall(r"\d+", s.ordenes_compra or ""))


def donde_esta_la_oc(oc: str, hoy: date, maximo: int = 10) -> list[dict]:
    """Las solicitudes de cualquier fecha con la OC, de la más reciente a la más antigua."""
    candidatas = (Solicitud.query.filter(Solicitud.ordenes_compra.contains(oc))
                  .order_by(Solicitud.recibido.desc(), Solicitud.id).limit(maximo * 3).all())
    return [{"estado": s.estado, "numero": s.correlativo, "dia": reglas.dia_en_lista(s, hoy)}
            for s in candidatas if _tiene_oc(s, oc) and reglas.visible(s)][:maximo]


def solicitudes_del_rango(desde: date, hasta: date, hoy: date) -> list:
    """Las solicitudes cuyo día en la lista cae en el rango: las que siguen en trámite, en el día de hoy."""
    inicio, fin = reglas.limites_utc(desde, hasta)
    condiciones = [Solicitud.dia_trabajo.between(desde, hasta),
                   db.and_(Solicitud.dia_trabajo.is_(None), Solicitud.recibido >= inicio, Solicitud.recibido < fin)]
    if desde <= hoy <= hasta:
        condiciones.append(Solicitud.estado_contrasena.in_(reglas.ESTADOS_EN_TRAMITE))
    candidatas = Solicitud.query.filter(db.or_(*condiciones)).order_by(Solicitud.recibido.desc(), Solicitud.id).all()
    return [s for s in candidatas if desde <= reglas.dia_en_lista(s, hoy) <= hasta and reglas.visible(s)]


def pantalla(args: Mapping[str, str], hoy: date, obtener_stod: Callable[[], FuenteStod]) -> Pantalla:
    """Lista de solicitudes del rango con sus filtros. Las tarjetas y las opciones de gerente cuentan
    todo el rango; la tabla, solo lo filtrado."""
    desde, hasta = reglas.rango(args.get("desde"), args.get("hasta"), hoy)
    todas = solicitudes_del_rango(desde, hasta, hoy)

    g, aviso = _gerentes_con_aviso(todas, obtener_stod)

    por_codigo: dict[int, dict] = {}
    for s in todas:
        if s.id in g.gerentes:
            codigo, nombre = g.gerentes[s.id]
            opcion = por_codigo.setdefault(codigo, {"codigo": codigo, "nombre": nombre, "generadas": 0, "pendientes": 0})
            opcion["generadas" if s.id in g.vigentes else "pendientes"] += 1
    opciones = sorted(por_codigo.values(), key=lambda o: o["nombre"])

    estado = args.get("estado") if args.get("estado") in ("Aceptada", "Rechazada") else None
    gerente = por_codigo.get(_entero(args.get("gerente")))
    lista = [s for s in todas if not estado or s.estado == estado]
    if gerente:
        lista = [s for s in lista if g.gerentes.get(s.id, (None,))[0] == gerente["codigo"]]
    oc = _oc_buscada(args.get("oc"))
    if oc:
        lista = [s for s in lista if _tiene_oc(s, oc)]
    lista = reglas.ordenar(lista, hoy)

    return Pantalla(
        oc=oc, otras=donde_esta_la_oc(oc, hoy) if oc and not lista else [],
        desde=desde, hasta=hasta, estado=estado, gerente=gerente, opciones=opciones,
        pagina=PaginaLista(lista, _entero(args.get("pagina")) or 1, POR_PAGINA),
        conteos=reglas.contar_correos(todas), correos_tabla=reglas.correos_distintos(lista),
        gerentes=g.gerentes, vigentes=g.vigentes, aviso=aviso,
        reportes=reportes_del_gerente(todas, g, gerente["codigo"]) if gerente else [])


def control(args: Mapping[str, str], hoy: date) -> dict:
    """Control de correos del mes (spec 004, RF-3 a RF-7): una sola consulta a la base."""
    anio, mes = reglas.mes_elegido(args.get("mes"), hoy)
    inicio, fin = reglas.limites_mes_utc(anio, mes)
    filas = [s for s in Solicitud.query.filter(Solicitud.recibido >= inicio, Solicitud.recibido < fin)
             .order_by(Solicitud.recibido).all() if reglas.visible(s)]
    return reglas.control_mes(filas, anio, mes, hoy, _entero(args.get("dia")), args.get("estado"))


def reporte(args: Mapping[str, str], hoy: date, obtener_stod: Callable[[], FuenteStod]) -> dict:
    """Reporte por gerente autorizador (spec 004, RF-8 a RF-12), como reporte_gerentes del prototipo."""
    desde, hasta = reglas.rango(args.get("desde"), args.get("hasta"), hoy)
    moneda = "$" if args.get("moneda") in ("$", "USD") else "Q"
    r = {"desde": desde, "hasta": hasta, "moneda": moneda, "id_empresa": _entero(args.get("empresa")) or 1,
         "empresas": [], "gerentes": [], "cantidades": {}, "total": 0.0, "facturas": 0, "aviso": None}
    try:
        stod = obtener_stod()
        r["empresas"] = stod.empresas_activas()
        for m in ("Q", "$"):
            filas = stod.reporte_diario(m, desde, hasta, r["id_empresa"], stod.usuario_robot)
            r["cantidades"][m] = len({f["Id"] for f in filas})
            if m != moneda:
                continue
            por_gerente: dict = {}
            for f in filas:
                g = por_gerente.setdefault(f["Autorizador"], {"codigo": f["Autorizador"], "nombre": f["AutorizadorNombre"],
                                                              "contrasenas": {}, "total": 0.0})
                c = g["contrasenas"].setdefault(f["Id"], {
                    "numero": f["Contrasena"], "fecha": f["Fecha"], "usuario": (f["Usuario"] or "").strip(),
                    "fecha_pago": f.get("FechaPago"), "proveedor": f"{f['Proveedor']} {f['ProveedorNombre']}",
                    "facturas": []})
                c["facturas"].append(f)
                g["total"] += float(f["Total"] or 0)
            r["gerentes"] = sorted(por_gerente.values(), key=lambda g: g["nombre"] or "")
    except ConfiguracionIncompleta as exc:
        r["aviso"] = f"STOD no está configurado ({exc})."
    except StodNoDisponible as exc:
        r["aviso"] = str(exc)
    r["total"] = sum(g["total"] for g in r["gerentes"])
    r["facturas"] = sum(len(c["facturas"]) for g in r["gerentes"] for c in g["contrasenas"].values())
    return r


def gerentes_stod(stod: FuenteStod) -> list[tuple[str, list[str]]]:
    """Autorizadores activos de STOD por empresa: ``[(empresa, [nombres])]``. Lista vacía si STOD no responde
    (entonces no se valida el gerente, como en el prototipo)."""
    try:
        datos = []
        for emp in stod.empresas_activas():
            nombres = sorted({a["Nombre"].strip() for a in stod.autorizadores(emp["Id_Empresa"]) if a.get("Nombre")})
            if nombres:
                datos.append((emp["Nombre"], nombres))
        return datos
    except StodNoDisponible:
        return []


def gerente_a_pendientes(stod: FuenteStod, mapeo) -> list[int]:
    """Solicitudes pendientes que esperaban gerente: si quien hizo la OC ya tiene un único gerente en
    Autorizadores, se le deja como corrección, igual que si lo eligiera quien valida, y queda en la cola del robot
    (``emision_tras_gerente``), que la crea sola si no tiene otras alertas. No toca STOD.
    Devuelve los ids actualizados (sin commit)."""
    import json
    autorizadores: dict[int, list[dict]] = {}
    actualizadas = []
    for s in Solicitud.query.filter(Solicitud.estado_contrasena.in_(("PENDIENTE", "ERROR"))).all():
        p = reglas.json_cargar(s.propuesta) or {}
        e = p.get("encabezado") or {}
        validacion = reglas.json_cargar(s.validacion) or {}
        correcciones = validacion.get("correcciones") or {}
        sin_gerente = e.get("realizado_por") or any(
            a.get("tipo") == "autorizador" and a.get("nivel") in ("bloqueo", "gerente") for a in p.get("alertas") or [])
        if correcciones.get("autorizador_codigo") or not e.get("id_empresa") or not sin_gerente:
            continue
        persona = e.get("realizado_por") or ("" if e.get("autorizador_codigo") else e.get("autorizador_nombre"))
        gerentes = {m.gerente for m in reglas.asignaciones_de(persona, mapeo)} if persona else set()
        if len(gerentes) != 1:
            continue   # sin gerente en Autorizadores, o con varios: lo elige quien valida
        if e["id_empresa"] not in autorizadores:
            try:
                autorizadores[e["id_empresa"]] = stod.autorizadores(e["id_empresa"])
            except StodNoDisponible:
                autorizadores[e["id_empresa"]] = []
        buscado = reglas.normal(next(iter(gerentes)))
        codigo = next((a["Autorizador"] for a in autorizadores[e["id_empresa"]] if reglas.normal(a["Nombre"]) == buscado), None)
        if not codigo:
            continue
        correcciones["autorizador_codigo"] = str(codigo)
        # De dónde salió el gerente: si después alguien lo cambia a mano, ya no coincide y se crea con Aceptar
        correcciones["autorizador_de_autorizadores"] = str(codigo)
        validacion["correcciones"] = correcciones
        validacion["emision_tras_gerente"] = "por_revisar"
        s.validacion = json.dumps(validacion, ensure_ascii=False, default=str)
        actualizadas.append(s.id)
    return actualizadas


def asignar_gerente(usuario_sap: str, gerente: str, mapeo) -> str:
    """Deja a quien hizo la OC con el nuevo gerente en Autorizadores (como _asignar_gerente del prototipo). Si ya
    está registrado se actualiza; si tiene varios gerentes, se le agrega este sin perder los otros; si no está,
    se agrega con su nombre ("COMPRAS - Ana López" → "Ana López"). Devuelve el nombre con que quedó (sin commit)."""
    from app.extensions import db
    from .models import Autorizador
    existentes = reglas.asignaciones_de(usuario_sap, mapeo)
    if len({m.gerente for m in existentes}) > 1:
        if not any(m.gerente == gerente for m in existentes):
            db.session.add(Autorizador(persona=existentes[0].persona, gerente=gerente))
        return existentes[0].persona
    for m in existentes:
        m.gerente = gerente
    if existentes:
        return ", ".join(m.persona for m in existentes)
    persona = usuario_sap.rsplit(" - ", 1)[-1].strip() or usuario_sap.strip()
    db.session.add(Autorizador(persona=persona, gerente=gerente))
    return persona


# ---------------------------------------------------------------- validación (como contrasena_service del prototipo)

def validar_en_stod(lineas, ocs, nit, id_empresa, stod: FuenteStod) -> list[dict]:
    """Alertas de facturas que ya tienen contraseña vigente y de OC con anticipo en SAP (solo lectura)."""
    alertas = []
    refs = {l["referencia"] for l in lineas if l.get("referencia")} | {l["referencia_stod"] for l in lineas if l.get("referencia_stod")}
    for fila in stod.contrasenas_de_facturas(list(refs)):
        contrasena = f"{fila['Serie']}-{fila['Numero']}" if fila.get("Serie") else f"ID {fila['Contrasena']}"
        linea = next((l for l in lineas if fila["Referencia"] in (l.get("referencia"), l.get("referencia_stod"))
                      or str(fila["Referencia"]).endswith("-" + str(l.get("referencia")))), None)
        ref = linea["referencia"] if linea else fila["Referencia"]
        if reglas.nit_limpio(fila.get("Proveedor")) == reglas.nit_limpio(nit):
            alertas.append({"nivel": "bloqueo", "tipo": "duplicado", "referencia": ref,
                            "mensaje": f"La factura {fila['Referencia']} ya tiene la contraseña {contrasena} (vigente)."})
        elif not reglas.es_otra_factura(fila, linea):
            alertas.append({"nivel": "revisar", "tipo": "duplicado", "referencia": ref,
                            "mensaje": f"La factura {fila['Referencia']} aparece en la contraseña {contrasena} de otro "
                                       f"proveedor (NIT {fila.get('Proveedor')}); confirme que no es la misma."})
    anticipos = stod.anticipos_de_ocs(ocs, id_empresa)
    for oc in ocs:
        for pago in anticipos.get(str(oc), []):
            alertas.append({"nivel": "bloqueo", "tipo": "anticipo", "referencia": None,
                            "mensaje": f"La OC {oc} ya tiene un anticipo en SAP (DocNum {pago['DocNum']}, total {pago['DocTotal']})."})
    return alertas


def revalidar_en_stod(propuesta: dict, stod: FuenteStod) -> dict:
    """STOD pudo cambiar desde que se armó la propuesta: se vuelven a buscar duplicados y anticipos. Y, como candado
    justo antes de grabar (con Aceptar o la emisión automática), cada OC debe existir en SAP, vigente y del proveedor."""
    import copy
    p = copy.deepcopy(propuesta)
    e = p["encabezado"]
    if not e.get("id_empresa"):
        return p
    ocs = sorted({str(l["orden_compra"]) for l in p["lineas"] if l.get("orden_compra")})
    p["alertas"] = [a for a in p["alertas"] if a.get("tipo") not in ("duplicado", "anticipo", "oc_sap")]
    p["alertas"].extend(validar_en_stod(p["lineas"], ocs, e.get("proveedor_nit"), e["id_empresa"], stod))
    if ocs:
        p["alertas"].extend(reglas.alertas_oc_en_sap(ocs, stod.estado_ocs_sap(ocs, e["id_empresa"]), e.get("proveedor_nit")))
    p["estado"] = reglas.estado(p["alertas"])
    return p


_RE_FACTURA = re.compile(r"[A-Za-z0-9]{1,30}")
_RE_OC = re.compile(r"[0-9]{1,9}")


def _monto_escrito(texto) -> float | None:
    """Monto que escribió quien valida ("3,196.00", "Q 3196"): positivo y con dos decimales a lo más; si no, None."""
    limpio = re.sub(r"[\sQq,]", "", str(texto or ""))
    if not re.fullmatch(r"[0-9]+(\.[0-9]{1,2})?", limpio) or float(limpio) <= 0:
        return None
    return round(float(limpio), 2)


def _corregir_lineas(p: dict, editadas: dict) -> list[str]:
    """Cambia en ``p`` el número, la OC y el monto de las facturas que quien valida corrigió (por su número original),
    y deja en cada una lo que había leído el robot (``leido``). Las de entregas anteriores no se tocan."""
    errores = []
    for linea in p["lineas"]:
        cambio = editadas.get(linea["referencia"])
        if not cambio or linea.get("de_entrega_previa"):
            continue
        original = linea["referencia"]
        ref = str(cambio.get("referencia") or "").strip()
        oc = str(cambio.get("orden_compra") or "").strip()
        total = _monto_escrito(cambio.get("total"))
        malos = []
        if not _RE_FACTURA.fullmatch(ref):
            malos.append(f"El número de factura «{ref}» no es válido: use solo números y letras.")
        if not _RE_OC.fullmatch(oc):
            malos.append(f"La OC «{oc}» no es válida: debe ser el número de la orden de compra de SAP.")
        if total is None:
            malos.append(f"El monto «{cambio.get('total')}» de la factura {original} no es válido.")
        if malos:
            errores.extend(malos)
            continue
        leido = {"referencia": original, "orden_compra": linea.get("orden_compra"), "total": linea.get("total")}
        if (ref, oc, total) == (original, str(linea.get("orden_compra") or ""), round(reglas.monto(linea.get("total")), 2)):
            continue
        # Lo que se avisó de la factura leída se vuelve a revisar con lo corregido
        revisar_de_nuevo = ("duplicado", "referencia") if ref != original else ("duplicado",)
        p["alertas"] = [a for a in p["alertas"] if not (a.get("referencia") == original and a.get("tipo") in revisar_de_nuevo)]
        if ref != original:
            # La serie que va antes del número en STOD ("SERIE-NÚMERO") se conserva
            stod_ref = str(linea.get("referencia_stod") or original)
            linea["referencia_stod"] = (stod_ref[:-len(original)] if stod_ref.endswith(original) else "") + ref
            linea.pop("repetida_en", None)
        linea.update(referencia=ref, orden_compra=oc, total=total, leido=leido)
    refs = [l["referencia"] for l in p["lineas"]]
    errores.extend(f"La factura {r} está dos veces en la contraseña." for r in sorted({r for r in refs if refs.count(r) > 1}))
    return errores


def _alertas_de_lineas_corregidas(p: dict, stod: FuenteStod) -> list[dict]:
    """Lo corregido a mano se comprueba como lo leído por el robot: que el número no sea el de la OC ni tenga otra
    contraseña, que la OC exista en SAP y sea del proveedor, y que las facturas de cada OC sumen su total en SAP
    (nunca se paga más ni menos que la OC)."""
    e = p["encabezado"]
    if not e.get("id_empresa"):
        raise StodNoDisponible("La propuesta no tiene la empresa de STOD.")
    corregidas = [l for l in p["lineas"] if l.get("leido")]
    ocs = sorted({l["orden_compra"] for l in corregidas})
    todas = sorted({str(l["orden_compra"]) for l in p["lineas"] if l.get("orden_compra")})
    numeros_oc = set(todas)
    alertas = [{"nivel": "bloqueo", "tipo": "referencia", "referencia": l["referencia"],
                "mensaje": f"El número de factura {l['referencia']} es el número de una orden de compra, no el de la "
                           "factura. Revise el documento."}
               for l in corregidas if l["referencia"] != l["leido"]["referencia"] and l["referencia"] in numeros_oc]
    alertas.extend(validar_en_stod(corregidas, [], e.get("proveedor_nit"), e["id_empresa"], stod))
    # Con una OC corregida, el bloqueo de la OC mal leída ya no aplica: se revisan de nuevo todas las de la contraseña
    p["alertas"] = [a for a in p["alertas"] if a.get("tipo") != "oc_sap"]
    alertas.extend(reglas.alertas_oc_en_sap(todas, stod.estado_ocs_sap(todas, e["id_empresa"]), e.get("proveedor_nit")))
    en_sap = stod.datos_ocs_sap(ocs, e["id_empresa"])
    moneda = e.get("moneda") or ""
    for oc in ocs:
        if oc not in en_sap:
            continue
        suma = round(sum(reglas.monto(l["total"]) for l in p["lineas"] if str(l.get("orden_compra")) == oc), 2)
        total_oc = round(float(en_sap[oc]["total"] or 0), 2)
        if abs(suma - total_oc) > 0.05:
            alertas.append({"nivel": "bloqueo", "tipo": "monto_oc", "referencia": None,
                            "mensaje": f"Las facturas de la OC {oc} suman {moneda}{suma:,.2f} y la OC en SAP es por "
                                       f"{moneda}{total_oc:,.2f}: corrija el monto o la OC."})
    return alertas


def aplicar_correcciones(propuesta: dict, correcciones: dict, stod: FuenteStod) -> tuple[dict, list[str]]:
    """Lo que quien valida puede corregir: el autorizador (de la lista de STOD), la fecha de cheque, quitar
    facturas y el número, la OC y el monto de una factura que el robot leyó mal. Lo corregido se vuelve a comprobar
    en STOD y SAP; si no se puede, queda como error y no se acepta. Devuelve (propuesta corregida, errores)."""
    import copy
    from datetime import datetime as _dt
    p = copy.deepcopy(propuesta)
    errores = []
    e = p["encabezado"]
    for a in p["alertas"]:
        a["nivel"] = reglas.nivel(a)
    codigo = correcciones.get("autorizador_codigo")
    if codigo and str(codigo) != str(e.get("autorizador_codigo") or ""):
        try:
            elegido = next((a for a in stod.autorizadores(e["id_empresa"]) if str(a["Autorizador"]) == str(codigo)), None) \
                if e.get("id_empresa") else None
        except StodNoDisponible:
            elegido = False
        if elegido is False:
            errores.append("No se pudo consultar STOD para comprobar el autorizador elegido.")
        elif not elegido:
            errores.append("El autorizador elegido no es un autorizador activo en STOD.")
        else:
            e["autorizador_codigo"], e["autorizador_nombre"] = elegido["Autorizador"], elegido["Nombre"].strip()
            p["alertas"] = [a for a in p["alertas"] if a.get("tipo") != "autorizador"]
    fecha = correcciones.get("fecha_cheque")
    if fecha and fecha != e.get("fecha_cheque"):
        try:
            _dt.strptime(fecha, "%Y-%m-%d")
            e["fecha_cheque"] = fecha
            p["alertas"] = [a for a in p["alertas"] if a.get("tipo") != "fecha_cheque"]
        except ValueError:
            errores.append("La fecha de cheque no es válida.")
    quitar = set(correcciones.get("lineas_quitadas") or [])
    if quitar:
        p["lineas"] = [l for l in p["lineas"] if l["referencia"] not in quitar]
        p["alertas"] = [a for a in p["alertas"] if not (a.get("referencia") and a["referencia"] in quitar)]
        if not p["lineas"]:
            errores.append("La contraseña debe tener al menos una factura.")
    editadas = correcciones.get("lineas_editadas") or {}
    if editadas:
        errores_lineas = _corregir_lineas(p, editadas)
        errores.extend(errores_lineas)
        if not errores_lineas and any(l.get("leido") for l in p["lineas"]):
            try:
                nuevas = _alertas_de_lineas_corregidas(p, stod)
                p["alertas"].extend(nuevas)
            except (StodNoDisponible, AttributeError):
                errores.append("No se pudieron comprobar en STOD y SAP las facturas corregidas. Inténtelo de nuevo.")
    if correcciones.get("revisado"):
        # Quien valida ya aplicó sus cambios: las alertas «revisar» quedan como revisadas
        for a in p["alertas"]:
            if a["nivel"] == "revisar":
                a["nivel"] = "revisada"
    p["total"] = round(sum(reglas.monto(l["total"]) for l in p["lineas"]), 2)
    p["estado"] = reglas.estado(p["alertas"])
    return p, errores


def propuesta_vigente(solicitud, stod: FuenteStod | None) -> tuple[dict | None, dict, list[str]]:
    """La propuesta con las correcciones que guardó quien valida: (vigente, validación, errores). Sin STOD se
    aplican igual la fecha y las facturas quitadas; el cambio de autorizador queda como error."""
    base = reglas.exigir_forma_de_pago(reglas.json_cargar(solicitud.propuesta))
    validacion = reglas.json_cargar(solicitud.validacion) or {}
    correcciones = validacion.get("correcciones") or {}
    if not base or not correcciones:
        if base:   # propuestas anteriores guardaban la falta de gerente como «bloqueo»
            for a in base.get("alertas") or []:
                a["nivel"] = reglas.nivel(a)
            base["estado"] = reglas.estado(base.get("alertas") or [])
        return base, validacion, []
    vigente, errores = aplicar_correcciones(base, correcciones, stod or _SinStod())
    return vigente, validacion, errores


def tercero_registrado(nit) -> bool:
    """El proveedor ya está en Facturas de terceros (con o sin guion en el NIT)."""
    from .models import ProveedorTercero
    nit = reglas.nit_limpio(nit)
    return bool(nit) and any(reglas.nit_limpio(p.nit) == nit for p in ProveedorTercero.query.all())


def datos_del_detalle(s, propuesta: dict | None, validacion: dict | None,
                      obtener_stod: Callable[[], FuenteStod | None]) -> dict:
    """Lo que la pantalla de detalle necesita para validar: la propuesta con las correcciones guardadas, la lista de
    gerentes de STOD (primero los de la cartera de Tesorería) y si se graba o es simulación."""
    from app.core.permisos import puede_operar
    d = {"puede_operar": puede_operar(), "editable": False, "vigente": None, "errores": [], "autorizadores": [],
         "cartera": [], "persona_sin_gerente": None, "tercero_registrado": False, "grabacion": False, "aviso_stod": None,
         "stod_nombre": "STOD"}
    if (validacion or {}).get("propuesta_validada") and s.estado_contrasena in ("VALIDADA", "GENERADA"):
        d["vigente"] = validacion["propuesta_validada"]
    if propuesta and any(a.get("tipo") == "tercero" for a in propuesta.get("alertas") or []):
        d["tercero_registrado"] = tercero_registrado((propuesta.get("encabezado") or {}).get("proveedor_nit") or s.nit)
    if not (propuesta and d["puede_operar"] and s.estado_contrasena in ("PENDIENTE", "ERROR")):
        return d
    d["editable"] = True
    stod = obtener_stod()
    try:
        d["vigente"], _, d["errores"] = propuesta_vigente(s, stod)
    except (KeyError, TypeError, ValueError):
        d["errores"] = ["No se pudieron aplicar las correcciones guardadas: revise y vuelva a aplicarlas."]
    from .models import Autorizador
    mapeo = Autorizador.query.all()
    d["persona_sin_gerente"] = reglas.persona_sin_gerente(s.propuesta, mapeo)
    id_empresa = (propuesta.get("encabezado") or {}).get("id_empresa")
    if stod is None:
        d["aviso_stod"] = "STOD no está configurado: no se puede elegir el gerente ni aceptar."
    elif id_empresa:
        try:
            cartera = {reglas.normal(m.gerente) for m in mapeo}
            lista = sorted(stod.autorizadores(id_empresa), key=lambda a: a["Nombre"])
            d["cartera"] = [a for a in lista if reglas.normal(a["Nombre"]) in cartera]
            d["autorizadores"] = [a for a in lista if reglas.normal(a["Nombre"]) not in cartera]
        except StodNoDisponible as exc:
            d["aviso_stod"] = f"{exc} No se puede elegir el gerente ahora."
    try:
        config = configuracion.leer()
        d["grabacion"], d["stod_nombre"] = config.grabar, config.nombre
    except ConfiguracionIncompleta:
        pass
    return d
