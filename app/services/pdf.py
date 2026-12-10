"""Generación de PDFs con ReportLab: orden de trabajo y reporte general."""
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..models import Estado
from ..utils import clp, fecha, resumen

AMBAR = colors.HexColor("#d97706")
OSCURO = colors.HexColor("#0f172a")
GRIS = colors.HexColor("#e2e8f0")

_ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=_ss["Title"], textColor=OSCURO, fontSize=22, spaceAfter=2, alignment=0)
SUB = ParagraphStyle("SUB", parent=_ss["Normal"], textColor=colors.HexColor("#475569"), fontSize=10)
SEC = ParagraphStyle("SEC", parent=_ss["Heading3"], textColor=AMBAR, spaceBefore=10, spaceAfter=3)
TXT = ParagraphStyle("TXT", parent=_ss["Normal"], fontSize=9.5, leading=12)
SMALL = ParagraphStyle("SMALL", parent=_ss["Normal"], fontSize=8, leading=10)


def _p(texto, estilo=TXT):
    return Paragraph(escape(str(texto if texto not in (None, "") else "-")).replace("\n", "<br/>"), estilo)


def _bloque(filas, anchos):
    t = Table([[_p(a, TXT), _p(b, TXT)] for a, b in filas], colWidths=anchos)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), GRIS),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#94a3b8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def _encabezado(titulo, subtitulo):
    barra = Table([[""]], colWidths=[None], rowHeights=[3])
    barra.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), AMBAR)]))
    return [Paragraph("TORNERÍA SÁEZ", H1), Paragraph(escape(subtitulo), SUB), Spacer(1, 3), barra,
            Spacer(1, 6), Paragraph(escape(titulo), _ss["Heading2"])]


def orden_trabajo_pdf(p):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm, title=f"Orden de Trabajo {p.id:04d}")
    a = [40 * mm, 134 * mm]
    u = p.usuario
    f = _encabezado(f"ORDEN DE TRABAJO N° {p.id:04d}", f"Emitida el {datetime.now():%d/%m/%Y %H:%M}  ·  Estado: {p.estado}")
    f += [Paragraph("Datos del cliente", SEC), _bloque([
        ("Nombre", u.nombre), ("Correo", u.email), ("Teléfono / WhatsApp", u.telefono), ("Empresa / Taller", u.empresa)], a)]
    f += [Paragraph("Especificaciones técnicas", SEC), _bloque([
        ("Trabajo", p.tipo_trabajo), ("Diámetro", p.diametro), ("Largo / medidas", p.largo_medidas),
        ("Cantidad", p.cantidad), ("Material", p.tipo_material),
        ("Suministro de material", "Lo aporta el CLIENTE" if p.material_lo_pone_cliente else "Lo incluye el TALLER"),
        ("Descripción", p.descripcion)], a)]
    entrega = [("Modalidad", "Con despacho" if p.lleva_despacho else "Retiro en taller")]
    if p.lleva_despacho:
        entrega += [("Dirección", p.direccion_entrega), ("Sector / comuna", p.sector_comuna)]
    f += [Paragraph("Entrega", SEC), _bloque(entrega, a)]
    f += [Paragraph("Fechas y valor", SEC), _bloque([
        ("Fecha de solicitud", fecha(p.creado_en)), ("Fecha deseada por el cliente", fecha(p.fecha_deseada)),
        ("Fecha de entrega acordada", fecha(p.fecha_acordada or p.fecha_propuesta)),
        ("Mano de obra", clp(p.precio_mano_obra)), ("Material", clp(p.precio_material)),
        ("Despacho", clp(p.costo_despacho)), ("PRECIO FINAL", clp(p.precio_final)),
        ("Observaciones del taller", p.comentario_admin)], a)]
    firmas = Table([["_______________________", "_______________________"], ["Firma Tornería Sáez", "Firma Cliente"]],
                   colWidths=[87 * mm, 87 * mm], rowHeights=[22 * mm, 6 * mm])
    firmas.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, 0), "BOTTOM")]))
    f += [Spacer(1, 10), firmas]
    doc.build(f)
    buf.seek(0)
    return buf


def reporte_pdf(pedidos, estado=None, mes=None):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm,
                            topMargin=12 * mm, bottomMargin=12 * mm, title="Reporte general de pedidos")
    r = resumen(pedidos)
    filtros = f"Estado: {estado or 'Todos'}  ·  Mes: {mes or 'Todos'}  ·  Generado el {datetime.now():%d/%m/%Y %H:%M}"
    f = _encabezado("REPORTE GENERAL DE PEDIDOS", filtros)

    filas = [[_p("Estado"), _p("Pedidos"), _p("Monto cotizado")]]
    for e in Estado.TODOS:
        n, m = r["por_estado"][e]
        filas.append([_p(e), _p(n), _p(clp(m))])
    filas += [[_p("INGRESOS CONFIRMADOS (Terminados)"), _p(""), _p(clp(r["terminados"]))],
              [_p("INGRESOS EN PROCESO (Aceptados)"), _p(""), _p(clp(r["en_proceso"]))],
              [_p("TOTAL PEDIDOS"), _p(len(pedidos)), _p("")]]
    t = Table(filas, colWidths=[90 * mm, 30 * mm, 45 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), GRIS), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                           ("BACKGROUND", (0, -3), (-1, -1), colors.HexColor("#fef3c7"))]))
    f += [Paragraph("Resumen", SEC), t, Paragraph("Detalle de pedidos", SEC)]

    cab = ["N°", "Fecha", "Cliente", "Trabajo", "Cant.", "Material", "Entrega", "Estado", "Precio"]
    datos = [[_p(c, SMALL) for c in cab]]
    for p in pedidos:
        datos.append([_p(f"{p.id:04d}", SMALL), _p(fecha(p.creado_en), SMALL), _p(p.usuario.nombre, SMALL),
                      _p(f"{p.tipo_trabajo} Ø{p.diametro}", SMALL), _p(p.cantidad, SMALL),
                      _p(f"{p.tipo_material} ({'cliente' if p.material_lo_pone_cliente else 'taller'})", SMALL),
                      _p("Despacho" if p.lleva_despacho else "Retiro", SMALL), _p(p.estado, SMALL),
                      _p(clp(p.precio_final), SMALL)])
    d = Table(datos, repeatRows=1, colWidths=[13 * mm, 20 * mm, 40 * mm, 55 * mm, 12 * mm, 45 * mm, 20 * mm, 38 * mm, 24 * mm])
    d.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), GRIS), ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")])]))
    f.append(d)
    doc.build(f)
    buf.seek(0)
    return buf
