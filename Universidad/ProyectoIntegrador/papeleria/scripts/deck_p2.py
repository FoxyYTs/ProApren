"""Genera Vigia-Parcial2.pptx a partir del diseño de Vigia-Parcial1.pptx (plantilla fg22). Cifras: evidencias/p2-cifras.md."""
import copy
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

P = Path(__file__).resolve().parent.parent
E = P / "evidencias"
prs = Presentation(P / "Vigia-Parcial1.pptx")
V = list(prs.slides)  # diapositivas originales, índice 0
OSC, VER, CLA, AMA, GRI, TXT, ROJ = "04532B", "009240", "E9F4ED", "FFD500", "5A5A5A", "1E1E1E", "8A1F12"
DECOR = ("Group", "Freeform")


def rgb(h):
    return RGBColor.from_string(h)


def limpiar(s, conservar=("Sección", "Título")):
    for h in list(s.shapes):
        if not h.name.startswith(DECOR) and h.name not in conservar:
            h._element.getparent().remove(h._element)


def nueva():
    """Diapositiva blanca con la decoración de la plantilla (copiada de la 3)."""
    o = V[2]
    s = prs.slides.add_slide(o.slide_layout)
    for h in list(s.shapes):
        h._element.getparent().remove(h._element)
    ids = {r.rId: s.part.relate_to(r.target_part, r.reltype) for r in o.part.rels.values() if r.reltype.endswith("/image")}
    bg = copy.deepcopy(o._element.cSld.find("{http://schemas.openxmlformats.org/presentationml/2006/main}bg"))
    s._element.cSld.insert(0, bg)
    for h in o.shapes:
        if h.name.startswith(DECOR) or h.name in ("Sección", "Título"):
            e = copy.deepcopy(h._element)
            for n in e.iter():
                for k, v in n.attrib.items():
                    if k.endswith("}embed") and v in ids:
                        n.set(k, ids[v])
            s.shapes._spTree.append(e)
    return s


def forma(s, nombre):
    return next(h for h in s.shapes if h.name == nombre)


def poner(h, texto):
    """Cambia el texto conservando el formato del primer run."""
    q = h.text_frame.paragraphs
    for x in q[1:]:
        x._p.getparent().remove(x._p)
    for r in q[0].runs[1:]:
        r._r.getparent().remove(r._r)
    q[0].runs[0].text = texto


def cabeza(s, seccion, titulo):
    poner(forma(s, "Sección"), seccion)
    poner(forma(s, "Título"), titulo)


def txt(s, x, y, w, h, partes, t=24, c=TXT, b=False, al=PP_ALIGN.LEFT, medio=False, esp=0):
    """partes: texto, o lista de párrafos; cada párrafo es texto o lista de (texto, negrita, color)."""
    f = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    f.word_wrap = True
    f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0
    if medio:
        f.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, p in enumerate([partes] if isinstance(partes, str) else partes):
        q = f.paragraphs[0] if i == 0 else f.add_paragraph()
        q.alignment = al
        q.space_after = Pt(esp)
        for tx, ng, col in [(p, b, c)] if isinstance(p, str) else p:
            r = q.add_run()
            r.text, r.font.name, r.font.size, r.font.bold, r.font.color.rgb = tx, "Arial", Pt(t), ng, rgb(col or c)


def caja(s, x, y, w, h, color=CLA, texto=None, t=20, c="FFFFFF", radio=0.12):
    f = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    f.adjustments[0] = radio
    f.fill.solid()
    f.fill.fore_color.rgb = rgb(color)
    f.line.fill.background()
    f.shadow.inherit = False
    if texto:
        tf = f.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.08)
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        r = tf.paragraphs[0].add_run()
        r.text, r.font.name, r.font.size, r.font.bold, r.font.color.rgb = texto, "Arial", Pt(t), True, rgb(c)
    return f


def flecha(s, x, y, w=0.55, h=0.5, forma_=MSO_SHAPE.RIGHT_ARROW):
    f = s.shapes.add_shape(forma_, Inches(x), Inches(y), Inches(w), Inches(h))
    f.fill.solid()
    f.fill.fore_color.rgb = rgb(AMA)
    f.line.fill.background()


