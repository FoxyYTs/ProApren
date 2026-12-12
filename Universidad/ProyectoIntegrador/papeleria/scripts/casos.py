"""Genera el anexo de casos de prueba (longtable) desde el junit de pytest y el --machine de flutter."""
import json, re, sys, collections
import xml.etree.ElementTree as ET

junit, machine, salida = sys.argv[1:4]
MODULOS = {
    "usuarios": ("AUT", "Autenticación y roles"),
    "satelital": ("SAT", "Datos satelitales"),
    "historico": ("HIS", "Datos históricos"),
    "prediccion": ("REC", "Modelo de recurrencia"),
    "reportes": ("REP", "Reportes ciudadanos"),
    "alertas": ("ALE", "Motor de alertas"),
    "notificaciones": ("NOT", "Notificaciones"),
    "administracion": ("ADM", "Panel de administración"),
    "app": ("APP", "Aplicación web"),
}

def tex(s):
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
                 ("_", r"\_"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\^{}")]:
        s = s.replace(a, b)
    return s

def humano(nombre):
    nombre = re.sub(r"^test_", "", nombre)
    # pytest escapa lo que no es ASCII en los parámetros (Bogot\xe1).
    nombre = re.sub(r"\\x([0-9a-f]{2})", lambda m: chr(int(m[1], 16)), nombre)
    base, _, param = nombre.partition("[")
    base = base.replace("_", " ")
    texto = base[:1].upper() + base[1:]
    if param:
        texto += f" ({param.rstrip(']').split('-')[0].replace('_', ' ')[:30]})"
    return texto

casos = []  # (modulo, caso, archivo, resultado)
for tc in ET.parse(junit).iter("testcase"):
    partes = tc.get("classname").split(".")
    app, archivo = partes[1], f"backend/apps/{partes[1]}/tests/{partes[3]}.py"
    fallo = tc.find("failure") is not None or tc.find("error") is not None
    casos.append((app, humano(tc.get("name")), archivo, "Falla" if fallo else "Pasa"))

tests, suites = {}, {}
eventos = []
for linea in open(machine):
    try:
        e = json.loads(linea)
    except ValueError:
        continue
    if isinstance(e, dict):
        eventos.append(e)
for e in eventos:
    if e.get("type") == "suite":
        suites[e["suite"]["id"]] = e["suite"]["path"]
    elif e.get("type") == "testStart" and not e["test"]["name"].startswith("loading "):
        tests[e["test"]["id"]] = e["test"]
    elif e.get("type") == "testDone" and e["testID"] in tests and not e.get("hidden"):
        t = tests[e["testID"]]
        ruta = suites[t["suiteID"]].split("/app/", 1)[-1]
        nombre = t["name"]
        casos.append(("app", nombre[:1].upper() + nombre[1:], "app/" + ruta, "Pasa" if e["result"] == "success" else "Falla"))

orden = list(dict.fromkeys(m for m in MODULOS))
casos.sort(key=lambda c: (orden.index(c[0]), c[2]))
contador = collections.Counter()
filas = []
for app, caso, archivo, res in casos:
    pref, nombre_mod = MODULOS[app]
    contador[pref] += 1
    filas.append(f"CP-{pref}-{contador[pref]:02d} & {tex(caso)} & \\texttt{{{tex(archivo.rsplit('/', 1)[-1]).replace(chr(92) + '_', chr(92) + '_' + chr(92) + 'allowbreak ')}}} & {res} \\\\")

with open(salida, "w") as f:
    f.write("% Generado por casos.py desde los resultados reales de pytest y flutter test. No editar a mano.\n")
    f.write("\\begin{longtable}{>{\\raggedright\\arraybackslash}p{0.12\\linewidth}>{\\raggedright\\arraybackslash}p{0.54\\linewidth}>{\\raggedright\\arraybackslash}p{0.20\\linewidth}p{0.06\\linewidth}}\n")
    f.write("\\caption{Casos de prueba ejecutados}\\label{tab:casos}\\\\\n\\hline\n")
    cab = "\\textbf{ID} & \\textbf{Caso} & \\textbf{Archivo} & \\textbf{Res.} \\\\\n\\hline\n"
    f.write(cab + "\\endfirsthead\n\\hline\n" + cab + "\\endhead\n")
    f.write("\n".join(filas) + "\n\\hline\n\\end{longtable}\n")

print(len(casos), "casos;", sum(c[3] == "Pasa" for c in casos), "pasan;", dict(contador))
