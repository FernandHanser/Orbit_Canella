"""contrasenas: personas excluidas (no son de Tesorería)

``CONTRASENAS_PERSONAS_EXCLUIDAS``: quien hace OC pero no es de Tesorería. El robot rechaza sus solicitudes nuevas
sin avisar al proveedor. Tabla nueva del módulo; al deshacerla se borra solo si está vacía.

Revision ID: c6d4e2a8f913
Revises: b5c1e7d93a20
Create Date: 2026-12-07 10:30:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql


revision = 'c6d4e2a8f913'
down_revision = 'b5c1e7d93a20'
branch_labels = None
depends_on = None

TABLA = 'CONTRASENAS_PERSONAS_EXCLUIDAS'
_FECHA = sa.DateTime().with_variant(mssql.DATETIME2(), 'mssql')


def _existe() -> bool:
    return sa.inspect(op.get_bind()).has_table(TABLA)


def upgrade():
    if _existe():
        return
    op.create_table(TABLA,
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('persona', sa.Unicode(length=100), nullable=False),
    sa.Column('usuario', sa.Unicode(length=60), nullable=True),
    sa.Column('fecha', _FECHA, nullable=True),
    sa.PrimaryKeyConstraint('id', name='PK_CONTRASENAS_PERSONAS_EXCLUIDAS'),
    sa.UniqueConstraint('persona', name='UQ_CONTRASENAS_PERSONAS_EXCLUIDAS_persona')
    )


def downgrade():
    if _existe() and not op.get_bind().execute(sa.select(sa.func.count()).select_from(sa.table(TABLA))).scalar():
        op.drop_table(TABLA)
