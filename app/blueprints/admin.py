from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, send_file, url_for

from ..extensions import db
from ..forms import CotizacionForm, TrabajoForm
from ..models import Estado, Pedido, TrabajoComun
from ..services import correo
from ..services.pdf import orden_trabajo_pdf, reporte_pdf
from ..utils import admin_required, resumen

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/")
@admin_required
def inicio():
    return redirect(url_for("admin.pedidos"))


# ----------------------------------------------------- Catálogo de trabajos
@bp.route("/trabajos", methods=["GET", "POST"])
@admin_required
def trabajos():
    form = TrabajoForm()
    if form.validate_on_submit():
        t = TrabajoComun()
        form.populate_obj(t)
        db.session.add(t)
        db.session.commit()
        flash("Trabajo agregado al catálogo.", "ok")
        return redirect(url_for("admin.trabajos"))
    lista = TrabajoComun.query.order_by(TrabajoComun.nombre, TrabajoComun.id).all()
    return render_template("admin/trabajos.html", form=form, trabajos=lista)


@bp.route("/trabajos/<int:id>/editar", methods=["GET", "POST"])
@admin_required
def trabajo_editar(id):
    t = db.get_or_404(TrabajoComun, id)
    form = TrabajoForm(obj=t)
    if form.validate_on_submit():
        form.populate_obj(t)
        t.actualizado_en = datetime.utcnow()
        db.session.commit()
        flash("Precios y datos actualizados. Ya se ven en la portada.", "ok")
        return redirect(url_for("admin.trabajos"))
    return render_template("admin/trabajo_editar.html", form=form, t=t)


@bp.route("/trabajos/<int:id>/eliminar", methods=["POST"])
@admin_required
def trabajo_eliminar(id):
    t = db.get_or_404(TrabajoComun, id)
    Pedido.query.filter_by(trabajo_id=t.id).update({"trabajo_id": None})  # el historial se conserva
    db.session.delete(t)
    db.session.commit()
    flash("Trabajo eliminado del catálogo.", "ok")
    return redirect(url_for("admin.trabajos"))


# --------------------------------------------------------------- Solicitudes
def _filtrar(estado, mes):
    q = Pedido.query
    if estado in Estado.TODOS:
        q = q.filter(Pedido.estado == estado)
    if mes:
        try:
            ini = datetime.strptime(mes, "%Y-%m")
            fin = datetime(ini.year + 1, 1, 1) if ini.month == 12 else datetime(ini.year, ini.month + 1, 1)
            q = q.filter(Pedido.creado_en >= ini, Pedido.creado_en < fin)
        except ValueError:
            pass
    return q.order_by(Pedido.creado_en.desc())


@bp.route("/pedidos")
@admin_required
def pedidos():
    estado = request.args.get("estado", "")
    mes = request.args.get("mes", "")
    lista = _filtrar(estado, mes).all()
    return render_template("admin/pedidos.html", pedidos=lista, estado=estado, mes=mes, r=resumen(lista))


def _aplicar_cotizacion(p, form):
    p.fecha_propuesta = form.fecha_propuesta.data
    p.precio_mano_obra = form.precio_mano_obra.data
    p.precio_material = None if p.material_lo_pone_cliente else form.precio_material.data
    p.costo_despacho = form.costo_despacho.data if p.lleva_despacho else None
    p.comentario_admin = (form.comentario_admin.data or "").strip() or None


@bp.route("/pedidos/<int:id>", methods=["GET", "POST"])
@admin_required
def pedido(id):
    p = db.get_or_404(Pedido, id)
    form = CotizacionForm(obj=p)
    abierto = p.estado in (Estado.PENDIENTE, Estado.PROPUESTA)

    if form.validate_on_submit():
        accion = request.form.get("accion")
        if accion == "terminar":
            if p.estado == Estado.ACEPTADO:
                p.estado = Estado.TERMINADO
                db.session.commit()
                flash("Pedido marcado como terminado.", "ok")
            else:
                flash("Solo se pueden terminar pedidos aceptados.", "error")
            return redirect(url_for("admin.pedido", id=p.id))

        if not abierto:
            flash("Este pedido ya fue resuelto.", "error")
        elif accion == "rechazar":
            motivo = (form.motivo_rechazo.data or "").strip()
            if not motivo:
                flash("Indica el motivo del rechazo.", "error")
            else:
                p.estado, p.motivo_rechazo = Estado.RECHAZADO, motivo
                p.comentario_admin = (form.comentario_admin.data or "").strip() or None
                db.session.commit()
                correo.notificar_rechazo(p)
                flash("Pedido rechazado y cliente notificado.", "ok")
                return redirect(url_for("admin.pedido", id=p.id))
        elif accion == "aceptar":
            _aplicar_cotizacion(p, form)
            p.estado = Estado.ACEPTADO
            p.fecha_acordada = p.fecha_propuesta or p.fecha_deseada
            db.session.commit()
            correo.notificar_aceptado(p)
            flash("Pedido aceptado y cliente notificado.", "ok")
            return redirect(url_for("admin.pedido", id=p.id))
        elif accion == "proponer":
            _aplicar_cotizacion(p, form)
            if not (p.fecha_propuesta or p.precio_final is not None):
                flash("Ingresa al menos una fecha o un precio para proponer.", "error")
            else:
                p.estado = Estado.PROPUESTA
                db.session.commit()
                correo.notificar_propuesta(p)
                flash("Propuesta enviada al cliente.", "ok")
                return redirect(url_for("admin.pedido", id=p.id))
    return render_template("admin/pedido_detalle.html", p=p, form=form, abierto=abierto)


@bp.route("/pedidos/<int:id>/pdf")
@admin_required
def pedido_pdf(id):
    p = db.get_or_404(Pedido, id)
    return send_file(orden_trabajo_pdf(p), mimetype="application/pdf", as_attachment=True,
                     download_name=f"orden_trabajo_{p.id:04d}.pdf")


@bp.route("/reporte.pdf")
@admin_required
def reporte():
    estado = request.args.get("estado", "")
    mes = request.args.get("mes", "")
    lista = _filtrar(estado, mes).all()
    return send_file(reporte_pdf(lista, estado, mes), mimetype="application/pdf", as_attachment=True,
                     download_name="reporte_pedidos.pdf")
