"""hub: orden de los módulos de cada usuario en su inicio

Columna nullable: el código anterior (que no la conoce) sigue funcionando con la base ya migrada,
y la base compartida puede migrarse antes de que todos bajen el código.

Revision ID: f3a9d2c47b15
Revises: abe14a897c2b
Create Date: 2026-11-28 09:10:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'f3a9d2c47b15'
down_revision = 'abe14a897c2b'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('HUB_PERMISOS_MODULO', schema=None) as batch_op:
        batch_op.add_column(sa.Column('orden', sa.Integer(), nullable=True))


def downgrade():
    with op.batch_alter_table('HUB_PERMISOS_MODULO', schema=None) as batch_op:
        batch_op.drop_column('orden')