def foto(s, archivo, x, y, w, alt):
    f = s.shapes.add_picture(str(E / archivo), Inches(x), Inches(y), width=Inches(w))
    f.line.color.rgb = rgb("B8C4BC")
    f._element.nvPicPr.cNvPr.set("descr", alt)


def nota(s, t):
    s.notes_slide.notes_text_frame.text = t


orden = []

# 1 Portada
s = V[0]
for h in s.shapes:
    if h.has_text_frame and "Parcial_1" in h.text_frame.text:
        for q in h.text_frame.paragraphs:
            for r in q.runs:
                if "Parcial_1" in r.text:
                    r.text = "Parcial_2 · 7 de diciembre de 2026"
nota(s, "[~15 s] Buenos días. Soy José Andrés Daza y les presento Vigía terminado: un sistema de alerta temprana de incendios forestales para Colombia. Primero el problema y lo que me propuse; después lo vemos funcionando, y al final cómo está hecho y cómo lo probé.")
orden.append(s)

# 2 Contexto
s = V[1]
for h in s.shapes:
    if h.has_text_frame and "Ninguna fuente avisa" in h.text_frame.text:
        h.text_frame.paragraphs[0].runs[0].text = "FIRMS avisa por correo, pero solo de sus focos."
        h.text_frame.paragraphs[1].runs[0].text = "Falta cruzar satélite, históricos y reportes de la gente."
nota(s, "[~45 s] En septiembre, cuando planteé el proyecto, había 15 incendios activos en seis departamentos y Cundinamarca ya sumaba 828 en el año. En 2025 el país perdió 119.483 hectáreas de bosque. Los datos para vigilar esto existen y son gratis: la NASA, el INPE de Brasil, el IDEAM y la UNGRD. El problema es que están repartidos. FIRMS puede avisar por correo de un punto caliente, pero ese punto no llega cruzado con el histórico ni con lo que reporta la gente.\n\nSI PREGUNTAN: las dos primeras cifras son de prensa de septiembre de 2026; la fuente está en la diapositiva.")
orden.append(s)

# 3 Barreras y afectados
s = V[2]
cabeza(s, "PLANTEAMIENTO · ANÁLISIS", "Cinco barreras y a quién afectan")
for h in s.shapes:
    if h.has_text_frame and h.text_frame.text.startswith("De 3 a 4 horas"):
        poner(h, "El dato satelital se publica hasta 3 horas después")
    if h.has_text_frame and h.text_frame.text.startswith("Nada convierte"):
        poner(h, "Nada convierte los datos en informes para decidir")
    if h.has_text_frame and h.text_frame.text.startswith("Portales en ingl"):
        poner(h, "Portales técnicos y separados, varios en otro idioma")
    if h.has_text_frame and h.text_frame.text == "Reportes":
        poner(h, "Informes")
forma(s, "Fuente")._element.getparent().remove(forma(s, "Fuente")._element)
caja(s, 1.0, 7.55, 17.5, 0.85, OSC, "Afecta a: corporaciones autónomas · consejos municipales de riesgo · bomberos · habitantes rurales", 24, radio=0.25)
nota(s, "[~40 s] Encontré cinco barreras: portales técnicos y separados, varios en otro idioma; fuentes que no se cruzan; el retraso del satélite; pocas personas para revisar tantas fuentes; y que nadie convierte esos datos en un informe. Eso lo viven las corporaciones como Cornare, los consejos municipales de gestión del riesgo, los bomberos y la gente del campo.")
orden.append(s)

# 4 Pregunta
s = V[3]
for h in s.shapes:
    if h.has_text_frame:
        for q in h.text_frame.paragraphs:
            for r in q.runs:
                r.text = r.text.replace("tempranas y reportes", "tempranas e informes").replace("y reportes accesibles", "e informes accesibles")
nota(s, "[~25 s] De ahí sale la pregunta. (Dar tiempo a que la lean y resumirla:) ¿cómo integrar esas fuentes y un modelo que aprende del histórico, para que la alerta y el informe le lleguen a quien los necesita?")
orden.append(s)

