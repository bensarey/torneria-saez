from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user

from ..extensions import db
from ..forms import LoginForm, RegistroForm
from ..models import Usuario

bp = Blueprint("auth", __name__, url_prefix="/auth")


def _destino():
    nxt = request.args.get("next")
    if nxt and nxt.startswith("/") and not nxt.startswith("//"):
        return nxt
    return url_for("admin.pedidos") if current_user.es_admin else url_for("cliente.mis_pedidos")


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    if current_user.is_authenticated:
        return redirect(_destino())
    form = RegistroForm()
    if form.validate_on_submit():
        u = Usuario(nombre=form.nombre.data.strip(), email=form.email.data.lower().strip(),
                    telefono=form.telefono.data.strip(), empresa=(form.empresa.data or "").strip() or None)
        u.set_password(form.password.data)
        db.session.add(u)
        db.session.commit()
        login_user(u)
        flash("¡Cuenta creada! Ya puedes solicitar trabajos.", "ok")
        return redirect(_destino())
    return render_template("auth/registro.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(_destino())
    form = LoginForm()
    if form.validate_on_submit():
        u = Usuario.query.filter_by(email=form.email.data.lower().strip()).first()
        if u and u.check_password(form.password.data):
            login_user(u, remember=form.recordar.data)
            return redirect(_destino())
        flash("Correo o contraseña incorrectos.", "error")
    return render_template("auth/login.html", form=form)


@bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    flash("Sesión cerrada.", "ok")
    return redirect(url_for("publico.index"))
