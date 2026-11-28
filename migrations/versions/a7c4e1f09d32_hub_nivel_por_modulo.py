"""hub: nivel de cada persona en cada módulo (supervisa, opera, administra)

server_default «opera»: las asignaciones que ya existen quedan con lo que ya podían hacer, y el
código anterior (que no conoce la columna) sigue insertando filas válidas.

Revision ID: a7c4e1f09d32
Revises: f3a9d2c47b15
Create Date: 2026-11-28 11:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'a7c4e1f09d32'
down_revision = 'f3a9d2c47b15'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('HUB_PERMISOS_MODULO', schema=None) as batch_op:
        batch_op.add_column(sa.Column('nivel', sa.String(length=20), nullable=False, server_default='opera'))


def downgrade():
    with op.batch_alter_table('HUB_PERMISOS_MODULO', schema=None) as batch_op:
        # SQL Server no borra una columna con DEFAULT sin quitar antes su restricción.
        batch_op.drop_column('nivel', mssql_drop_default=True)
