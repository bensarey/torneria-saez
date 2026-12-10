import os

import click
from flask import Flask, render_template

from config import Config
from .extensions import csrf, db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from . import models
    from .blueprints import admin, auth, cliente, publico
    from .utils import clp, fecha

    for modulo in (publico, auth, cliente, admin):
        app.register_blueprint(modulo.bp)

    app.jinja_env.filters["clp"] = clp
    app.jinja_env.filters["fecha"] = fecha
    app.jinja_env.globals["Estado"] = models.Estado

    def _error(codigo, titulo, mensaje):
        def handler(e):
            return render_template("error.html", codigo=codigo, titulo=titulo, mensaje=mensaje), codigo
        return handler

    app.register_error_handler(403, _error(403, "Acceso denegado", "No tienes permiso para ver esta página."))
    app.register_error_handler(404, _error(404, "No encontrado", "La página que buscas no existe."))
    app.register_error_handler(413, _error(413, "Archivo muy grande", "El archivo supera los 5 MB permitidos."))

    with app.app_context():
        db.create_all()

    registrar_comandos(app)
    return app


def registrar_comandos(app):
    from .models import TrabajoComun, Usuario

    @app.cli.command("crear-admin")
    def crear_admin():
        """Crea el administrador con ADMIN_EMAIL / ADMIN_PASSWORD del .env."""
        email, password = os.getenv("ADMIN_EMAIL"), os.getenv("ADMIN_PASSWORD")
        if not email or not password:
            raise click.ClickException("Define ADMIN_EMAIL y ADMIN_PASSWORD en .env")
        if Usuario.query.filter_by(email=email.lower()).first():
            click.echo("El administrador ya existe.")
            return
        admin = Usuario(nombre="Tornería Sáez", email=email.lower(), telefono="-", rol="admin")
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Administrador creado: {email}")

    @app.cli.command("cargar-ejemplos")
    def cargar_ejemplos():
        """Carga trabajos frecuentes de ejemplo (precios en CLP; edítalos desde el panel)."""
        if TrabajoComun.query.first():
            click.echo("Ya hay trabajos cargados.")
            return
        for nombre, rango, mo, cm in [
            ("Perno", "10mm - 20mm", 4000, 6500), ("Perno", "25mm - 50mm", 7000, 12000),
            ("Pasador", "10mm - 20mm", 5000, 8000), ("Tuerca", "10mm - 20mm", 3500, 5500),
            ("Buje", "25mm - 50mm", 9000, 16000)]:
            db.session.add(TrabajoComun(nombre=nombre, rango_diametro=rango,
                                        precio_mano_obra=mo, precio_con_material=cm))
        db.session.commit()
        click.echo("Ejemplos cargados.")
