"""Tablas del módulo Contraseñas de pago.

``CONTRASENAS_SOLICITUDES`` la creó el prototipo en AUTOMATE_CANELLA y ya tiene su historial:
el módulo la adopta tal como está. Los atributos van en español y apuntan a las columnas
originales, que están en inglés, para no cambiar la tabla compartida.
"""
from datetime import datetime, timezone

from sqlalchemy.dialects import mssql

from app.extensions import db

from . import reglas

# En SQL Server las fechas del prototipo son DATETIME2; sin la variante, SQLAlchemy usaría DATETIME
# y una comparación de Alembic contra la base real vería una diferencia que no existe.
_FECHA = db.DateTime().with_variant(mssql.DATETIME2(), "mssql")


class Solicitud(db.Model):
    """Una contraseña propuesta por correo y por proveedor. Si un correo generó varias, comparten el
    inicio de ``msg_id`` (``<id del correo>#OC-…``)."""

    __tablename__ = "CONTRASENAS_SOLICITUDES"
    __table_args__ = (
        db.PrimaryKeyConstraint("id", name="PK_CONTRASENAS_SOLICITUDES"),
        db.UniqueConstraint("msg_id", name="UQ_CONTRASENAS_SOLICITUDES_msg_id"),
    )

    id = db.Column(db.Integer)
    msg_id = db.Column(db.Unicode(255), nullable=False)
    remitente = db.Column("sender", db.Unicode(255), nullable=False)
    asunto = db.Column("subject", db.Unicode(500), nullable=False)
    recibido = db.Column("date_received", _FECHA, nullable=False)  # UTC
    estado = db.Column("status", db.Unicode(50), nullable=False)  # Aceptada | Rechazada
    motivo = db.Column("missing_docs", db.Unicode(1000))
    notificacion = db.Column(db.Unicode(255))
    propuesta = db.Column("contrasena_propuesta", db.UnicodeText)  # JSON
    estado_contrasena = db.Column(db.Unicode(30))
    validacion = db.Column(db.UnicodeText)  # JSON
    correo_movido = db.Column(db.Unicode(60))
    empresa = db.Column("extracted_empresa", db.Unicode(150))
    nit = db.Column("extracted_nit", db.Unicode(50))
    ordenes_compra = db.Column("extracted_oc", db.UnicodeText)
    facturas = db.Column("extracted_factura", db.UnicodeText)
    carpeta = db.Column("file_path", db.Unicode(500))
    creado_en = db.Column("created_at", _FECHA)  # hora de Guatemala, como lo guardaba el prototipo


class ProveedorTercero(db.Model):
    """Proveedor cuyas OC pueden incluir facturas emitidas por otro NIT (una agencia de viajes con boletos de la
    aerolínea, por ejemplo). La tabla es la del prototipo, adoptada sin cambios."""

    __tablename__ = "CONTRASENAS_PROVEEDORES_TERCEROS"
    __table_args__ = (db.PrimaryKeyConstraint("nit_proveedor", name="PK_CONTRASENAS_PROVEEDORES_TERCEROS"),)

    nit = db.Column("nit_proveedor", db.Unicode(50))
    nombre = db.Column("nombre_proveedor", db.Unicode(200))
    motivo = db.Column(db.Unicode(255))
    creado_en = db.Column("created_at", _FECHA, default=lambda: reglas.a_hora_local(datetime.now(timezone.utc).replace(tzinfo=None)))


class Autorizador(db.Model):
    """Persona (como aparece en «OC realizada por») y su gerente autorizador de STOD. Una persona puede tener
    varios gerentes; lo que no se repite es la pareja. La tabla es la del prototipo, adoptada sin cambios."""

    __tablename__ = "CONTRASENAS_MAPEO_AUTORIZADOR"
    __table_args__ = (
        db.PrimaryKeyConstraint("id", name="PK_CONTRASENAS_MAPEO_AUTORIZADOR"),
        db.UniqueConstraint("persona", "autorizador_stod", name="UQ_CONTRASENAS_MAPEO_AUTORIZADOR_persona_gerente"),
    )

    id = db.Column(db.Integer)
    persona = db.Column(db.Unicode(100), nullable=False)
    gerente = db.Column("autorizador_stod", db.Unicode(200), nullable=False)


class CambioAutorizador(db.Model):
    """Historial de los cambios de autorizador hechos desde el módulo: STOD solo guarda el último."""

    __tablename__ = "CONTRASENAS_CAMBIOS_AUTORIZADOR"
    __table_args__ = (db.PrimaryKeyConstraint("id", name="PK_CONTRASENAS_CAMBIOS_AUTORIZADOR"),)

    id = db.Column(db.Integer)
    contrasena = db.Column(db.Unicode(30), nullable=False)          # "A-87768"
    id_contrasena = db.Column(db.Integer, nullable=False)           # id interno de STOD
    id_empresa = db.Column(db.Integer)
    proveedor = db.Column(db.Unicode(200))
    autorizador_anterior = db.Column(db.Unicode(200))
    autorizador_nuevo = db.Column(db.Unicode(200), nullable=False)
    personas = db.Column(db.Unicode(500))                            # asignaciones de Autorizadores actualizadas
    equipo = db.Column(db.Unicode(60))                               # usuario de ORBIT y su equipo
    fecha = db.Column(_FECHA, default=lambda: reglas.a_hora_local(datetime.now(timezone.utc).replace(tzinfo=None)))


class AnulacionContrasena(db.Model):
    """Historial de las anulaciones hechas desde el módulo: STOD solo guarda la última en el maestro."""

    __tablename__ = "CONTRASENAS_ANULACIONES"
    __table_args__ = (db.PrimaryKeyConstraint("id", name="PK_CONTRASENAS_ANULACIONES"),)

    id = db.Column(db.Integer)
    contrasena = db.Column(db.Unicode(30), nullable=False)
    id_contrasena = db.Column(db.Integer, nullable=False)
    id_empresa = db.Column(db.Integer)
    proveedor = db.Column(db.Unicode(200))
    total = db.Column(db.Unicode(40))                                # "Q 2,448.67"
    autorizador = db.Column(db.Unicode(200))
    motivo = db.Column(db.Unicode(250), nullable=False)
    log_id = db.Column(db.Integer)                                   # solicitud del módulo, si la generó el robot
    equipo = db.Column(db.Unicode(60))
    fecha = db.Column(_FECHA, default=lambda: reglas.a_hora_local(datetime.now(timezone.utc).replace(tzinfo=None)))
