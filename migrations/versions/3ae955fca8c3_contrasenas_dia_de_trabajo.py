"""contrasenas: día de trabajo de cada solicitud

``dia_trabajo`` en CONTRASENAS_SOLICITUDES: el día de la lista en que se trabaja la solicitud. Lo que sigue en trámite
pasa al día siguiente y lo resuelto se queda en su día (Tesorería, 17/12/2026).

Se agrega solo si falta, por si se agregó a mano con respaldo antes del despliegue. Las solicitudes sin día reciben el
de llegada en hora de Guatemala; las que siguen en trámite las pasa a hoy el robot en su siguiente corrida.

Al deshacerla la columna queda con sus días: el código anterior no la usa y en la base compartida no se borra nada.

Revision ID: 3ae955fca8c3
Revises: d1ccf4cf63f6
Create Date: 2026-12-17 08:45:00

"""
from datetime import timedelta

from alembic import op
import sqlalchemy as sa


revision = '3ae955fca8c3'
down_revision = 'd1ccf4cf63f6'
branch_labels = None
depends_on = None

TABLA = 'CONTRASENAS_SOLICITUDES'
COLUMNA = 'dia_trabajo'
# Guatemala no tiene horario de verano; date_received está en UTC
DIFERENCIA_GUATEMALA = timedelta(hours=-6)


def upgrade():
    conexion = op.get_bind()
    if COLUMNA not in {c['name'] for c in sa.inspect(conexion).get_columns(TABLA)}:
        op.add_column(TABLA, sa.Column(COLUMNA, sa.Date(), nullable=True))
    sin_dia = conexion.execute(sa.text(f'SELECT id, date_received FROM {TABLA} WHERE {COLUMNA} IS NULL')
                               .columns(sa.column('id', sa.Integer()), sa.column('date_received', sa.DateTime()))).all()
    if sin_dia:
        conexion.execute(sa.text(f'UPDATE {TABLA} SET {COLUMNA} = :dia WHERE id = :id')
                         .bindparams(sa.bindparam('dia', type_=sa.Date())),
                         [{'dia': (recibido + DIFERENCIA_GUATEMALA).date(), 'id': ident} for ident, recibido in sin_dia])


def downgrade():
    pass
