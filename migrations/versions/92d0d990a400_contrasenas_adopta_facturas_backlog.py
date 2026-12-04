"""contrasenas: adopta la tabla de facturas acumuladas por OC del prototipo (CONTRASENAS_FACTURAS_BACKLOG)

Registra cada factura por NIT y número (duplicados) y lo recibido por OC (entregas parciales). Rechazar una
solicitud libera aquí sus facturas para que el proveedor pueda reenviarlas. Igual que 03faba6c56e6: en
AUTOMATE_CANELLA ya existe y no se toca; en una base nueva se crea igual. Al deshacerla se borra solo si está vacía.

Revision ID: 92d0d990a400
Revises: e43b6cef0b50
Create Date: 2026-12-02 19:00:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql


revision = '92d0d990a400'
down_revision = 'e43b6cef0b50'
branch_labels = None
depends_on = None

TABLA = 'CONTRASENAS_FACTURAS_BACKLOG'


def _existe() -> bool:
    return sa.inspect(op.get_bind()).has_table(TABLA)


def upgrade():
    if _existe():
        return
    op.create_table(TABLA,
    sa.Column('id_transaccion', sa.Unicode(length=150), nullable=False),
    sa.Column('nit_proveedor', sa.Unicode(length=50), nullable=False),
    sa.Column('numero_factura', sa.Unicode(length=100), nullable=False),
    sa.Column('orden_compra', sa.Unicode(length=100), nullable=True),
    sa.Column('monto_esperado', sa.Numeric(18, 2), nullable=False),
    sa.Column('monto_recibido_acumulado', sa.Numeric(18, 2), nullable=True),
    sa.Column('monto_pendiente', sa.Numeric(18, 2), nullable=False),
    sa.Column('estado', sa.Unicode(length=50), nullable=False),
    sa.Column('fecha_ultimo_ingreso', sa.DateTime().with_variant(mssql.DATETIME2(), 'mssql'), nullable=True),
    sa.PrimaryKeyConstraint('id_transaccion', name='PK_CONTRASENAS_FACTURAS_BACKLOG')
    )


def downgrade():
    if not _existe():
        return
    if op.get_bind().execute(sa.select(sa.func.count()).select_from(sa.table(TABLA))).scalar():
        return
    op.drop_table(TABLA)