# 5 Justificación
s = V[4]
nota(s, "[~55 s] La Ley 1523 divide la gestión del riesgo en conocer, reducir y atender. Vigía está en la primera: conocer y avisar. No apaga incendios ni reemplaza a los bomberos. Le sirve a las corporaciones y los consejos municipales, que reciben alertas e informes; a los bomberos, que se enteran sin revisar un portal técnico; y a la ciudadanía, que consulta el mapa y reporta. Y como todas las fuentes son gratuitas y el software es libre, un municipio lo puede instalar sin pagar licencias.")
orden.append(s)

# 6 Objetivo general (versión corta, 6-dic; igual en documento_final.py y poster.py)
s = V[5]
R = [r for q in forma(s, "Objetivo").text_frame.paragraphs for r in q.runs]
for r, t in zip(R, ["Desarrollar", " un sistema de alerta temprana de incendios forestales", ", mediante la integración de datos satelitales, históricos y aprendizaje automático", ", para la notificación a entidades públicas y ciudadanos", " en Colombia."]):
    r.text = t
    r.font.size = Pt(round(r.font.size.pt * 1.25))
nota(s, "[~20 s] El objetivo general: desarrollar un sistema de alerta temprana de incendios forestales. ¿Cómo? Integrando satélites, históricos y aprendizaje automático. ¿Para qué? Para notificar a entidades y ciudadanos. ¿Dónde? En Colombia.\n\nSI PREGUNTAN POR QUÉ CAMBIÓ: lo acorté por la observación de la profesora. Los informes y la predicción siguen en el tercer objetivo específico y en el alcance.")
orden.append(s)

# 7 Objetivos específicos
s = V[6]
limpiar(s)
cabeza(s, "OBJETIVOS ESPECÍFICOS", "Uno por fase, los cuatro con resultado")
for i, (v, d, res) in enumerate([
    ("Analizar", "las fuentes de datos y las necesidades de los usuarios, para la definición del alcance del sistema", "Alcance definido y 4 fuentes integradas"),
    ("Diseñar", "la arquitectura, la base de datos, el modelo de recurrencia y las interfaces del sistema", "Modelo de datos, UML y mapa de navegación"),
    ("Implementar", "una plataforma web y móvil con mapa de riesgo, alertas, reportes ciudadanos, informes y predicción de zonas recurrentes", "Web en producción y app en Google Play (prueba cerrada)"),
    ("Verificar", "el funcionamiento del sistema mediante pruebas por módulo y simulaciones de alerta", "452 pruebas y 4 escenarios de alerta simulados"),
]):
    y = 2.3 + i * 1.58
    caja(s, 1.0, y, 17.5, 1.4)
    caja(s, 1.3, y + 0.3, 0.8, 0.8, VER, str(i + 1), 26, radio=0.5)
    txt(s, 2.4, y + 0.1, 8.6, 1.2, [[(v + " ", True, VER), (d, False, TXT)]], 24, medio=True)
    caja(s, 11.4, y + 0.2, 6.8, 1.0, OSC, res, 21, radio=0.2)
nota(s, "[~35 s] Los cuatro específicos siguen el ciclo de vida. A la derecha está lo que dejó cada uno: las fuentes integradas, los diseños, la plataforma funcionando y las pruebas. Al final vuelvo sobre esto con la evidencia.")
orden.append(s)

# 8 Alcance
s = V[8]
for h in s.shapes:
    if h.has_text_frame:
        for q in h.text_frame.paragraphs:
            for r in q.runs:
                r.text = r.text.replace("(3 a 4 h de retraso)", "(hasta unas 6 h de retraso)").replace("Solo cámara, con EXIF", "Solo cámara en la app, con EXIF")
nota(s, "[~50 s] Vigía abarca las cuatro fuentes, el mapa, tres tipos de usuario, los informes y el bot. Hay cuatro maneras de generar una alerta: un foco satelital; un reporte a menos de 10 kilómetros de un foco; tres personas distintas reportando en 5 kilómetros en menos de una hora; o un administrador que valida.\nY lo que no hace: no despacha emergencias, no cubre incendios urbanos, no usa sensores y no promete avisar en los primeros minutos. Entre el satélite y la sincronización pueden pasar unas seis horas.\n\nSI PREGUNTAN POR LA FOTO: en la app solo se abre la cámara. En un navegador de escritorio se puede elegir un archivo; por eso el servidor compara la fecha y la ubicación de la foto, y un administrador valida.")
orden.append(s)

