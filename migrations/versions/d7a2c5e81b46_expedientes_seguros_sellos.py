"""expedientes_seguros: sellos de aseguradora en los documentos del paquete

Spec 002-sellos-documentos. Cada aseguradora puede definir un sello (rótulos y columnas) y cada
documento del checklist dice si lo lleva. Se siembran los tres sellos de las facturas selladas a
mano (La Ceiba, Rural y Universales) con «Factura original» marcada; si alguna de esas
aseguradoras no existe en la base, se omite. El paquete guarda los sellos puestos como evidencia.

JSON con escapes ASCII: así las tildes no dependen de la intercalación de la columna en SQL Server.

Revision ID: d7a2c5e81b46
Revises: b1f4e7a93c20
Create Date: 2026-12-02 14:00:00

"""
import json

from alembic import op
import sqlalchemy as sa


revision = 'd7a2c5e81b46'
down_revision = 'b1f4e7a93c20'
branch_labels = None
depends_on = None

SELLOS = {
    "CEIBA": (["Tipo / Veh.", "Modelo", "Marca y Línea", "No. Póliza", "Reclamo", "No. Agente", "Placa", "Unidad"], 2),
    "RURAL": (["Marca y Línea", "Placa", "Reclamo", "No. Póliza"], 1),
    "UNIVERSALES": (["Nombre", "Placa", "Reclamo"], 1),
}


def upgrade():
    with op.batch_alter_table('EXPEDIENTES_SEGUROS_ASEGURADORAS', schema=None) as batch_op:
        batch_op.add_column(sa.Column('sello_campos', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('sello_columnas', sa.Integer(), server_default=sa.text('1'), nullable=False))
    with op.batch_alter_table('EXPEDIENTES_SEGUROS_DOCUMENTOS', schema=None) as batch_op:
        batch_op.add_column(sa.Column('lleva_sello', sa.Boolean(), server_default=sa.text('0'), nullable=False))
    with op.batch_alter_table('EXPEDIENTES_SEGUROS_PAQUETES', schema=None) as batch_op:
        batch_op.add_column(sa.Column('sellos', sa.Text(), nullable=True))

    conexion = op.get_bind()
    for nombre, (campos, columnas) in SELLOS.items():
        conexion.execute(sa.text(
            "UPDATE EXPEDIENTES_SEGUROS_ASEGURADORAS SET sello_campos = :campos, sello_columnas = :columnas "
            "WHERE nombre = :nombre"), {"campos": json.dumps(campos), "columnas": columnas, "nombre": nombre})
        conexion.execute(sa.text(
            "UPDATE EXPEDIENTES_SEGUROS_DOCUMENTOS SET lleva_sello = 1 "
            "WHERE LOWER(nombre) LIKE '%factura original%' AND aseguradora_id IN ("
            "  SELECT id FROM EXPEDIENTES_SEGUROS_ASEGURADORAS WHERE nombre = :nombre)"), {"nombre": nombre})


def downgrade():
    with op.batch_alter_table('EXPEDIENTES_SEGUROS_PAQUETES', schema=None) as batch_op:
        batch_op.drop_column('sellos')
    with op.batch_alter_table('EXPEDIENTES_SEGUROS_DOCUMENTOS', schema=None) as batch_op:
        batch_op.drop_column('lleva_sello', mssql_drop_default=True)
    with op.batch_alter_table('EXPEDIENTES_SEGUROS_ASEGURADORAS', schema=None) as batch_op:
        batch_op.drop_column('sello_columnas', mssql_drop_default=True)
        batch_op.drop_column('sello_campos')
