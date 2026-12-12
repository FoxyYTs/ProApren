"""Arma documento-final.tex con las secciones vigentes de anteproyecto.tex más lo nuevo (scripts/final-*.tex)."""
import re
from pathlib import Path

P = Path(__file__).resolve().parent.parent
a = (P / "anteproyecto.tex").read_text()
pre, cuerpo = a.split(r"\begin{document}")


def seccion(titulo):
    i = cuerpo.index(rf"\section{{{titulo}}}")
    m = re.search(r"\n(% -{20,}\n)?\\section\{|\n% -{20,}\n\\clearpage", cuerpo[i + 5:])
    return cuerpo[i:i + 5 + m.start()].rstrip() + "\n\n"


def cambiar(t, *pares):
    for x, y in pares:
        assert t.count(x) == 1, (t.count(x), x)
        t = t.replace(x, y)
    return t


modelo = (P / "modelo.tex").read_text()
fig_estacion = re.search(r"\\begin\{figure\}\[H\]\n\\centering\n\\begin\{tikzpicture\}.*?\\end\{figure\}", modelo, re.S).group()
tab_variables = re.search(r"\\begin\{table\}\[H\](?:(?!\\end\{table\}).)*?label\{tab:variables\}.*?\\end\{table\}", modelo, re.S).group()

pre = pre.replace(r"\usepackage{csquotes}", "\\usepackage{csquotes}\n\\usepackage{array}\n\\usepackage{pgfplots}\n\\pgfplotsset{compat=1.18}\n\\usetikzlibrary{arrows.meta,babel}\n\\newcolumntype{L}[1]{>{\\raggedright\\arraybackslash}p{#1}}\n\\setlength{\\emergencystretch}{3em}\n\\usepackage{needspace}\n\\addto\\captionsspanish{\\renewcommand{\\contentsname}{Tabla de Contenido}\\renewcommand{\\listfigurename}{Lista de Figuras}\\renewcommand{\\listtablename}{Lista de Tablas}}")
pre = pre.replace(r"\begin{document}", "")

planteamiento = cambiar(
    seccion("Planteamiento del Problema"),
    ("El problema no es la falta de datos, sino que están repartidos.", "El problema no es la falta de datos, sino que están repartidos. NASA FIRMS permite suscribirse a\navisos por correo sobre los focos de una zona \\parencite{firmsalertas}, pero ese aviso solo cubre sus\npropias detecciones."),
    ("información por su cuenta e interpretarla, y ninguna de esas fuentes le avisa cuando\naparece un foco nuevo en su zona.", "información por su cuenta e interpretarla."),
)
planteamiento = re.sub(r"La primera barrera es de acceso\..*?\n\n", lambda _: r"""La primera barrera es de acceso. Cada fuente tiene su propio portal, varios están en inglés o en
portugués y suponen que quien consulta sabe leer datos satelitales. Un funcionario municipal o un
habitante rural puede tener derecho a esos datos y aun así no tener cómo usarlos.

""", planteamiento, flags=re.S)
planteamiento = cambiar(planteamiento, ("Por último, no existe un mecanismo que convierta estos datos dispersos en informes\nconsolidados que respalden", "Por último, estas fuentes no entregan informes que reúnan los datos y respalden"))

alcance = seccion("Alcance del Proyecto")
alcance = alcance[:alcance.index(r"\subsection{Stack Tecnológico}")]
alcance = cambiar(
    alcance,
    ("queda contemplada en la sección de Visión Futura", "queda contemplada en la sección de Trabajo Futuro"),
    ("pasado ese plazo, de los reportes validados solo se conserva\nuna miniatura como evidencia.", "pasado ese plazo solo se conserva una miniatura como evidencia."),
    ("alertas, incluidas las que aún deben confirmarse, y uno interno de monitoreo del sistema\npara el equipo de desarrollo.", "alertas, incluidas las que aún deben confirmarse, y uno interno para el equipo de Vigía, que\nrecibe las acumulaciones de reportes por revisar."),
    ("dispositivo (no se admiten imágenes de la galería)", "dispositivo (la aplicación móvil no admite imágenes de la galería)"),
)