# 9 Metodología
s = V[10]
limpiar(s)
cabeza(s, "METODOLOGÍA", "Incremental con prototipos")
for i, (v, n, d) in enumerate([("v0.4", "2 nov", "Alertas, modelo, históricos y seguridad"), ("v0.5", "17 nov", "Reportes ciudadanos con foto"), ("v0.6", "18 nov", "Panel, informes y API abierta"), ("v0.7", "19 nov", "Registro, rendimiento y despliegue"), ("v0.8", "25 nov", "Modo oscuro, agrupación y recuperar clave")]):
    x = 1.0 + i * 3.55
    caja(s, x, 2.3, 3.3, 2.75)
    caja(s, x + 0.25, 2.5, 1.2, 0.5, OSC, v, 20, radio=0.5)
    txt(s, x + 1.65, 2.55, 1.5, 0.4, n, 20, GRI, True)
    txt(s, x + 0.25, 3.25, 2.85, 1.7, d, 23)
txt(s, 1.0, 5.3, 17.5, 0.5, "Cada incremento: análisis → diseño → código → prueba → revisión → versión publicada", 25, OSC, True)
for i, (a, b) in enumerate([("3 de 3", "Análisis"), ("5 de 5", "Diseño"), ("9 de 9", "Implementación"), ("3 de 3", "Verificación"), ("En curso", "Cierre: manual, póster y sustentación")]):
    x = 1.0 + i * 3.55
    caja(s, x, 6.05, 3.3, 1.65, VER if i < 4 else "FFF3C4", radio=0.12)
    c = "FFFFFF" if i < 4 else TXT
    txt(s, x + 0.1, 6.2, 3.1, 0.6, a, 30, c, True, PP_ALIGN.CENTER)
    txt(s, x + 0.15, 6.85, 3.0, 0.8, b, 20, c, False, PP_ALIGN.CENTER)
txt(s, 4.6, 8.0, 13.9, 0.9, "Kanban en GitHub Projects · GitFlow con revisión por pull request · 20 de 23 tareas hechas al 6 de diciembre", 22, GRI)
nota(s, "[~50 s] Usé el modelo incremental con prototipos porque el sistema es modular y lo hice solo. Cada incremento pasó por análisis, diseño, código y pruebas, y terminó en una versión publicada; aquí están las principales. El día a día lo llevé en un tablero Kanban y cada cambio entró por un pull request. Las tareas de análisis, diseño, implementación y verificación están hechas; las tres del cierre son las de esta entrega.\n\nSI PREGUNTAN POR ATRASOS: el diseño del modelo y la ingesta del IDEAM y la UNGRD se cerraron un mes tarde, el 1 de noviembre. La API y la aplicación se adelantaron. El Gantt está en el respaldo.")
orden.append(s)

# 10 Demo
s = V[12]
limpiar(s)
cabeza(s, "DEMOSTRACIÓN EN VIVO", "De un foco a una alerta y un informe")
for i, (q, d) in enumerate([("Sin cuenta", "Mapa, filtros, predicción e histórico"), ("Ciudadano", "Reporte con foto y ubicación, desde el celular"), ("Administrador", "Revisa, valida y sale la alerta"), ("Decisión", "Estadísticas e informe en PDF"), ("Control", "Clave incorrecta y permisos por rol")]):
    y = 2.3 + i * 1.25
    caja(s, 1.0, y + 0.05, 2.75, 0.6, VER, q, 21, radio=0.5)
    txt(s, 4.0, y, 4.2, 1.1, d, 23)
foto(s, "p2-mapa-prediccion.png", 8.6, 2.3, 7.35, "Mapa de Vigía con focos y zonas de recurrencia")
foto(s, "p2-mapa-movil.png", 16.2, 2.3, 1.91, "Mapa de Vigía en un celular")
foto(s, "p2-admin-estadisticas.png", 8.6, 6.65, 3.6, "Pantalla de estadísticas")
foto(s, "p2-admin-historicos.png", 12.35, 6.65, 3.6, "Pantalla de históricos")
txt(s, 16.2, 6.75, 2.5, 1.5, "vigia.foxyyts .qzz.io".replace(" ", ""), 18, OSC, True)
nota(s, "[~10 s, luego DEMO de ~8 min] Esto es lo que vamos a ver, en la versión que está en producción. (Cambiar al navegador.)\n\nPASOS: guion completo en Vigia-Guion-Parcial2.\n1. Mapa sin sesión: 48 h, tocar un foco, predicción, histórico.\n2. Login con clave incorrecta.\n3. Celular: reporte con foto.\n4. Administrador: validar. OJO: es un solo clic, sin confirmación, y publica en Telegram.\n5. Estadísticas de 30 días e informe en PDF.\n6. El ciudadano no ve los bloques de gestión.")
orden.append(s)

