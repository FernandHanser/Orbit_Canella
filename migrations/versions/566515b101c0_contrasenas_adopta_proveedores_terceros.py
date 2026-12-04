"""contrasenas: adopta la tabla de proveedores de terceros del prototipo (CONTRASENAS_PROVEEDORES_TERCEROS)

Igual que 03faba6c56e6: en AUTOMATE_CANELLA la tabla ya existe con los datos del prototipo y aquí no se
toca; en una base nueva se crea igual. Al deshacerla, la tabla se borra solo si está vacía.

Revision ID: 566515b101c0
Revises: d7a2c5e81b46
Create Date: 2026-12-02 15:30:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql


revision = '566515b101c0'
down_revision = 'd7a2c5e81b46'
branch_labels = None
depends_on = None

TABLA = 'CONTRASENAS_PROVEEDORES_TERCEROS'


def _existe() -> bool:
    return sa.inspect(op.get_bind()).has_table(TABLA)


def upgrade():
    if _existe():
        return
    op.create_table(TABLA,
    sa.Column('nit_proveedor', sa.Unicode(length=50), nullable=False),
    sa.Column('nombre_proveedor', sa.Unicode(length=200), nullable=True),
    sa.Column('motivo', sa.Unicode(length=255), nullable=True),
    sa.Column('created_at', sa.DateTime().with_variant(mssql.DATETIME2(), 'mssql'), nullable=True),
    sa.PrimaryKeyConstraint('nit_proveedor', name='PK_CONTRASENAS_PROVEEDORES_TERCEROS')
    )


def downgrade():
    if not _existe():
        return
    if op.get_bind().execute(sa.select(sa.func.count()).select_from(sa.table(TABLA))).scalar():
        return
    op.drop_table(TABLA)