metod = seccion("Diseño Metodológico")
i, j = metod.index("Al 9 de noviembre de 2026 están terminadas"), metod.index("\\begin{table}[h]")
metod = metod[:i] + r"""Al 6 de diciembre de 2026 están terminadas 20 de las 23 tareas: todas las de análisis, diseño,
implementación y verificación. Las tres de cierre corresponden a esta entrega. El orden real no fue
igual al planeado. La API (I3) se cerró el 23 de septiembre, antes de su periodo, porque se decidió
tener pronto la aplicación de punta a punta. En cambio, el diseño del modelo (D4), los históricos
(I1c) y el modelo de recurrencia (I2) terminaron el 1 de noviembre, después de lo previsto, y la
parte de informes del diseño D5 se resolvió junto con el panel (I6). La notificación \textit{push} se
separó del incremento I4 en una tarea propia (\#43) y quedó como trabajo futuro.

""" + metod[j:]
metod = metod.replace("estado al 9 de\nnoviembre de 2026", "estado al 6 de\ndiciembre de 2026").replace("9 de noviembre de 2026", "6 de diciembre de 2026").replace("el 9\nde noviembre de 2026", "el 6\nde diciembre de 2026")
metod = cambiar(
    metod,
    ("Vencido; en curso (predicción hecha)", "Hecho (18 nov, con I6)"),
    ("En curso desde el 4 oct (web y Android publicadas; faltan reportes ciudadanos)", "Hecho (17 nov)"),
    (r"\#27 & 27 oct -- 20 nov & Pendiente", r"\#27 & 27 oct -- 20 nov & Hecho (19 nov)"),
    (r"\#16 & 10 nov -- 24 nov & Pendiente", r"\#16 & 10 nov -- 24 nov & Hecho (18 nov)"),
    ("En revisión (venció 6 nov)", "Hecho (actualizado 6 dic)"),
    (r"\#18 & 6 oct -- 27 nov & En curso", r"\#18 & 6 oct -- 27 nov & Hecho"),
    ("En curso (adelantado)", "Hecho"),
    (r"9 nov -- 4 dic & Pendiente", r"9 nov -- 4 dic & En curso"),
    (r"16 nov -- 5 dic & Pendiente", r"16 nov -- 5 dic & En curso"),
    (r"1 dic -- 7 dic & Pendiente", r"1 dic -- 7 dic & En curso"),
    ("estado se tomó de los \\textit{issues} y del tablero Kanban de github.com/FoxyYTs/Vigia", "estado se tomó de los \\textit{issues} y las versiones publicadas en github.com/FoxyYTs/Vigia"),
)
assert "noviembre de 2026" not in metod.split("Cronograma}")[1].replace("1 de noviembre", ""), "queda una fecha vieja"
metod = metod.replace("\\begin{longtable}", "\\begin{singlespace}\\small\n\\begin{longtable}", 1).replace("\\end{longtable}", "\\end{longtable}\n\\end{singlespace}", 1)

nav = cambiar(seccion("Mapa de Navegación"), (r"\section{", r"\subsection{"), ("interno de monitoreo", "interno para el equipo"))


# Versión corta del 6-dic, por observación de la docente; el anteproyecto entregado conserva la anterior.
objetivos = r"""\section{Objetivos}

\subsection{Objetivo General}

Desarrollar un sistema de alerta temprana de incendios forestales, mediante la integración de datos
satelitales, históricos y aprendizaje automático, para la notificación a entidades públicas y
ciudadanos en Colombia.

\subsection{Objetivos Específicos}

\begin{enumerate}
    \item Analizar las fuentes de datos y las necesidades de los usuarios, para la definición del
          alcance del sistema.
    \item Diseñar la arquitectura, la base de datos, el modelo de recurrencia y las interfaces del
          sistema.
    \item Implementar una plataforma web y móvil con mapa de riesgo, alertas, reportes ciudadanos,
          informes y predicción de zonas recurrentes.
    \item Verificar el funcionamiento del sistema mediante pruebas por módulo y simulaciones de alerta.
\end{enumerate}

"""


def parte(n):
    t = (P / "scripts" / f"final-{n}.tex").read_text()
    return t.replace("%%NAVEGACION%%", nav).replace("%%ESTACION%%", fig_estacion).replace("%%VARIABLES%%", tab_variables)


salida = pre + r"\begin{document}" + parte("inicio") + planteamiento + parte("justificacion") + \
    objetivos + alcance + metod + parte("desarrollo")
# Título y etiqueta solo en la primera página de cada tabla larga.
salida = re.sub(r"(\\caption\{[^\n]*\}\\label\{[^}]*\}\\\\) \\hline\n([^\n]*?) \\hline \\endhead",
                lambda m: f"{m[1]} \\hline\n{m[2]} \\hline \\endfirsthead\n\\hline {m[2]} \\hline \\endhead", salida)
(P / "documento-final.tex").write_text(salida)