# 11 Alcance cumplido
s = nueva()
cabeza(s, "CUMPLIMIENTO DEL ALCANCE", "Lo que prometí y dónde se comprueba")
F = [("Compromiso", "Qué quedó funcionando", "Evidencia"),
     ("Datos satelitales e históricos", "FIRMS, INPE, IDEAM y UNGRD", "903.190 focos desde 2018"),
     ("Zonas de incendio recurrente", "Predicción a 3 meses en el mapa", "AUC 0,89 frente a 0,86 de referencia"),
     ("Alertas tempranas", "4 reglas y 3 canales de Telegram", "Escenarios simulados"),
     ("Reportes ciudadanos", "Foto, ubicación y validación", "Demo y 46 pruebas"),
     ("Informes para decidir", "PDF, Excel y CSV por jurisdicción", "Demo y 29 pruebas"),
     ("Web y móvil con roles", "Anónimo, ciudadano, administrador", "Producción y Google Play")]
for i, f in enumerate(F):
    y = 2.25 + i * 0.86
    caja(s, 1.0, y, 17.5, 0.76, OSC if i == 0 else CLA, radio=0.15)
    for x, w, t, b in ((1.3, 5.3, f[0], True), (6.8, 6.0, f[1], i == 0), (13.0, 5.4, f[2], i == 0)):
        txt(s, x, y, w, 0.76, t, 21, "FFFFFF" if i == 0 else (OSC if x < 2 else TXT), b, medio=True)
txt(s, 4.6, 8.45, 13.9, 0.8, [[("Trabajo futuro: ", True, ROJ), ("notificación push en el celular. Estaba prevista; hoy la alerta llega por Telegram.", False, TXT)]], 22)
nota(s, "[~50 s] Comparo lo que prometí con lo que acaban de ver. Las cuatro fuentes están integradas, con más de 900 mil focos. El modelo predice tres meses; en la siguiente les muestro cómo le fue. Las cuatro reglas de alerta funcionan. Los reportes, los informes y los roles los vieron en vivo.\nLo que quedó por fuera es la notificación push al celular: estaba prevista en las tecnologías y preferí terminar el panel y los reportes. La alerta hoy llega por Telegram.")
orden.append(s)

# 12 Modelo: noviembre predicho y ocurrido (cifras: scripts/modelo_noviembre.py)
s = nueva()
cabeza(s, "EL MODELO FRENTE A LA REALIDAD", "Noviembre: lo predicho y lo ocurrido")
f = s.shapes.add_picture(str(E / "p2-modelo-noviembre.png"), Inches(1.0), Inches(2.15), width=Inches(9.6))
f._element.nvPicPr.cNvPr.set("descr", "Dos mapas de Colombia: probabilidad de focos predicha para noviembre de 2026 y zonas donde el satélite detectó focos ese mes")
for i, (a, b) in enumerate([("79 %", "de las 468 zonas más probables tuvo focos: 372 acertadas"),
                            ("AUC 0,89", "De cada 100 parejas de zonas, ordena bien 89; solo con la temporada, 80"),
                            ("948 / 1.418", "zonas con focos esperadas y ocurridas: se quedó corto")]):
    y = 2.3 + i * 1.95
    caja(s, 11.0, y, 7.5, 1.75, CLA if i < 2 else "FFF3C4")
    txt(s, 11.3, y + 0.12, 7.0, 0.75, a, 40, VER if i < 2 else ROJ, True)
    txt(s, 11.3, y + 0.88, 6.95, 0.8, b, 20)
