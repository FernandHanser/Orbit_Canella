"""Candado de archivo que una ejecución sostiene mientras corre, para saber si su proceso sigue vivo.

La fila ``en_curso`` de ``HUB_EJECUCIONES`` no sabe si su proceso existe todavía: si Windows lo corta
(ventana cerrada, tarea detenida, reinicio), la fila se queda y el módulo no vuelve a correr hasta
``EJECUCIONES_INTERRUMPIDAS_HORAS``. El sistema operativo, en cambio, suelta por sí solo el candado de
un archivo cuando muere el proceso que lo tenía.

Cada ejecución escribe su id en ``<modulo>.lock`` y lo deja bloqueado hasta terminar. Si otro proceso
del **mismo equipo** encuentra el archivo libre y con el id de la fila en curso, el dueño ya no existe.
Una fila iniciada en otro equipo nunca coincide con el archivo local: para esa se espera el plazo.
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import BinaryIO


def _bloquear(archivo: BinaryIO) -> bool:
    try:
        if os.name == "nt":
            import msvcrt
            archivo.seek(0)
            msvcrt.locking(archivo.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(archivo.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _desbloquear(archivo: BinaryIO) -> None:
    try:
        if os.name == "nt":
            import msvcrt
            archivo.seek(0)
            msvcrt.locking(archivo.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(archivo.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass


def _abrir(ruta: Path) -> BinaryIO:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    return open(ruta, "a+b", buffering=0)


def tomar(ruta: Path, ejecucion_id: str, espera: float = 2.0) -> BinaryIO | None:
    """Bloquea ``ruta`` y escribe ``ejecucion_id``. Devuelve el archivo abierto, para :func:`soltar`.

    Devuelve None si no pudo (disco lleno, sin permiso, otro proceso lo retiene más de ``espera``
    segundos). La ejecución sigue igual: solo pierde la detección rápida y queda el plazo de horas.
    Se reintenta un momento porque :func:`duenio_terminado` lo bloquea unos microsegundos al revisar.
    """
    try:
        archivo = _abrir(ruta)
    except OSError:
        return None
    limite = time.monotonic() + espera
    while not _bloquear(archivo):
        if time.monotonic() >= limite:
            archivo.close()
            return None
        time.sleep(0.05)
    try:
        archivo.truncate(0)
        archivo.write(ejecucion_id.encode("ascii"))
    except OSError:
        soltar(archivo)
        return None
    return archivo


def soltar(archivo: BinaryIO | None) -> None:
    if archivo is None:
        return
    try:
        _desbloquear(archivo)
    finally:
        archivo.close()


def duenio_terminado(ruta: Path, ejecucion_id: str) -> bool:
    """True si el proceso de este equipo que corría ``ejecucion_id`` ya no existe.

    Ante cualquier duda (no hay archivo, está bloqueado, guarda otro id, no se puede leer) responde
    False: es preferible esperar el plazo de horas a cortar una corrida viva.
    """
    if not ruta.exists():
        return False
    try:
        archivo = _abrir(ruta)
    except OSError:
        return False
    try:
        if not _bloquear(archivo):
            return False
        try:
            archivo.seek(0)
            return archivo.read().decode("ascii", "ignore").strip() == ejecucion_id
        finally:
            _desbloquear(archivo)
    except OSError:
        return False
    finally:
        archivo.close()
