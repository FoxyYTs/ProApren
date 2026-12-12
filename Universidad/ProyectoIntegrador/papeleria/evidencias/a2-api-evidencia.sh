#!/usr/bin/env bash
# Evidencia de la API con curl real contra el stack (nginx 127.0.0.1:8080).
# Cada comando se imprime exactamente como se ejecuta (eval). La contraseña se lee de un archivo
# temporal fuera del repositorio; contraseña y tokens se enmascaran en la salida.
set -u
PW=$(cat "$(dirname "$0")/.pw"); export PW
mask(){ sed -E -e "s/${PW}/********/g" -e 's/(eyJ[A-Za-z0-9_-]{6})[A-Za-z0-9_.-]+([A-Za-z0-9_-]{6})/\1…[token enmascarado]…\2/g'; }
W="-w '\\n[HTTP %{http_code}]\\n'"
run(){ echo "### $1"; echo "\$ $2"; eval "$2" 2>&1 | mask; echo; }
echo "# Evidencia — API REST de Vigía con JWT y permisos por rol"
echo "# Fecha: $(date '+%Y-%m-%d %H:%M %Z') · stack real: nginx 127.0.0.1:8080 → gunicorn (develop $(git -C ~/Proyectos/Vigia rev-parse --short develop), PR #28 mergeado) → PostGIS"
echo "# Comandos curl tal cual se ejecutaron (zsh/bash). \$PW y \$ACCESS son variables de shell con la"
echo "# contraseña y el token de acceso; en las respuestas, la contraseña y los tokens están enmascarados."
echo "# Usuario de prueba: demo_ciudadano (rol ciudadano)."
echo
run "1. Sin token: /api/reportes/ es un endpoint protegido y rechaza la petición (401)" \
  "curl -sS $W 'http://127.0.0.1:8080/api/reportes/'"
run "2. Obtención del JWT (access + refresh) (200)" \
  "curl -sS $W -X POST 'http://127.0.0.1:8080/api/auth/token/' -H 'Content-Type: application/json' -d \"{\\\"username\\\":\\\"demo_ciudadano\\\",\\\"password\\\":\\\"\$PW\\\"}\""
C="ACCESS=\$(curl -sS -X POST 'http://127.0.0.1:8080/api/auth/token/' -H 'Content-Type: application/json' -d \"{\\\"username\\\":\\\"demo_ciudadano\\\",\\\"password\\\":\\\"\$PW\\\"}\" | python3 -c 'import sys,json; print(json.load(sys.stdin)[\"access\"])')"
echo "\$ $C"; eval "$C"; export ACCESS; echo
run "3. Consulta autenticada: perfil del usuario del token (200)" \
  "curl -sS $W -H \"Authorization: Bearer \$ACCESS\" 'http://127.0.0.1:8080/api/auth/yo/'"
run "4. Consulta autenticada: reportes propios del ciudadano (200)" \
  "curl -sS $W -H \"Authorization: Bearer \$ACCESS\" 'http://127.0.0.1:8080/api/reportes/'"
run "5. Permiso por rol: un ciudadano no puede validar reportes; solo el administrador (403)" \
  "curl -sS $W -X POST -H \"Authorization: Bearer \$ACCESS\" 'http://127.0.0.1:8080/api/reportes/1/validar/'"
run "6. Focos de incendio (200). /api/focos/ es público por diseño: lo consume el Mapa Interactivo, que no exige sesión" \
  "curl -sS $W 'http://127.0.0.1:8080/api/focos/?desde=2026-10-01&hasta=2026-10-04&fuente=NASA_FIRMS&bbox=-76,5,-74,7'"
run "7. Validación de entrada: rango de fechas mayor a 31 días (400)" \
  "curl -sS $W 'http://127.0.0.1:8080/api/focos/?desde=2026-01-01&hasta=2026-09-01'"
run "8. Validación de entrada: fecha con formato inválido (400)" \
  "curl -sS $W 'http://127.0.0.1:8080/api/focos/?desde=04-10-2026'"