txt(s, 4.6, 8.4, 13.9, 0.8, "Predicción del 2 de noviembre con datos hasta octubre. Zonas de unos 11 km de lado. Un foco no siempre es un incendio.", 18, GRI)
nota(s, "[~60 s] Esta es la prueba que más me interesa, porque el modelo no conocía la respuesta. A la izquierda, lo que predijo el 2 de noviembre, con datos hasta octubre. A la derecha, lo que el satélite vio durante el mes. De las 468 zonas que marcó como más probables, 372 tuvieron focos: casi cuatro de cada cinco. Y si tomo una zona que tuvo focos y otra que no, pone primero a la correcta 89 de cada 100 veces; mirando solo la temporada serían 80.\nTambién falló en algo: esperaba unas 948 zonas con focos y fueron 1.418. Fue el noviembre con más zonas desde 2019, y el modelo no conoce el clima del año. Sirve para decidir dónde mirar primero, no para saber cuántos focos habrá.\n\nSI PREGUNTAN POR EL AUC: es la probabilidad de que le dé más puntaje a una zona que tuvo focos que a una que no. 0,5 es azar y 1 es perfecto. NO es 89 % de acierto. En el último año completo da 0,89 contra 0,86 de la temporada. Contra los reportes de la UNGRD baja a 0,69, porque satélite y reportes no ven lo mismo.\nSI PREGUNTAN SI GANA SIEMPRE: no. En las 468 zonas más probables, la temporada sola acierta 78,6 % y el modelo 79,5 %: casi igual. La ventaja está en ordenar el resto del país. Y es un solo mes.\nSI PREGUNTAN CUÁNTO CUBREN: esas 468 zonas son el 5 % del país y reunieron el 48 % de los focos.")
orden.append(s)

# 13 Arquitectura
s = nueva()
cabeza(s, "CALIDAD TÉCNICA", "Arquitectura, datos y seguridad")
for x, w, t, d in ((1.0, 3.7, "Flutter", "Web y Android con un solo código"), (5.5, 3.7, "Nginx", "Entrada única, detrás de Cloudflare"), (10.0, 3.7, "Django REST", "API, reglas y permisos"), (14.5, 4.0, "PostgreSQL + PostGIS", "Datos y distancias geográficas")):
    caja(s, x, 2.3, w, 1.75, OSC)
    txt(s, x + 0.1, 2.5, w - 0.2, 0.5, t, 23, AMA, True, PP_ALIGN.CENTER)
    txt(s, x + 0.2, 3.05, w - 0.4, 0.9, d, 20, "FFFFFF", False, PP_ALIGN.CENTER)
for x in (4.82, 9.32, 13.82):
    flecha(s, x, 2.93)
caja(s, 5.5, 4.35, 13.0, 0.8, VER, "Celery + Redis: sincroniza cada 3 h, envía alertas, reentrena el modelo y purga fotos", 21, radio=0.25)
txt(s, 1.0, 4.4, 4.3, 0.7, "Todo en Docker Compose", 22, OSC, True, medio=True)
for x, t, l in ((1.0, "Datos íntegros", ["Solo focos dentro de Colombia", "Sin duplicados al repetir una carga", "Respaldo diario de la base"]),
                (6.95, "Acceso controlado", ["JWT que se renueva y se revoca", "Permisos por rol y jurisdicción", "Límite de intentos por IP"]),
                (12.9, "Datos personales", ["Autorización al registrarse", "Fotos privadas y sin metadatos", "Borrado según el estado (Ley 1581)"])):
    caja(s, x, 5.45, 5.6, 2.75)
    txt(s, x + 0.3, 5.6, 5.0, 0.5, t, 25, VER, True)
    txt(s, x + 0.3, 6.2, 5.1, 1.9, ["• " + i for i in l], 21, esp=7)
nota(s, "[~70 s] La app está en Flutter: el mismo código sirve para web y Android. Entra por Nginx a una API en Django, y los datos viven en PostgreSQL con PostGIS, que necesito porque casi todas las reglas son de distancia. Celery hace el trabajo de fondo: sincroniza cada tres horas, envía alertas y reentrena el modelo cada mes.\nEn datos, se descarta lo que cae fuera de Colombia y repetir una carga no duplica. En acceso, cada administrador ve solo los municipios de su entidad y eso lo decide el servidor, no la pantalla. Y las fotos son datos personales: no son públicas, se guardan sin metadatos y se borran a los 7, 30 o 90 días.\n\nSI PREGUNTAN QUÉ FALTA: en la web los tokens se guardan en el navegador (#31). Está mitigado; la solución completa es una cookie que la página no pueda leer.")
orden.append(s)

