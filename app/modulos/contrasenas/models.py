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


class PersonaExcluida(db.Model):
    """Persona que hace OC pero no es de Tesorería: el robot rechaza sus solicitudes nuevas sin avisar al
    proveedor, en vez de dejarlas en «Empleados nuevos por asignar» cada vez. Se compara el nombre exacto (sin
    tildes ni mayúsculas) para no excluir a alguien de nombre parecido."""

    __tablename__ = "CONTRASENAS_PERSONAS_EXCLUIDAS"
    __table_args__ = (
        db.PrimaryKeyConstraint("id", name="PK_CONTRASENAS_PERSONAS_EXCLUIDAS"),
        db.UniqueConstraint("persona", name="UQ_CONTRASENAS_PERSONAS_EXCLUIDAS_persona"),
    )

    id = db.Column(db.Integer)
    persona = db.Column(db.Unicode(100), nullable=False)
    usuario = db.Column(db.Unicode(60))
    fecha = db.Column(_FECHA, default=lambda: reglas.a_hora_local(datetime.now(timezone.utc).replace(tzinfo=None)))


class DepartamentoGerente(db.Model):
    """Gerente que autoriza las OC de un departamento (el «Departamento:» impreso en la OC). Solo se usa cuando quien
    hizo la OC tiene varios gerentes en Autorizadores y ese gerente es uno de ellos. Se registra a mano o se aprende
    al aceptar una contraseña de esa persona (``origen``)."""

    __tablename__ = "CONTRASENAS_GERENTE_POR_DEPARTAMENTO"
    __table_args__ = (
        db.PrimaryKeyConstraint("id", name="PK_CONTRASENAS_GERENTE_POR_DEPARTAMENTO"),
        db.UniqueConstraint("departamento", name="UQ_CONTRASENAS_GERENTE_POR_DEPARTAMENTO_departamento"),
    )

    id = db.Column(db.Integer)
    departamento = db.Column(db.Unicode(150), nullable=False)
    gerente = db.Column(db.Unicode(200), nullable=False)
    origen = db.Column(db.Unicode(20), nullable=False, default="manual")   # manual | aprendido
    usuario = db.Column(db.Unicode(60))
    fecha = db.Column(_FECHA, default=lambda: reglas.a_hora_local(datetime.now(timezone.utc).replace(tzinfo=None)))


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


class FacturaAcumulada(db.Model):
    """Cada factura recibida por NIT y número (para los duplicados) y lo recibido por OC (entregas parciales). La
    llena el robot; al rechazar una solicitud se borran aquí sus facturas para que el proveedor pueda reenviarlas.
    La tabla es la del prototipo, adoptada sin cambios."""

    __tablename__ = "CONTRASENAS_FACTURAS_BACKLOG"
    __table_args__ = (db.PrimaryKeyConstraint("id_transaccion", name="PK_CONTRASENAS_FACTURAS_BACKLOG"),)

    id_transaccion = db.Column(db.Unicode(150))                      # "<NIT>_<factura>"
    nit_proveedor = db.Column(db.Unicode(50), nullable=False)
    numero_factura = db.Column(db.Unicode(100), nullable=False)
    orden_compra = db.Column(db.Unicode(100))
    monto_esperado = db.Column(db.Numeric(18, 2), nullable=False)
    monto_recibido_acumulado = db.Column(db.Numeric(18, 2))
    monto_pendiente = db.Column(db.Numeric(18, 2), nullable=False)
    estado = db.Column(db.Unicode(50), nullable=False)
    fecha_ultimo_ingreso = db.Column(_FECHA)


class CorreoProcesado(db.Model):
    """Correo del buzón que un robot ya tomó. ``msg_id`` es único: el robot reserva el correo aquí antes de
    procesarlo, así no lo toma dos veces ni lo toman a la vez el de ORBIT y el del prototipo. La tabla es la del
    prototipo, adoptada sin cambios."""

    __tablename__ = "CONTRASENAS_CORREOS_PROCESADOS"
    __table_args__ = (
        db.PrimaryKeyConstraint("id", name="PK_CONTRASENAS_CORREOS_PROCESADOS"),
        db.UniqueConstraint("msg_id", name="UQ_CONTRASENAS_CORREOS_PROCESADOS_msg_id"),
        db.Index("IX_CONTRASENAS_CORREOS_PROCESADOS_internet_message_id", "internet_message_id"),
    )

    id = db.Column(db.Integer)
    msg_id = db.Column(db.Unicode(255), nullable=False)
    internet_message_id = db.Column(db.Unicode(450))   # Message-ID: no cambia aunque el correo se mueva de carpeta
    remitente = db.Column(db.Unicode(255))
    asunto = db.Column(db.Unicode(500))
    fecha_recibido = db.Column(_FECHA)
    fecha_procesado = db.Column(_FECHA, default=lambda: reglas.a_hora_local(datetime.now(timezone.utc).replace(tzinfo=None)))


class ReglaProveedor(db.Model):
    """Expresiones con que se leen el número y el total de las facturas: la fila ``DEFAULT`` y las especiales por
    NIT. La tabla es la del prototipo (``CONTRASENAS_PROVEEDORES_CONFIG``), adoptada sin cambios."""

    __tablename__ = "CONTRASENAS_PROVEEDORES_CONFIG"
    __table_args__ = (db.PrimaryKeyConstraint("nit_proveedor", name="PK_CONTRASENAS_PROVEEDORES_CONFIG"),)

    nit_proveedor = db.Column(db.Unicode(50))
    nombre_proveedor = db.Column(db.Unicode(200))
    reglas_json = db.Column(db.UnicodeText)
