"""Genera poster.pptx (70 x 100 cm). Cifras: evidencias/p2-cifras.md."""
import io
from pathlib import Path

import qrcode
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Cm, Pt

P = Path(__file__).resolve().parent.parent
E = P / "evidencias"
OSC, VER, CLA, AMA, TXT, BLA = "04532B", "009240", "E9F4ED", "FFD500", "1E1E1E", "FFFFFF"
prs = Presentation()
prs.slide_width, prs.slide_height = Cm(70), Cm(100)
s = prs.slides.add_slide(prs.slide_layouts[6])


def caja(x, y, w, h, color, radio=0.04):
    f = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radio else MSO_SHAPE.RECTANGLE, Cm(x), Cm(y), Cm(w), Cm(h))
    if radio:
        f.adjustments[0] = radio
    f.fill.solid()
    f.fill.fore_color.rgb = RGBColor.from_string(color)
    f.line.fill.background()
    f.shadow.inherit = False


def txt(x, y, w, h, parrafos, t=30, c=TXT, b=False, al=PP_ALIGN.LEFT, medio=False, esp=8):
    f = s.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h)).text_frame
    f.word_wrap = True
    f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0
    if medio:
        f.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, p in enumerate([parrafos] if isinstance(parrafos, str) else parrafos):
        q = f.paragraphs[0] if i == 0 else f.add_paragraph()
        q.alignment, q.space_after = al, Pt(esp)
        for tx, ng in [(p, b)] if isinstance(p, str) else p:
            r = q.add_run()
            r.text, r.font.name, r.font.size, r.font.bold = tx, "Arial", Pt(t), ng
            r.font.color.rgb = RGBColor.from_string(c)


def bloque(x, y, w, h, titulo, cuerpo, t=37):
    caja(x, y, w, h, CLA)
    txt(x + 1, y + 0.7, w - 2, 1.8, titulo, 42, VER, True)
    txt(x + 1, y + 2.9, w - 2, h - 3.2, cuerpo, t)


def foto(archivo, x, y, w, alt):
    f = s.shapes.add_picture(archivo if not isinstance(archivo, str) else str(E / archivo), Cm(x), Cm(y), width=Cm(w))
    f._element.nvPicPr.cNvPr.set("descr", alt)
    return f


caja(0, 0, 70, 14.5, OSC, 0)
caja(0, 14.5, 70, 0.6, AMA, 0)
txt(3, 1.5, 64, 5, "Vigía", 130, BLA, True)
txt(3, 6.9, 64, 3.2, "Sistema de alerta temprana de incendios forestales en Colombia", 50, AMA, True)
txt(3, 10, 64, 3.5, ["José Andrés Daza Gallego · Ingeniería Informática · Proyecto Integrador 2026-2", "Politécnico Colombiano Jaime Isaza Cadavid, Rionegro"], 29, BLA, esp=4)

bloque(3, 16.8, 31, 15.6, "Problema", [
    "Cundinamarca sumaba 828 incendios forestales al 13 de septiembre de 2026 (Noticentro Colombia, 2026).",
    "Los datos para vigilarlos son públicos, pero están en portales técnicos separados. Falta cruzarlos con el histórico y con lo que ve la comunidad."])
bloque(36, 16.8, 31, 15.6, "Objetivo", [
    "Desarrollar un sistema de alerta temprana de incendios forestales, mediante la integración de datos satelitales, históricos y aprendizaje automático, para la notificación a entidades públicas y ciudadanos en Colombia."])

txt(3, 33.7, 64, 2, "Cómo funciona", 42, VER, True)
for i, (a, b) in enumerate([("1. Reúne", "NASA FIRMS, INPE, IDEAM y UNGRD"), ("2. Analiza", "Filtra, cruza y predice a tres meses"), ("3. Confirma", "Reportes con foto y revisión de la entidad"), ("4. Avisa", "Mapa, Telegram e informes")]):
    x = 3 + i * 16.25
    caja(x, 36.2, 15.25, 7.6, OSC, 0.08)
    txt(x + 0.8, 37, 13.7, 2, a, 38, AMA, True)
    txt(x + 0.8, 39.3, 13.7, 4.2, b, 34, BLA)

foto("p2-mapa-prediccion.png", 3, 45.6, 42.5, "Mapa de Vigía con focos y zonas de recurrencia")
txt(3, 69.8, 42.5, 1.5, "Mapa público con focos y zonas de incendio recurrente", 23)
bloque(47, 45.6, 20, 25, "Metodología", [
    "Modelo incremental con prototipos, en cuatro fases:",
    [("Análisis", True), (" de fuentes y usuarios", False)], [("Diseño", True), (" de datos, roles y modelo", False)],
    [("Implementación", True), (" en 11 versiones", False)], [("Verificación", True), (" con pruebas y simulaciones", False)],
    "Django, PostGIS, Flutter, scikit-learn y Docker."])

txt(3, 72.4, 64, 2, "Resultados", 42, VER, True)
for i, (a, b) in enumerate([("903.190", "focos guardados desde 2018"), ("4", "reglas de alerta probadas"), ("0,89", "AUC del modelo; 0,86 de la referencia"), ("452", "pruebas automatizadas, todas pasan")]):
    x = 3 + i * 16.25
    caja(x, 74.9, 15.25, 7.3, CLA, 0.08)
    txt(x + 0.8, 75.5, 13.7, 3, a, 66, VER, True)
    txt(x + 0.8, 78.9, 13.7, 3, b, 29)

bloque(3, 83.6, 45.5, 12.2, "Conclusiones", [
    "Es posible integrar estas fuentes con software libre y datos gratuitos.",
    "El modelo orienta dónde vigilar; no predice un incendio concreto.",
    "La alerta satelital puede tardar unas seis horas: el reporte ciudadano ayuda a cubrir ese vacío. Sigue un piloto con una entidad."], 33)
b = io.BytesIO()
qrcode.make("https://vigia.foxyyts.qzz.io", border=2, box_size=20).save(b)
b.seek(0)
caja(50, 83.6, 17, 12.2, OSC)
foto(b, 54.1, 84.2, 8.8, "Código QR de vigia.foxyyts.qzz.io")
txt(50, 93.4, 17, 2, "vigia.foxyyts.qzz.io", 27, BLA, True, PP_ALIGN.CENTER)
txt(3, 96.5, 64, 3, "Noticentro Colombia. (2026, septiembre). 828 incendios forestales han afectado cerca de 3.140 hectáreas en Cundinamarca durante 2026. Código abierto (GPL v3): github.com/FoxyYTs/Vigia · Mapa base: © OpenStreetMap contributors. Datos al 6 de diciembre de 2026.", 17)
prs.core_properties.title = "Póster de Vigía"
prs.save(P / "poster.pptx")
