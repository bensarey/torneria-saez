import os
import uuid
from functools import wraps

from flask import abort, current_app
from flask_login import current_user
from PIL import Image

from .models import Estado


def admin_required(f):
    @wraps(f)
    def envoltura(*args, **kwargs):
        if not current_user.is_authenticated:
            return current_app.login_manager.unauthorized()
        if not current_user.es_admin:
            abort(403)
        return f(*args, **kwargs)
    return envoltura


def guardar_archivo(file):
    """Valida y guarda la imagen/plano. Devuelve el nombre guardado o None. Lanza ValueError."""
    if not file or not getattr(file, "filename", ""):
        return None
    nombre_orig = file.filename
    ext = nombre_orig.rsplit(".", 1)[-1].lower() if "." in nombre_orig else ""
    if ext not in current_app.config["ALLOWED_EXTENSIONS"]:
        raise ValueError("Formato no permitido (usa JPG, PNG o PDF).")
    if ext == "pdf":
        if file.stream.read(5) != b"%PDF-":
            raise ValueError("El PDF no es válido.")
    else:
        try:
            Image.open(file.stream).verify()
        except Exception:
            raise ValueError("La imagen está dañada o no es válida.")
    file.stream.seek(0)
    nombre = f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], nombre))
    return nombre


def clp(valor):
    if valor is None:
        return "—"
    return "$" + f"{int(valor):,}".replace(",", ".")


def fecha(d, fmt="%d/%m/%Y"):
    return d.strftime(fmt) if d else "—"


def resumen(pedidos):
    por_estado = {e: [0, 0] for e in Estado.TODOS}
    for p in pedidos:
        por_estado[p.estado][0] += 1
        por_estado[p.estado][1] += p.precio_final or 0
    return {
        "por_estado": por_estado,
        "terminados": por_estado[Estado.TERMINADO][1],
        "en_proceso": por_estado[Estado.ACEPTADO][1],
    }