# 14 Pruebas
s = V[13]
limpiar(s)
cabeza(s, "PRUEBAS Y VALIDACIÓN", "452 pruebas y lo que ayudaron a corregir")
for i, (a, b) in enumerate([("335", "pruebas del backend, todas pasan"), ("117", "pruebas de la aplicación, todas pasan"), ("98 %", "de cobertura del backend"), ("80,5 %", "de cobertura de la app; el mapa, casi todo a mano")]):
    x = 1.0 + i * 4.425
    caja(s, x, 2.25, 4.22, 2.1)
    txt(s, x + 0.3, 2.35, 3.7, 0.8, a, 46, VER, True)
    txt(s, x + 0.3, 3.2, 3.75, 1.1, b, 21)
caja(s, 1.0, 4.6, 7.4, 3.75, "16202A", radio=0.05)
txt(s, 1.3, 4.75, 6.9, 0.4, "Casos inválidos y de error", 21, "FFFFFF", True)
for i, (a, b) in enumerate([("Reporte sin sesión", "401"), ("Ciudadano intenta validar", "403"), ("Reporte de otra jurisdicción", "404"), ("Validar algo ya resuelto", "409"), ("Rango mayor a 31 días", "400")]):
    txt(s, 1.3, 5.35 + i * 0.57, 5.6, 0.5, a, 20, "9FD3FF")
    txt(s, 7.0, 5.35 + i * 0.57, 1.2, 0.5, b, 20, "8CE99A", True)
txt(s, 8.8, 4.6, 9.7, 0.5, "Defectos encontrados y corregidos", 25, OSC, True)
for i, (a, b) in enumerate([("57 % de los focos caía fuera de Colombia", "filtro por contorno"), ("Un administrador veía todo el país", "solo su jurisdicción"), ("Bot bloqueado por exceso de mensajes", "un resumen por sincronización"), ("Mapa lento con 5.000 focos", "de 110 a 10 ms por cuadro")]):
    y = 5.25 + i * 0.79
    caja(s, 8.8, y, 9.7, 0.69, CLA, radio=0.15)
    txt(s, 9.0, y, 5.45, 0.69, a, 18.5, medio=True)
    txt(s, 14.55, y, 3.85, 0.69, "→ " + b, 18.5, VER, True, medio=True)
nota(s, "[~55 s] Ayer volví a correr todo: 452 pruebas, 335 del servidor y 117 de la aplicación, y todas pasan. No solo prueban que funcione: también que rechace lo que debe rechazar, como un ciudadano que intenta validar.\nY sirvieron. Más de la mitad de los focos que llegaban eran de países vecinos. Un administrador podía ver reportes de todo el país. Y en noviembre Telegram me bloqueó el bot porque enviaba hasta 350 mensajes al día; ahora manda un resumen.\n\nSI PREGUNTAN QUÉ NO SE PROBÓ: pruebas de carga, un estudio formal de usabilidad y el dibujo del mapa, que reviso a mano.\nDocumento: calidad.pdf, con los 452 casos.")
orden.append(s)

# 15 Entrega
s = nueva()
cabeza(s, "ENTREGA Y DOCUMENTACIÓN", "Se puede usar, instalar y mantener")
for x, t, l in ((1.0, "Usar", ["Web: vigia.foxyyts.qzz.io", "Android: prueba cerrada en Google Play", "Guía de uso por rol"]),
                (6.95, "Instalar", ["Código abierto en GitHub (GPL v3)", "Un comando: docker compose up", "Manual técnico paso a paso"]),
                (12.9, "Mantener", ["Despliegue con respaldo y vuelta atrás", "Pruebas automáticas en cada cambio", "API documentada en /api/docs/"])):
    caja(s, x, 2.3, 5.6, 4.0)
    txt(s, x + 0.35, 2.5, 5.0, 0.7, t, 34, VER, True)
    txt(s, x + 0.35, 3.4, 5.0, 2.8, ["• " + i for i in l], 23, esp=10)
