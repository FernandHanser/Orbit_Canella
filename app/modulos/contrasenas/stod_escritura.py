"""Escrituras en STOD de PRUEBAS: cambiar el autorizador y anular una contraseña.

Copia fiel de ``cambiar_autorizador`` y ``anular_contrasena`` de ``stod_db_service.py`` del prototipo (commit
``6e6193b``). Autorizado por el responsable el 02/12/2026, solo para STOD de pruebas (constitución, principio 5).

Los procedimientos oficiales (``CPRO_CambiarAutorizador``, ``CPRO_AnularContrasenas``) buscan la contraseña por
«Serie-Número» sin mirar empresa ni estado, y el de anular responde «satisfactoriamente» aunque no anule nada. Por
eso, dentro de una transacción y con la fila bloqueada, antes se comprueba lo que ellos no comprueban, y después,
que el cambio quedó grabado. Si algo falla se deshace todo.

Candado doble: el servidor configurado tiene que ser el de pruebas, y la conexión real tiene que ser
SRV-DESAIT5/STOD_SAPBONE. Contra cualquier otro servidor no se ejecuta ningún procedimiento.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .configuracion import ConfiguracionStod
from .stod import _conectar_pyodbc

SERVIDOR_PRUEBAS = "128.1.200.70"
CONEXION_PRUEBAS = ("SRV-DESAIT5", "STOD_SAPBONE")


class EscrituraBloqueada(RuntimeError):
    """No se escribió nada en STOD. El mensaje se puede mostrar a la persona."""


class GrabadorStodPruebas:
    def __init__(self, config: ConfiguracionStod, conectar: Callable[..., Any] | None = None):
        self._config = config
        self._conectar = conectar or _conectar_pyodbc

    def _cadena(self) -> str:
        c = self._config
        return (f"DRIVER={{{c.driver}}};SERVER={c.servidor};DATABASE={c.base};"
                f"UID={c.usuario};PWD={c.contrasena};TrustServerCertificate=yes;")

    def _abrir(self, accion: str):
        if self._config.servidor != SERVIDOR_PRUEBAS:
            raise EscrituraBloqueada(f"{accion} bloqueado: el servidor configurado no es el de STOD de pruebas.")
        try:
            conn = self._conectar(self._cadena(), self._config.timeout)
        except Exception as exc:
            raise EscrituraBloqueada("No se pudo conectar a STOD de pruebas.") from exc
        conn.autocommit = False
        cur = conn.cursor()
        cur.execute("SELECT @@SERVERNAME, DB_NAME()")
        servidor, base = cur.fetchone()
        if (str(servidor).upper(), str(base).upper()) != CONEXION_PRUEBAS:
            conn.close()
            raise EscrituraBloqueada(f"{accion} bloqueado: la conexión no es la base de STOD de pruebas.")
        return conn, cur

    @staticmethod
    def _salida_sp(cur):
        """Último resultado del lote (tipo y mensaje del procedimiento); salta los SELECT intermedios."""
        fila = None
        while True:
            if cur.description:
                fila = cur.fetchone()
            if not cur.nextset():
                return fila

    def _unica_y_vigente(self, cur, contrasena_id: int, columnas: str, verbo: str):
        cur.execute(f"SELECT {columnas} FROM CPRO_ContrasenasMaestro WITH (UPDLOCK, HOLDLOCK) WHERE Contrasena = ?",
                    (int(contrasena_id),))
        fila = cur.fetchone()
        if not fila:
            raise EscrituraBloqueada("La contraseña ya no existe en STOD.")
        clave = f"{fila[0]}-{fila[1]}"   # el mismo texto con que el procedimiento busca la contraseña
        cur.execute("SELECT Contrasena FROM CPRO_ContrasenasMaestro WITH (UPDLOCK, HOLDLOCK) "
                    "WHERE (Serie + '-' + CONVERT(VARCHAR(10), Numero)) = ?", (clave,))
        iguales = [r[0] for r in cur.fetchall()]
        if iguales != [int(contrasena_id)]:
            raise EscrituraBloqueada(f"El número {clave.strip()} está repetido en STOD ({len(iguales)} contraseñas): "
                                     f"el procedimiento de STOD {verbo}, así que no se hace.")
        return fila, clave

    def cambiar_autorizador(self, contrasena_id: int, autorizador: int, usuario: str) -> dict:
        """Devuelve ``{"anterior", "nuevo", "nombre_nuevo"}``; lanza ``EscrituraBloqueada`` si no se cambió."""
        conn, cur = self._abrir("Cambio de autorizador")
        try:
            (serie, numero, id_empresa, estado, anterior), clave = self._unica_y_vigente(
                cur, contrasena_id, "Serie, Numero, IdEmpresa, Estado, Autorizador", "las cambiaría todas")
            if str(estado).strip() != "P":
                raise EscrituraBloqueada(f"La contraseña {clave.strip()} no está vigente.")
            cur.execute("SELECT COUNT(*) FROM CPRO_ContrasenasDetalle WHERE Contrasena = ? AND Estado IN (1, 2)",
                        (int(contrasena_id),))
            if cur.fetchone()[0]:
                raise EscrituraBloqueada("La contraseña ya tiene facturas autorizadas o provisionadas: no se puede cambiar su autorizador.")
            if int(autorizador) == int(anterior or 0):
                raise EscrituraBloqueada("El autorizador elegido es el mismo que ya tiene la contraseña.")
            cur.execute("SELECT (T0.Nombre + ' - ' + T1.Nombre) FROM CPRO_Autorizadores T0 "
                        "INNER JOIN CPRO_Unidades T1 ON T0.Unidad = T1.Unidad "
                        "WHERE T0.Autorizador = ? AND T0.Tipo = 'A' AND T0.Estado = 'A' AND T0.Id_Empresa = ? "
                        "AND T0.UsuarioBaja IS NULL", (int(autorizador), int(id_empresa)))
            activo = cur.fetchone()
            if not activo:
                raise EscrituraBloqueada("El autorizador elegido no está activo en la empresa de la contraseña.")
            cur.execute("SET NOCOUNT ON; DECLARE @t INT, @d VARCHAR(200); "
                        "EXEC dbo.CPRO_CambiarAutorizador @Contrasena = ?, @Autorizador = ?, @usuario = ?, "
                        "@MensajeTipo = @t OUTPUT, @MensajeDescripcion = @d OUTPUT; SELECT @t, @d;",
                        (clave, int(autorizador), usuario))
            salida = self._salida_sp(cur)
            if not salida or salida[0] != 1:
                raise EscrituraBloqueada(f"STOD no cambió el autorizador: {salida[1] if salida else 'sin respuesta'}")
            cur.execute("SELECT Autorizador FROM CPRO_ContrasenasMaestro WHERE Contrasena = ?", (int(contrasena_id),))
            if int(cur.fetchone()[0]) != int(autorizador):
                raise EscrituraBloqueada("El autorizador grabado no coincide con el elegido.")
            conn.commit()
            return {"anterior": anterior, "nuevo": int(autorizador), "nombre_nuevo": str(activo[0]).strip()}
        except Exception:
            _deshacer(conn)
            raise
        finally:
            conn.close()

    def anular_contrasena(self, contrasena_id: int, motivo: str, usuario: str) -> dict:
        """Devuelve ``{"contrasena", "fecha"}``; lanza ``EscrituraBloqueada`` si no se anuló."""
        motivo = (motivo or "").strip()
        if not motivo:
            raise EscrituraBloqueada("Escriba el motivo de la anulación.")
        conn, cur = self._abrir("Anulación")
        try:
            (serie, numero, estado), clave = self._unica_y_vigente(cur, contrasena_id, "Serie, Numero, Estado",
                                                                   "podría anular otra")
            if str(estado).strip() != "P":
                raise EscrituraBloqueada(f"La contraseña {clave.strip()} no está vigente.")
            cur.execute("SELECT Estado, COUNT(*) FROM CPRO_ContrasenasDetalle WITH (UPDLOCK, HOLDLOCK) "
                        "WHERE Contrasena = ? GROUP BY Estado", (int(contrasena_id),))
            estados = {int(e or 0): n for e, n in cur.fetchall()}
            if estados.get(1) or estados.get(2):
                raise EscrituraBloqueada("La contraseña ya tiene facturas autorizadas o provisionadas: no se puede anular.")
            if not estados.get(0):
                raise EscrituraBloqueada("La contraseña no tiene facturas pendientes: el procedimiento de STOD no la anularía.")
            cur.execute("SET NOCOUNT ON; DECLARE @t INT, @d VARCHAR(200); "
                        "EXEC dbo.CPRO_AnularContrasenas @Contrasena = ?, @Anu_Descripcion = ?, @Anu_Usuario = ?, @Usuario = ?, "
                        "@MensajeTipo = @t OUTPUT, @MensajeDescripcion = @d OUTPUT; SELECT @t, @d;",
                        (clave, motivo[:250], usuario, usuario))
            salida = self._salida_sp(cur)
            if not salida or salida[0] != 1:
                raise EscrituraBloqueada(f"STOD no anuló la contraseña: {salida[1] if salida else 'sin respuesta'}")
            cur.execute("SELECT Estado, Anu_Fecha FROM CPRO_ContrasenasMaestro WHERE Contrasena = ?", (int(contrasena_id),))
            estado_nuevo, fecha = cur.fetchone()
            if str(estado_nuevo).strip() != "A":
                raise EscrituraBloqueada("STOD respondió que sí, pero la contraseña no quedó anulada.")
            conn.commit()
            return {"contrasena": clave.strip(), "fecha": fecha}
        except Exception:
            _deshacer(conn)
            raise
        finally:
            conn.close()


def _deshacer(conn) -> None:
    try:
        conn.rollback()
    except Exception:   # si el procedimiento ya hizo ROLLBACK, no queda transacción abierta
        pass
