"""STOD de pruebas, solo lectura: el gerente vigente de las contraseñas que grabó el prototipo.

Las consultas son las del prototipo (``stod_db_service.contrasenas_actuales`` y
``autorizadores_stod``, commit ``6e6193b``). Como allí, ``_consultar`` rechaza todo lo que no sea un
``SELECT``: esta conexión nunca modifica STOD.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import Any, Protocol

from .configuracion import ConfiguracionStod

# SQL Server admite hasta 2,100 parámetros por consulta: un rango largo puede traer más contraseñas.
LOTE = 500

_PALABRAS_PROHIBIDAS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|EXEC|EXECUTE|TRUNCATE|CREATE|GRANT|INTO)\b", re.I)

_SQL_CONTRASENAS = (
    "SELECT M.Contrasena, M.Estado, M.Fecha, M.IdEmpresa, M.Moneda, M.Serie, M.Numero, M.Autorizador, "
    "(UPPER(A.Nombre) + ' - ' + U.Nombre) AS AutorizadorNombre "
    "FROM CPRO_ContrasenasMaestro M WITH (NOLOCK) "
    "LEFT JOIN CPRO_Autorizadores A WITH (NOLOCK) ON A.Autorizador = M.Autorizador "
    "LEFT JOIN CPRO_Unidades U WITH (NOLOCK) ON U.Unidad = A.Unidad "
    "WHERE M.Contrasena IN ({marcas})")

_SQL_AUTORIZADORES = (
    "SELECT T0.Autorizador, (T0.Nombre + ' - ' + T1.Nombre) AS Nombre, T0.Correo, T0.EnviarCorreo "
    "FROM CPRO_Autorizadores T0 WITH (NOLOCK) INNER JOIN CPRO_Unidades T1 WITH (NOLOCK) ON T0.Unidad = T1.Unidad "
    "WHERE T0.Tipo = 'A' AND T0.Estado = 'A' AND T0.Id_Empresa = ? AND T0.UsuarioBaja IS NULL")


class StodNoDisponible(RuntimeError):
    """STOD no respondió. El mensaje se puede mostrar tal cual: no lleva detalles técnicos."""


class FuenteStod(Protocol):
    def contrasenas_actuales(self, ids: Iterable[Any]) -> dict[int, dict]: ...

    def autorizadores(self, id_empresa: int) -> list[dict]: ...


def _conectar_pyodbc(cadena: str, timeout: int):
    import pyodbc

    return pyodbc.connect(cadena, timeout=timeout)


class StodPruebas:
    def __init__(self, config: ConfiguracionStod, conectar: Callable[..., Any] = _conectar_pyodbc):
        self._config = config
        self._conectar = conectar

    def _cadena(self) -> str:
        c = self._config
        return (f"DRIVER={{{c.driver}}};SERVER={c.servidor};DATABASE={c.base};"
                f"UID={c.usuario};PWD={c.contrasena};TrustServerCertificate=yes;")

    def _consultar(self, sql: str, params: Iterable[Any] = ()) -> list[dict]:
        if not re.match(r"^\s*SELECT\b", sql, re.I) or ";" in sql or _PALABRAS_PROHIBIDAS.search(sql):
            raise ValueError("En STOD solo se permiten consultas SELECT.")
        try:
            conexion = self._conectar(self._cadena(), self._config.timeout)
        except Exception as exc:
            # El error del driver puede traer la cadena de conexión: no se propaga su texto.
            raise StodNoDisponible("No se pudo consultar STOD de pruebas.") from exc
        try:
            cursor = conexion.cursor()
            cursor.execute(sql, tuple(params))
            columnas = [d[0] for d in cursor.description or ()]
            return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]
        except Exception as exc:
            raise StodNoDisponible("No se pudo consultar STOD de pruebas.") from exc
        finally:
            try:
                conexion.close()
            except Exception:
                pass

    def contrasenas_actuales(self, ids: Iterable[Any]) -> dict[int, dict]:
        """Estado actual y gerente vigente de cada contraseña por su id interno de STOD."""
        ids = sorted({int(i) for i in ids if str(i or "").isdigit()})
        actuales: dict[int, dict] = {}
        for inicio in range(0, len(ids), LOTE):
            lote = ids[inicio:inicio + LOTE]
            filas = self._consultar(_SQL_CONTRASENAS.format(marcas=",".join("?" * len(lote))), lote)
            actuales.update({f["Contrasena"]: f for f in filas})
        return actuales

    def autorizadores(self, id_empresa: int) -> list[dict]:
        """Autorizadores tipo A activos de la empresa, con su nombre y unidad."""
        return self._consultar(_SQL_AUTORIZADORES, (id_empresa,))
