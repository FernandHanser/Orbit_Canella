"""Limpieza del panel el día del pase a producción (docs/PASE_PRODUCCION_CONTRASENAS.md §5).

La base sigue siendo la de pruebas y STOD pasa a producción: lo que el robot registró en pruebas no debe poder
grabarse en STOD de producción ni confundirse con lo nuevo. Se respalda y se borra solo lo operativo. La lista de
correos ya procesados no se toca: sin ella el robot volvería a procesar todo el buzón y crearía duplicados reales.
"""
from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from app.extensions import db

from .models import (AnulacionContrasena, Autorizador, CambioAutorizador, CorreoProcesado, DepartamentoGerente,
                     FacturaAcumulada, PersonaExcluida, ProveedorTercero, ReglaProveedor, Solicitud)

SE_BORRAN = (Solicitud, FacturaAcumulada, AnulacionContrasena, CambioAutorizador)
SE_CONSERVAN = (CorreoProcesado, Autorizador, DepartamentoGerente, PersonaExcluida, ReglaProveedor, ProveedorTercero)
FRASE_CONFIRMACION = "SALE A PRODUCCION"
# En producción está prohibido borrar: la limpieza solo corre contra la base AUTOMATE_CANELLA de pruebas.
SERVIDOR_BASE_PRUEBAS = "128.1.200.70"


class PaseNoPermitido(RuntimeError):
    """No se borró nada. El mensaje explica por qué."""


def revisar() -> dict:
    """Cuántos registros se borrarían y cuántos se conservan, por tabla. No cambia nada."""
    return {"se_borran": {m.__tablename__: m.query.count() for m in SE_BORRAN},
            "se_conservan": {m.__tablename__: m.query.count() for m in SE_CONSERVAN}}


def _valor(v):
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return str(v)
    return v


def respaldar(carpeta: Path) -> Path:
    """Copia completa (JSON) de las tablas que se van a borrar. Devuelve la ruta del archivo."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    tablas = {}
    for modelo in SE_BORRAN:
        columnas = [c.name for c in modelo.__table__.columns]
        tablas[modelo.__tablename__] = [
            {c: _valor(v) for c, v in zip(columnas, fila)}
            for fila in db.session.execute(modelo.__table__.select().order_by(*modelo.__table__.primary_key.columns))]
    respaldo = {"creado": datetime.now().isoformat(timespec="seconds"),
                "conteo": {t: len(f) for t, f in tablas.items()}, "tablas": tablas}
    ruta = carpeta / f"respaldo_pase_contrasenas_{datetime.now():%Y%m%d_%H%M%S}.json"
    ruta.write_text(json.dumps(respaldo, ensure_ascii=False, indent=1), encoding="utf-8")
    return ruta


def base_de_pruebas() -> bool:
    url = db.engine.url
    return url.get_backend_name() == "sqlite" or url.host == SERVIDOR_BASE_PRUEBAS


def limpiar(ruta_respaldo: Path, confirmacion: str) -> dict:
    """Borra las tablas operativas. Exige la base de pruebas, la frase de confirmación y un respaldo con
    exactamente los mismos registros que hay ahora (si entró algo después del respaldo, no se borra nada)."""
    if not base_de_pruebas():
        raise PaseNoPermitido("La base no es la de pruebas (128.1.200.70): en producción está prohibido borrar.")
    if (confirmacion or "").strip().upper() != FRASE_CONFIRMACION:
        raise PaseNoPermitido(f"Falta la confirmación: escriba «{FRASE_CONFIRMACION}».")
    ruta = Path(ruta_respaldo)
    if not ruta.is_file():
        raise PaseNoPermitido(f"No existe el respaldo {ruta}.")
    try:
        respaldo = json.loads(ruta.read_text(encoding="utf-8"))
        conteo = respaldo["conteo"]
        tablas = respaldo["tablas"]
    except (ValueError, KeyError, TypeError) as exc:
        raise PaseNoPermitido(f"El archivo {ruta.name} no es un respaldo del pase.") from exc
    actual = revisar()["se_borran"]
    if conteo != actual or any(len(tablas.get(t) or []) != n for t, n in actual.items()):
        raise PaseNoPermitido("El respaldo no coincide con lo que hay ahora (entraron o cambiaron registros): "
                              "vuelva a respaldar.")
    try:
        borrados = {m.__tablename__: m.query.delete(synchronize_session=False) for m in SE_BORRAN}
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return borrados
