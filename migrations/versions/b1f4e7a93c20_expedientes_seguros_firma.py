"""expedientes_seguros: firma de correo por usuario y logo de la firma

Spec 002-firma-correo. La firma es de cada persona (va la de quien envía); el logo es uno solo y
vive en la base para que todos los equipos que la comparten muestren el mismo.

Revision ID: b1f4e7a93c20
Revises: 03faba6c56e6
Create Date: 2026-12-02 10:00:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'b1f4e7a93c20'
down_revision = '03faba6c56e6'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('EXPEDIENTES_SEGUROS_FIRMAS',
    sa.Column('usuario_id', sa.Integer(), autoincrement=False, nullable=False),
    sa.Column('nombre', sa.String(length=150), nullable=False),
    sa.Column('puesto', sa.String(length=150), nullable=False),
    sa.Column('movil', sa.String(length=30), nullable=True),
    sa.Column('pbx', sa.String(length=30), nullable=False),
    sa.Column('extension', sa.String(length=10), nullable=True),
    sa.Column('correo', sa.String(length=255), nullable=False),
    sa.Column('direccion', sa.String(length=300), nullable=False),
    sa.Column('actualizado_en', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('usuario_id')
    )
    op.create_table('EXPEDIENTES_SEGUROS_ARCHIVOS',
    sa.Column('clave', sa.String(length=50), nullable=False),
    sa.Column('tipo', sa.String(length=50), nullable=False),
    sa.Column('contenido', sa.LargeBinary(), nullable=False),
    sa.Column('actualizado_en', sa.DateTime(), nullable=False),
    sa.Column('actualizado_por', sa.Integer(), nullable=True),
    sa.PrimaryKeyConstraint('clave')
    )


def downgrade():
    op.drop_table('EXPEDIENTES_SEGUROS_ARCHIVOS')
    op.drop_table('EXPEDIENTES_SEGUROS_FIRMAS')
