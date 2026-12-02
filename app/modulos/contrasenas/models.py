"""Tablas del módulo Contraseñas de pago.

``CONTRASENAS_SOLICITUDES`` la creó el prototipo en AUTOMATE_CANELLA y ya tiene su historial:
el módulo la adopta tal como está. Los atributos van en español y apuntan a las columnas
originales, que están en inglés, para no cambiar la tabla compartida.
"""
from sqlalchemy.dialects import mssql

from app.extensions import db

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
