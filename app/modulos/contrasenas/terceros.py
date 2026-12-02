"""Configuración del módulo: proveedores cuyas OC pueden traer facturas emitidas por otro NIT.

Traslado de «Facturas de terceros» del prototipo (``proveedores_terceros`` de ``panel_views.py``). Para estos
proveedores una factura de otro NIT no se rechaza: entra con alerta para que quien valida la confirme. Es
configuración, así que pide el nivel *Administra*; cada cambio queda en el log.
"""
from __future__ import annotations

from flask import flash, redirect, render_template, request, url_for
from flask_wtf import FlaskForm
from wtforms import StringField
from wtforms.validators import DataRequired, Length, Optional

from app.core.logs import get_logger
from app.core.permisos import solo_quien_administra
from app.extensions import db

from .models import ProveedorTercero
from .views import bp

log = get_logger("contrasenas")


class FormTercero(FlaskForm):
    nit = StringField("NIT del proveedor (como en la OC)",
                      validators=[DataRequired(message="Escriba el NIT del proveedor."), Length(max=50)])
    nombre = StringField("Nombre", validators=[Optional(), Length(max=200)])
    motivo = StringField("Motivo", validators=[Optional(), Length(max=255)])


@bp.route("/terceros", methods=["GET", "POST"])
@solo_quien_administra
def terceros():
    form = FormTercero()
    if form.validate_on_submit():
        nit = form.nit.data.strip().upper()
        if db.session.get(ProveedorTercero, nit):
            form.nit.errors.append(f"El NIT {nit} ya está en la lista.")
        else:
            db.session.add(ProveedorTercero(nit=nit, nombre=(form.nombre.data or "").strip() or None,
                                            motivo=(form.motivo.data or "").strip() or None))
            db.session.commit()
            log.info("Proveedor de terceros agregado", extra={"evento": "contrasenas.tercero.agregado", "datos": {"nit": nit}})
            flash(f"Proveedor {nit} agregado: sus OC podrán incluir facturas de terceros, que quedarán para revisión.", "success")
            return redirect(url_for("contrasenas.terceros"))
    lista = ProveedorTercero.query.order_by(ProveedorTercero.nombre, ProveedorTercero.nit).all()
    return render_template("contrasenas/terceros.html", form=form, lista=lista, pestana="terceros")


@bp.route("/terceros/<path:nit>/quitar", methods=["POST"])
@solo_quien_administra
def tercero_quitar(nit: str):
    p = db.session.get(ProveedorTercero, nit)
    if p:
        datos = {"nit": p.nit, "nombre": p.nombre, "motivo": p.motivo}
        db.session.delete(p)
        db.session.commit()
        log.info("Proveedor de terceros quitado", extra={"evento": "contrasenas.tercero.quitado", "datos": datos})
        flash(f"Proveedor {nit} quitado de la lista.", "success")
    return redirect(url_for("contrasenas.terceros"))
