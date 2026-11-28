"""hub: bandeja de salida de los avisos por correo (HUB_NOTIFICACIONES)

Revision ID: c2e8b5a41f07
Revises: a7c4e1f09d32
Create Date: 2026-11-28 12:30:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'c2e8b5a41f07'
down_revision = 'a7c4e1f09d32'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('HUB_NOTIFICACIONES',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('evento', sa.String(length=50), nullable=False),
    sa.Column('usuario_id', sa.Integer(), nullable=True),
    sa.Column('autor_id', sa.Integer(), nullable=True),
    sa.Column('para', sa.Text(), nullable=False),
    sa.Column('cc', sa.Text(), nullable=False),
    sa.Column('asunto', sa.String(length=255), nullable=False),
    sa.Column('html', sa.Text(), nullable=False),
    sa.Column('texto', sa.Text(), nullable=False),
    sa.Column('estado', sa.String(length=20), nullable=False),
    sa.Column('intentos', sa.Integer(), nullable=False),
    sa.Column('error', sa.String(length=500), nullable=True),
    sa.Column('creado_en', sa.DateTime(), nullable=False),
    sa.Column('enviado_en', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['autor_id'], ['HUB_USUARIOS.id'], ),
    sa.ForeignKeyConstraint(['usuario_id'], ['HUB_USUARIOS.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    with op.batch_alter_table('HUB_NOTIFICACIONES', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_HUB_NOTIFICACIONES_creado_en'), ['creado_en'], unique=False)
        batch_op.create_index(batch_op.f('ix_HUB_NOTIFICACIONES_estado'), ['estado'], unique=False)
        batch_op.create_index(batch_op.f('ix_HUB_NOTIFICACIONES_evento'), ['evento'], unique=False)
        batch_op.create_index(batch_op.f('ix_HUB_NOTIFICACIONES_usuario_id'), ['usuario_id'], unique=False)


def downgrade():
    with op.batch_alter_table('HUB_NOTIFICACIONES', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_HUB_NOTIFICACIONES_usuario_id'))
        batch_op.drop_index(batch_op.f('ix_HUB_NOTIFICACIONES_evento'))
        batch_op.drop_index(batch_op.f('ix_HUB_NOTIFICACIONES_estado'))
        batch_op.drop_index(batch_op.f('ix_HUB_NOTIFICACIONES_creado_en'))

    op.drop_table('HUB_NOTIFICACIONES')
