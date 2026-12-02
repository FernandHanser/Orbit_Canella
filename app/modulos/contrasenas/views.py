"""Pantallas del módulo Contraseñas de pago.

El núcleo verifica sesión y permiso del módulo antes de cualquier ruta de este Blueprint.
"""
from flask import Blueprint, render_template

bp = Blueprint("contrasenas", __name__, template_folder="templates")


@bp.route("/")
def inicio():
    return render_template("contrasenas/inicio.html")
