from flask_wtf import FlaskForm
from flask_wtf.file import FileField
from wtforms import (BooleanField, DateField, IntegerField, PasswordField,
                     SelectField, StringField, TextAreaField)
from wtforms.validators import (DataRequired, Email, EqualTo, Length,
                                NumberRange, Optional, ValidationError)

from .models import Usuario

MATERIALES = ["Acero", "Bronce", "Aluminio", "Teflón/Nylon", "Fierro", "A criterio del tornero"]


class RegistroForm(FlaskForm):
    nombre = StringField("Nombre completo", validators=[DataRequired(), Length(max=120)])
    email = StringField("Correo electrónico", validators=[DataRequired(), Email(), Length(max=120)])
    telefono = StringField("Teléfono / WhatsApp", validators=[DataRequired(), Length(min=8, max=30)])
    empresa = StringField("Empresa / Taller (opcional)", validators=[Optional(), Length(max=120)])
    password = PasswordField("Contraseña", validators=[DataRequired(), Length(min=8, message="Mínimo 8 caracteres.")])
    confirmar = PasswordField("Repetir contraseña", validators=[DataRequired(), EqualTo("password", "Las contraseñas no coinciden.")])

    def validate_email(self, field):
        if Usuario.query.filter_by(email=field.data.lower().strip()).first():
            raise ValidationError("Ese correo ya está registrado.")


class LoginForm(FlaskForm):
    email = StringField("Correo electrónico", validators=[DataRequired(), Email()])
    password = PasswordField("Contraseña", validators=[DataRequired()])
    recordar = BooleanField("Mantener sesión iniciada")


class PedidoForm(FlaskForm):
    trabajo_id = SelectField("Tipo de trabajo", coerce=int)
    diametro = StringField("Diámetro aproximado (mm o pulgadas)", validators=[DataRequired(), Length(max=40)])
    largo_medidas = StringField("Largo / otras medidas", validators=[Optional(), Length(max=120)])
    material_aportado_por = SelectField("Suministro de material", choices=[
        ("cliente", "Cliente aporta el material"), ("taller", "Taller incluye el material")])
    tipo_material = SelectField("Tipo de material", choices=[(m, m) for m in MATERIALES])
    cantidad = IntegerField("Cantidad de unidades", default=1, validators=[DataRequired(), NumberRange(min=1, max=100000)])
    modalidad_entrega = SelectField("Modalidad de entrega", choices=[
        ("retiro", "Retiro en taller"), ("despacho", "Con despacho")])
    direccion_entrega = StringField("Dirección de entrega", validators=[Length(max=200)])
    sector_comuna = StringField("Sector / comuna", validators=[Length(max=80)])
    descripcion = TextAreaField("Descripción detallada", validators=[DataRequired(), Length(max=3000)])
    archivo = FileField("Imagen o plano de referencia (JPG, PNG o PDF, máx. 5 MB)")
    fecha_deseada = DateField("Fecha deseada de entrega", validators=[Optional()])

    def _requerido_si_despacho(self, field):
        if self.modalidad_entrega.data == "despacho" and not (field.data or "").strip():
            raise ValidationError("Obligatorio cuando eliges despacho.")

    validate_direccion_entrega = _requerido_si_despacho
    validate_sector_comuna = _requerido_si_despacho


class TrabajoForm(FlaskForm):
    nombre = StringField("Pieza (Perno, Pasador, Tuerca, Buje...)", validators=[DataRequired(), Length(max=80)])
    rango_diametro = StringField("Rango de diámetro (ej. 10mm - 20mm)", validators=[DataRequired(), Length(max=40)])
    descripcion = StringField("Descripción (opcional)", validators=[Optional(), Length(max=255)])
    precio_mano_obra = IntegerField("Precio solo mano de obra ($)", validators=[DataRequired(), NumberRange(min=0)])
    precio_con_material = IntegerField("Precio con material incluido ($)", validators=[DataRequired(), NumberRange(min=0)])
    visible = BooleanField("Visible en portada", default=True)


class CotizacionForm(FlaskForm):
    fecha_propuesta = DateField("Fecha de entrega propuesta", validators=[Optional()])
    precio_mano_obra = IntegerField("Mano de obra ($)", validators=[Optional(), NumberRange(min=0)])
    precio_material = IntegerField("Material ($)", validators=[Optional(), NumberRange(min=0)])
    costo_despacho = IntegerField("Despacho ($)", validators=[Optional(), NumberRange(min=0)])
    comentario_admin = TextAreaField("Comentario para el cliente", validators=[Optional(), Length(max=2000)])
    motivo_rechazo = TextAreaField("Motivo del rechazo (solo si rechazas)", validators=[Optional(), Length(max=2000)])
