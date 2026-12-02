"""Armado de la consulta de solicitudes: lo que depende de STOD o de la base.

Sigue el panel del prototipo (``dashboard`` y ``_gerentes_de_registros`` de ``panel_views.py``,
commit ``6e6193b``).
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date

from app.core.paginacion import POR_PAGINA, PaginaLista

from . import reglas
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


def _gerentes_con_aviso(solicitudes, obtener_stod: Callable[[], FuenteStod]) -> tuple[Gerentes, str | None]:
    """Gerentes y el aviso que corresponde: STOD caído o, si ni siquiera está configurado, qué falta."""
    aviso_configuracion = None
    try:
        stod = obtener_stod()
    except ConfiguracionIncompleta as exc:
        stod, aviso_configuracion = _SinStod(), f"STOD de pruebas no está configurado ({exc})."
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


def pantalla(args: Mapping[str, str], hoy: date, obtener_stod: Callable[[], FuenteStod]) -> Pantalla:
    """Lista de solicitudes del rango con sus filtros. Las tarjetas y las opciones de gerente cuentan
    todo el rango; la tabla, solo lo filtrado."""
    desde, hasta = reglas.rango(args.get("desde"), args.get("hasta"), hoy)
    inicio, fin = reglas.limites_utc(desde, hasta)
    todas = (Solicitud.query.filter(Solicitud.recibido >= inicio, Solicitud.recibido < fin)
             .order_by(Solicitud.recibido.desc(), Solicitud.id).all())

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
    lista = reglas.ordenar(lista)

    return Pantalla(
        desde=desde, hasta=hasta, estado=estado, gerente=gerente, opciones=opciones,
        pagina=PaginaLista(lista, _entero(args.get("pagina")) or 1, POR_PAGINA),
        conteos=reglas.contar_correos(todas), correos_tabla=reglas.correos_distintos(lista),
        gerentes=g.gerentes, vigentes=g.vigentes, aviso=aviso)


def control(args: Mapping[str, str], hoy: date) -> dict:
    """Control de correos del mes (spec 004, RF-3 a RF-7): una sola consulta a la base."""
    anio, mes = reglas.mes_elegido(args.get("mes"), hoy)
    inicio, fin = reglas.limites_mes_utc(anio, mes)
    filas = (Solicitud.query.filter(Solicitud.recibido >= inicio, Solicitud.recibido < fin)
             .order_by(Solicitud.recibido).all())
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
        r["aviso"] = f"STOD de pruebas no está configurado ({exc})."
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
    Autorizadores, se le deja como corrección, igual que si lo eligiera quien valida. No toca STOD.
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
        validacion["correcciones"] = correcciones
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