caja(s, 1.0, 6.65, 17.5, 1.2, OSC, "Se entrega: documento final · manual técnico · plan y resultados de pruebas · código · póster", 25, radio=0.2)
nota(s, "[~30 s] Vigía está en línea y la app está en prueba cerrada en Google Play, y varios compañeros ya tienen acceso. El código es abierto, se levanta con un comando y el manual técnico explica la instalación, la operación y el uso por rol. Cada despliegue hace un respaldo antes y se puede devolver.")
orden.append(s)

# 16 Conclusiones
s = V[14]
limpiar(s)
cabeza(s, "CONCLUSIONES", "Qué responde Vigía y qué sigue")
for i, (a, b) in enumerate([("Sí se puede integrar.", "Cuatro fuentes abiertas en un solo mapa, en español y sin costo de licencias."), ("El histórico sirve para anticipar.", "El modelo señala dónde suele repetirse el fuego; no predice cuándo se enciende."), ("La alerta necesita a las personas.", "El satélite tarda horas; el reporte validado cubre parte de ese vacío.")]):
    y = 2.3 + i * 1.45
    caja(s, 1.0, y, 17.5, 1.28)
    caja(s, 1.3, y + 0.24, 0.8, 0.8, VER, str(i + 1), 26, radio=0.5)
    txt(s, 2.5, y, 15.7, 1.28, [[(a + " ", True, OSC), (b, False, TXT)]], 25, medio=True)
txt(s, 1.0, 6.8, 5.0, 0.5, "Lo que sigue", 26, OSC, True)
for x, t in ((1.0, "Notificación push"), (5.43, "Clima en el modelo"), (9.86, "Sensores en campo"), (14.29, "Piloto con una entidad")):
    caja(s, x, 7.45, 4.2, 0.75, OSC, t, 22, radio=0.4)
nota(s, "[~45 s] Vuelvo a la pregunta. Sí se pueden integrar esas fuentes y entregarlas de forma comprensible; es lo que vieron. El histórico ayuda a anticipar dónde se repite el fuego, pero no predice cuándo se va a encender. Y la tecnología sola no alcanza: el satélite tarda horas, así que hacen falta ciudadanos que reporten y entidades que validen.\nLo que sigue es la notificación push, sumar el clima al modelo, sensores y, sobre todo, un piloto con una entidad como Cornare.\n\nOJO: hoy no hay convenio con ninguna entidad. No decir que Cornare lo usa.")
orden.append(s)

# 17 Gracias
s = V[15]
nota(s, "[~5 s] Gracias. Quedo atento a sus preguntas.")
orden.append(s)

# Respaldo: mapa de navegación, Gantt y referencias
s = V[9]
poner(forma(s, "Sección"), "RESPALDO · DISEÑO")
nota(s, "[respaldo] Mapa de navegación acordado con la docente el 30 de septiembre.")
orden.append(s)
s = V[11]
limpiar(s)
cabeza(s, "RESPALDO · CRONOGRAMA AL 6 DE DICIEMBRE", "20 de 23 tareas hechas; 3 en curso")
f = s.shapes.add_picture(str(P / "gantt-cronograma.png"), Inches(3.6), Inches(2.05), height=Inches(7.5))
f._element.nvPicPr.cNvPr.set("descr", "Diagrama de Gantt del proyecto al 6 de diciembre de 2026")
nota(s, "[respaldo] D4, I1c, I2 y D5 terminaron después de lo planeado; I3 e I1b, antes. El push (FCM) salió de I4 y quedó como trabajo futuro (#43).")
orden.append(s)
orden += [V[16], V[17]]

# Reordenar y quitar la que sobra (la 8 original: objetivos 3 y 4)
lst = prs.slides._sldIdLst
por_id = {e.rId: e for e in list(lst)}
rid = {id(prs.part.related_part(r)): r for r in por_id}
usados = [por_id[rid[id(s.part)]] for s in orden]
for r, e in por_id.items():
    lst.remove(e)
    if not any(e is u for u in usados):
        prs.part.drop_rel(r)
for e in usados:
    lst.append(e)
prs.core_properties.title = "Vigía — Parcial_2"
prs.save(P / "Vigia-Parcial2.pptx")
print(len(orden), "diapositivas")
