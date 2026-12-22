"""Indicadores mensuales por llamada y centro de costo."""
import json
from calendar import monthrange
from collections import Counter
from datetime import datetime, timedelta
from statistics import median

from .models import Aseguradora, CodigoAseguradora, Paquete


def _inicio(mes, desplazamiento):
    anio, indice = divmod(mes.year * 12 + mes.month - 1 + desplazamiento, 12)
    # Guatemala mantiene UTC-6 todo el año. En la base se guarda UTC sin zona.
    return datetime(anio, indice + 1, 1, 6)


def _faltantes(texto):
    try:
        datos = json.loads(texto or "[]")
        obligatorios = [d for d in datos if d["obligatorio"]]
        if obligatorios and all(isinstance(d["presente"], bool) and isinstance(d["documento"], str)
                                for d in obligatorios):
            return {d["documento"] for d in obligatorios if not d["presente"]}
    except (ValueError, TypeError, KeyError):
        return None
    return None


def resumen(mes, ceco):
    inicio, fin = _inicio(mes, 0), _inicio(mes, 1)
    base = Paquete.query.filter(Paquete.ceco == ceco)
    filas = base.with_entities(
        Paquete.creado_en, Paquete.call_id, Paquete.aseguradora_nombre, Paquete.segundos_armado,
        Paquete.checklist, Paquete.enviado_en, Paquete.aseguradora_codigo
    ).filter(Paquete.creado_en >= inicio, Paquete.creado_en < fin).order_by(Paquete.creado_en, Paquete.id)
    primeros, enviados, cantidades = {}, set(), Counter()
    paquetes = 0
    for fila in filas:
        paquetes += 1
        primeros.setdefault(fila.call_id, fila)
        if fila.enviado_en and fila.enviado_en < fin:
            enviados.add(fila.call_id)

    nombres = dict(CodigoAseguradora.query.join(CodigoAseguradora.aseguradora).with_entities(
        CodigoAseguradora.codigo, Aseguradora.nombre).all())
    tiempos = []
    diarios = [0] * monthrange(mes.year, mes.month)[1]
    evaluables = completos = 0
    for p in primeros.values():
        diarios[(p.creado_en - timedelta(hours=6)).day - 1] += 1
        nombre = nombres.get(p.aseguradora_codigo) or p.aseguradora_nombre.strip() or p.aseguradora_codigo
        if nombre:
            cantidades[nombre] += 1
        if p.segundos_armado is not None and p.segundos_armado >= 0:
            tiempos.append(p.segundos_armado)
        faltan = _faltantes(p.checklist)
        if faltan is not None:
            evaluables += 1
            completos += not faltan


    meses = {_inicio(mes, n).strftime("%Y-%m"): set() for n in range(-5, 1)}
    anteriores = base.with_entities(Paquete.creado_en, Paquete.call_id).filter(
        Paquete.creado_en >= _inicio(mes, -5), Paquete.creado_en < inicio)
    for fecha, llamada in anteriores:
        meses[(fecha - timedelta(hours=6)).strftime("%Y-%m")].add(llamada)
    meses[mes.strftime("%Y-%m")].update(primeros)
    pico = max(diarios)
    return dict(total=len(primeros), paquetes=paquetes, enviados=len(enviados),
                diarios=diarios, pico=pico, primeros_diez=sum(diarios[:10]),
                picos=[dia for dia, n in enumerate(diarios, 1) if n and n == pico],
                evaluables=evaluables, completos=completos,
                principales=sorted(cantidades.items(), key=lambda par: (-par[1], par[0].casefold()))[:5],
                mediana=divmod(round(median(tiempos)), 60) if tiempos else None,
                rapidos=sum(t <= 300 for t in tiempos), medidos=len(tiempos),
                evolucion=[(m, len(ids)) for m, ids in meses.items()])
