from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager


# ---------------------------------------------------------------- Usuarios
class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    telefono = db.Column(db.String(30), nullable=False)  # Teléfono / WhatsApp
    empresa = db.Column(db.String(120))                   # opcional
    password_hash = db.Column(db.String(256), nullable=False)
    rol = db.Column(db.String(10), nullable=False, default="cliente")  # cliente | admin
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)

    pedidos = db.relationship("Pedido", back_populates="usuario", lazy="dynamic")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def es_admin(self) -> bool:
        return self.rol == "admin"


@login_manager.user_loader
def cargar_usuario(user_id):
    return db.session.get(Usuario, int(user_id))


# ------------------------------------------------- Catálogo de trabajos comunes
class TrabajoComun(db.Model):
    """Una fila = una pieza + un rango de diámetro (ej. Perno 10-20 mm)."""
    __tablename__ = "trabajos_comunes"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), nullable=False)          # Perno, Pasador, Tuerca, Buje...
    rango_diametro = db.Column(db.String(40), nullable=False)  # "10mm - 20mm"
    descripcion = db.Column(db.String(255))
    precio_mano_obra = db.Column(db.Integer, nullable=False)      # CLP, solo mano de obra
    precio_con_material = db.Column(db.Integer, nullable=False)   # CLP, material incluido
    visible = db.Column(db.Boolean, default=True, nullable=False)  # visible en portada
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)
    actualizado_en = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    pedidos = db.relationship("Pedido", back_populates="trabajo")

    @property
    def etiqueta(self) -> str:
        return f"{self.nombre} ({self.rango_diametro})"


# ------------------------------------------------------------------ Pedidos
class Estado:
    PENDIENTE = "Pendiente"
    PROPUESTA = "Propuesta de Fecha/Precio"
    ACEPTADO = "Aceptado / En proceso"
    TERMINADO = "Terminado"
    RECHAZADO = "Rechazado"
    CANCELADO = "Cancelado"

    TODOS = [PENDIENTE, PROPUESTA, ACEPTADO, TERMINADO, RECHAZADO, CANCELADO]


class Pedido(db.Model):
    __tablename__ = "pedidos"
    __table_args__ = (
        db.CheckConstraint("material_aportado_por IN ('cliente','taller')", name="ck_material"),
        db.CheckConstraint("modalidad_entrega IN ('retiro','despacho')", name="ck_entrega"),
    )

    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False, index=True)
    trabajo_id = db.Column(db.Integer, db.ForeignKey("trabajos_comunes.id"))  # null = a medida

    # Se guarda el nombre como "foto" por si el trabajo se edita o elimina después
    tipo_trabajo = db.Column(db.String(120), nullable=False)
    diametro = db.Column(db.String(40), nullable=False)       # "25 mm" o '1"'
    largo_medidas = db.Column(db.String(120))
    cantidad = db.Column(db.Integer, nullable=False, default=1)

    material_aportado_por = db.Column(db.String(10), nullable=False)  # cliente | taller
    tipo_material = db.Column(db.String(40), nullable=False)

    modalidad_entrega = db.Column(db.String(10), nullable=False)      # retiro | despacho
    direccion_entrega = db.Column(db.String(200))   # obligatoria si despacho
    sector_comuna = db.Column(db.String(80))        # obligatoria si despacho

    descripcion = db.Column(db.Text, nullable=False)
    archivo_referencia = db.Column(db.String(200))  # nombre del archivo en /uploads
    fecha_deseada = db.Column(db.Date)

    estado = db.Column(db.String(40), nullable=False, default=Estado.PENDIENTE, index=True)

    # Cotización / negociación del administrador
    fecha_propuesta = db.Column(db.Date)
    precio_mano_obra = db.Column(db.Integer)
    precio_material = db.Column(db.Integer)   # solo si el taller aporta el material
    costo_despacho = db.Column(db.Integer)    # solo si hay despacho
    comentario_admin = db.Column(db.Text)
    motivo_rechazo = db.Column(db.Text)
    fecha_acordada = db.Column(db.Date)       # se fija al aceptar

    creado_en = db.Column(db.DateTime, default=datetime.utcnow)
    actualizado_en = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    usuario = db.relationship("Usuario", back_populates="pedidos")
    trabajo = db.relationship("TrabajoComun", back_populates="pedidos")

    @property
    def precio_final(self):
        """Suma de los componentes cotizados; None si aún no hay cotización."""
        partes = [self.precio_mano_obra, self.precio_material, self.costo_despacho]
        if all(p is None for p in partes):
            return None
        return sum(p or 0 for p in partes)

    @property
    def lleva_despacho(self) -> bool:
        return self.modalidad_entrega == "despacho"

    @property
    def material_lo_pone_cliente(self) -> bool:
        return self.material_aportado_por == "cliente"
