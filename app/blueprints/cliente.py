from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..forms import PedidoForm
from ..models import Estado, Pedido, TrabajoComun
from ..services.correo import notificar_cliente_acepto, notificar_nuevo_pedido
from ..utils import guardar_archivo

bp = Blueprint("cliente", __name__, url_prefix="/cliente")


@bp.route("/solicitar", methods=["GET", "POST"])
@login_required
def solicitar():
    trabajos = TrabajoComun.query.filter_by(visible=True).order_by(TrabajoComun.nombre, TrabajoComun.id).all()
    form = PedidoForm()
    form.trabajo_id.choices = [(0, "Trabajo especial / A medida")] + [(t.id, t.etiqueta) for t in trabajos]
    if request.method == "GET":
        pre = request.args.get("trabajo", type=int)
        if pre in [t.id for t in trabajos]:
            form.trabajo_id.data = pre

    if form.validate_on_submit():
        try:
            archivo = guardar_archivo(form.archivo.data)
        except ValueError as e:
            form.archivo.errors.append(str(e))
        else:
            trabajo = db.session.get(TrabajoComun, form.trabajo_id.data) if form.trabajo_id.data else None
            despacho = form.modalidad_entrega.data == "despacho"
            p = Pedido(
                usuario_id=current_user.id,
                trabajo_id=trabajo.id if trabajo else None,
                tipo_trabajo=trabajo.etiqueta if trabajo else "Trabajo especial / A medida",
                diametro=form.diametro.data.strip(),
                largo_medidas=(form.largo_medidas.data or "").strip() or None,
                cantidad=form.cantidad.data,
                material_aportado_por=form.material_aportado_por.data,
                tipo_material=form.tipo_material.data,
                modalidad_entrega=form.modalidad_entrega.data,
                direccion_entrega=form.direccion_entrega.data.strip() if despacho else None,
                sector_comuna=form.sector_comuna.data.strip() if despacho else None,
                descripcion=form.descripcion.data.strip(),
                archivo_referencia=archivo,
                fecha_deseada=form.fecha_deseada.data,
            )
            db.session.add(p)
            db.session.commit()
            notificar_nuevo_pedido(p)
            flash("Solicitud enviada. Te avisaremos cuando el tornero responda.", "ok")
            return redirect(url_for("cliente.mis_pedidos"))
    return render_template("cliente/solicitar.html", form=form)


@bp.route("/mis-pedidos")
@login_required
def mis_pedidos():
    pedidos = current_user.pedidos.order_by(Pedido.creado_en.desc()).all()
    return render_template("cliente/mis_pedidos.html", pedidos=pedidos)


def _propio(id):
    p = db.get_or_404(Pedido, id)
    if p.usuario_id != current_user.id:
        abort(404)
    return p


@bp.route("/pedido/<int:id>/aceptar", methods=["POST"])
@login_required
def aceptar(id):
    p = _propio(id)
    if p.estado != Estado.PROPUESTA:
        flash("Este pedido no tiene una propuesta pendiente.", "error")
    else:
        p.estado = Estado.ACEPTADO
        p.fecha_acordada = p.fecha_propuesta or p.fecha_deseada
        db.session.commit()
        notificar_cliente_acepto(p)
        flash("Propuesta aceptada. Tu pedido está en proceso.", "ok")
    return redirect(url_for("cliente.mis_pedidos"))


@bp.route("/pedido/<int:id>/cancelar", methods=["POST"])
@login_required
def cancelar(id):
    p = _propio(id)
    if p.estado not in (Estado.PENDIENTE, Estado.PROPUESTA):
        flash("Este pedido ya no se puede cancelar.", "error")
    else:
        p.estado = Estado.CANCELADO
        db.session.commit()
        flash("Pedido cancelado.", "ok")
    return redirect(url_for("cliente.mis_pedidos"))
