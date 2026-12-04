"""contrasenas: adopta las tablas del robot del prototipo (correos procesados y reglas de lectura por proveedor)

``CONTRASENAS_CORREOS_PROCESADOS`` evita leer dos veces un correo del buzón (``msg_id`` único: también impide que el
robot de ORBIT y el del prototipo tomen el mismo correo). ``CONTRASENAS_PROVEEDORES_CONFIG`` guarda las expresiones
con que se lee el número y el total de las facturas (regla ``DEFAULT`` y las especiales por NIT). Igual que
92d0d990a400: en AUTOMATE_CANELLA ya existen y no se tocan; en una base nueva se crean, y las reglas con las mismas
filas que cargó el prototipo en producción (``tools/migracion_automate/03_insert_catalogos_produccion.sql``). Al
deshacerla se borra cada tabla solo si está vacía (o, la de reglas, si solo tiene esas filas).

Revision ID: b5c1e7d93a20
Revises: 92d0d990a400
Create Date: 2026-12-02 21:00:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql


revision = 'b5c1e7d93a20'
down_revision = '92d0d990a400'
branch_labels = None
depends_on = None

CORREOS = 'CONTRASENAS_CORREOS_PROCESADOS'
REGLAS = 'CONTRASENAS_PROVEEDORES_CONFIG'
_FECHA = sa.DateTime().with_variant(mssql.DATETIME2(), 'mssql')
REGLAS_INICIALES = [
    ('DEFAULT', 'Regla Estandar',
     '{"factura_regex": ["(?<!compra\\\\s)(?<!\\\\w)N[A-Za-z/\\\\\\\\\\\\\\\\]{0,6}(?:M)?ERO(?:[\\\\s]*(?:DE\\\\s+DTE))?[\\\\s:]*([0-9]{5,20})", "(?:Factura\\\\s+)?N[u\\u00fa]mero\\\\s+de\\\\s+Factura[\\\\s:]*([0-9]{5,20})", "\\\\b([0-9]{8,15})(?:SERIE|N.?MERO)", "(?:Factura\\\\s+Electr.?nica|Factura\\\\s+No\\\\.?|Factura\\\\s*#|No\\\\.\\\\s*(?!\\\\s*\\\\d{1,3}\\\\s*/)|N[o\\u00ba]\\\\.\\\\s*)[\\\\s:]*([0-9]{5,20})", "\\\\bN.?MERO(?:[\\\\s]*(?:DE\\\\s+DTE))?[\\\\s:]*([0-9]{5,20})"], "total_regex": "(?<!SUB-)(?<!SUB)(?<!SUB )\\\\bTOTAL(?:ES)?\\\\b", "total_valor_regex": "(?<![0-9.,])([0-9]{1,3}(?:,[0-9]{3})*\\\\.[0-9]{2})\\\\b"}'),
    ('60010207', 'G4S DOCUMENTA SOCIEDAD ANONIMA',
     '{"factura_regex": ["(?<!\\\\w)N[A-Za-z/\\\\\\\\]{0,6}(?:M)?ERO(?:[\\\\s]*(?:DE\\\\s+DTE))?[\\\\s:]*([0-9]{5,20})"], "total_regex": "(?<!SUB-)(?<!SUB)(?<!SUB )\\\\bTOTAL(?:ES)?\\\\b", "total_valor_regex": "(?<![0-9.,])([0-9]{1,3}(?:,[0-9]{3})*\\\\.[0-9]{2})\\\\b"}'),
]


def _existe(tabla) -> bool:
    return sa.inspect(op.get_bind()).has_table(tabla)


def upgrade():
    if not _existe(CORREOS):
        op.create_table(CORREOS,
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('msg_id', sa.Unicode(length=255), nullable=False),
        sa.Column('internet_message_id', sa.Unicode(length=450), nullable=True),
        sa.Column('remitente', sa.Unicode(length=255), nullable=True),
        sa.Column('asunto', sa.Unicode(length=500), nullable=True),
        sa.Column('fecha_recibido', _FECHA, nullable=True),
        sa.Column('fecha_procesado', _FECHA, nullable=True),
        sa.PrimaryKeyConstraint('id', name='PK_CONTRASENAS_CORREOS_PROCESADOS'),
        sa.UniqueConstraint('msg_id', name='UQ_CONTRASENAS_CORREOS_PROCESADOS_msg_id')
        )
        op.create_index('IX_CONTRASENAS_CORREOS_PROCESADOS_internet_message_id', CORREOS, ['internet_message_id'])
    if not _existe(REGLAS):
        tabla = op.create_table(REGLAS,
        sa.Column('nit_proveedor', sa.Unicode(length=50), nullable=False),
        sa.Column('nombre_proveedor', sa.Unicode(length=200), nullable=True),
        sa.Column('reglas_json', sa.UnicodeText(), nullable=True),
        sa.PrimaryKeyConstraint('nit_proveedor', name='PK_CONTRASENAS_PROVEEDORES_CONFIG')
        )
        op.bulk_insert(tabla, [dict(nit_proveedor=n, nombre_proveedor=nombre, reglas_json=j)
                               for n, nombre, j in REGLAS_INICIALES])


def _filas(tabla) -> int:
    return op.get_bind().execute(sa.select(sa.func.count()).select_from(sa.table(tabla))).scalar()


def downgrade():
    if _existe(REGLAS):
        nits = {r[0] for r in op.get_bind().execute(sa.text(f"SELECT nit_proveedor FROM {REGLAS}"))}
        if nits <= {n for n, _, _ in REGLAS_INICIALES}:
            op.drop_table(REGLAS)
    if _existe(CORREOS) and not _filas(CORREOS):
        op.drop_index('IX_CONTRASENAS_CORREOS_PROCESADOS_internet_message_id', table_name=CORREOS)
        op.drop_table(CORREOS)
