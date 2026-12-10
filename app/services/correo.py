"""Notificaciones por correo (smtplib). Credenciales solo desde variables de entorno (.env)."""
import smtplib
import threading
from email.message import EmailMessage

from flask import current_app, url_for

from ..utils import clp, fecha


def _enviar(app, destino, asunto, cuerpo):
    with app.app_context():
        cfg = app.config
        if not (cfg["MAIL_SERVER"] and cfg["MAIL_USERNAME"] and cfg["MAIL_PASSWORD"] and destino):
            app.logger.warning("Correo NO enviado (SMTP sin configurar): %s", asunto)
            return
        msg = EmailMessage()
        msg["Subject"] = asunto
        msg["From"] = cfg["MAIL_FROM"] or cfg["MAIL_USERNAME"]
        msg["To"] = destino
        msg.set_content(cuerpo)
        try:
            with smtplib.SMTP(cfg["MAIL_SERVER"], cfg["MAIL_PORT"], timeout=20) as s:
                s.starttls()
                s.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"])
                s.send_message(msg)
        except Exception:
            app.logger.exception("Error enviando correo a %s", destino)


def enviar_correo(destino, asunto, cuerpo):
    """Envío en segundo plano para no bloquear la petición web."""
    app = current_app._get_current_object()
    threading.Thread(target=_enviar, args=(app, destino, asunto, cuerpo), daemon=True).start()


def _resumen(p):
    return (
        f"Pedido N° {p.id:04d}\n"
        f"Pieza: {p.tipo_trabajo}\n"
        f"Diámetro: {p.diametro}   Medidas: {p.largo_medidas or '-'}   Cantidad: {p.cantidad}\n"
        f"Material: {p.tipo_material} ({'lo aporta el cliente' if p.material_lo_pone_cliente else 'lo incluye el taller'})\n"
        f"Entrega: {'Con despacho a ' + (p.direccion_entrega or '') + ', ' + (p.sector_comuna or '') if p.lleva_despacho else 'Retiro en taller'}\n"
        f"Fecha deseada: {fecha(p.fecha_deseada)}\n"
    )


def notificar_nuevo_pedido(p):
    cuerpo = (
        f"Nueva solicitud de {p.usuario.nombre} ({p.usuario.telefono}, {p.usuario.email}).\n\n"
        f"{_resumen(p)}\nDescripción: {p.descripcion}\n\n"
        f"Revisar: {url_for('admin.pedido', id=p.id, _external=True)}\n"
    )
    enviar_correo(current_app.config["ADMIN_NOTIFY_EMAIL"], f"[Tornería Sáez] Nueva solicitud #{p.id:04d}", cuerpo)


def notificar_propuesta(p):
    cuerpo = (
        f"Hola {p.usuario.nombre},\n\nTe enviamos una propuesta para tu pedido:\n\n{_resumen(p)}\n"
        f"Fecha de entrega propuesta: {fecha(p.fecha_propuesta)}\n"
        f"Mano de obra: {clp(p.precio_mano_obra)}\nMaterial: {clp(p.precio_material)}\n"
        f"Despacho: {clp(p.costo_despacho)}\nTOTAL: {clp(p.precio_final)}\n"
        f"Comentario: {p.comentario_admin or '-'}\n\n"
        f"Puedes aceptarla o cancelar el pedido aquí: {url_for('cliente.mis_pedidos', _external=True)}\n\nTornería Sáez"
    )
    enviar_correo(p.usuario.email, f"[Tornería Sáez] Propuesta para tu pedido #{p.id:04d}", cuerpo)


def notificar_aceptado(p):
    cuerpo = (
        f"Hola {p.usuario.nombre},\n\nTu pedido fue ACEPTADO y entra en proceso.\n\n{_resumen(p)}\n"
        f"Fecha de entrega acordada: {fecha(p.fecha_acordada)}\nTOTAL: {clp(p.precio_final)}\n"
        f"Comentario: {p.comentario_admin or '-'}\n\nTornería Sáez"
    )
    enviar_correo(p.usuario.email, f"[Tornería Sáez] Pedido #{p.id:04d} aceptado", cuerpo)


def notificar_rechazo(p):
    cuerpo = (f"Hola {p.usuario.nombre},\n\nLamentablemente no podemos realizar tu pedido #{p.id:04d}.\n"
              f"Motivo: {p.motivo_rechazo}\n\nTornería Sáez")
    enviar_correo(p.usuario.email, f"[Tornería Sáez] Pedido #{p.id:04d} rechazado", cuerpo)


def notificar_cliente_acepto(p):
    cuerpo = (f"{p.usuario.nombre} aceptó la propuesta del pedido #{p.id:04d}.\n"
              f"Entrega acordada: {fecha(p.fecha_acordada)}   Total: {clp(p.precio_final)}\n"
              f"{url_for('admin.pedido', id=p.id, _external=True)}")
    enviar_correo(current_app.config["ADMIN_NOTIFY_EMAIL"], f"[Tornería Sáez] Propuesta aceptada #{p.id:04d}", cuerpo)
