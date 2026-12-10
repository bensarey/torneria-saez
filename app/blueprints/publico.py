from itertools import groupby

from flask import Blueprint, abort, current_app, render_template, send_from_directory
from flask_login import current_user, login_required

from ..models import Pedido, TrabajoComun

bp = Blueprint("publico", __name__)


@bp.route("/")
def index():
    trabajos = (TrabajoComun.query.filter_by(visible=True)
                .order_by(TrabajoComun.nombre, TrabajoComun.id).all())
    grupos = [(n, list(g)) for n, g in groupby(trabajos, key=lambda t: t.nombre)]
    ultima = max((t.actualizado_en for t in trabajos if t.actualizado_en), default=None)
    return render_template("publico/index.html", grupos=grupos, ultima=ultima)


@bp.route("/archivos/<nombre>")
@login_required
def archivo(nombre):
    """Los archivos subidos solo los ve el dueño del pedido o el administrador."""
    p = Pedido.query.filter_by(archivo_referencia=nombre).first_or_404()
    if not (current_user.es_admin or p.usuario_id == current_user.id):
        abort(403)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], nombre)
