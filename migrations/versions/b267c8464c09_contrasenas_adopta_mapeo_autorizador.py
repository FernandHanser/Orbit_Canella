"""contrasenas: adopta la tabla de autorizadores del prototipo (CONTRASENAS_MAPEO_AUTORIZADOR)

Igual que 03faba6c56e6: en AUTOMATE_CANELLA la tabla ya existe con los datos del prototipo (60 asignaciones
al 02/12/2026) y aquí no se toca; en una base nueva se crea igual. Al deshacerla, se borra solo si está vacía.

Revision ID: b267c8464c09
Revises: 566515b101c0
Create Date: 2026-12-02 16:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'b267c8464c09'
down_revision = '566515b101c0'
branch_labels = None
depends_on = None

TABLA = 'CONTRASENAS_MAPEO_AUTORIZADOR'


def _existe() -> bool:
    return sa.inspect(op.get_bind()).has_table(TABLA)


def upgrade():
    if _existe():
        return
    op.create_table(TABLA,
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('persona', sa.Unicode(length=100), nullable=False),
    sa.Column('autorizador_stod', sa.Unicode(length=200), nullable=False),
    sa.PrimaryKeyConstraint('id', name='PK_CONTRASENAS_MAPEO_AUTORIZADOR'),
    sa.UniqueConstraint('persona', 'autorizador_stod', name='UQ_CONTRASENAS_MAPEO_AUTORIZADOR_persona_gerente')
    )


def downgrade():
    if not _existe():
        return
    if op.get_bind().execute(sa.select(sa.func.count()).select_from(sa.table(TABLA))).scalar():
        return
    op.drop_table(TABLA)
