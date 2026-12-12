# Revisión A1: UI Flutter, Login + Mapa Interactivo (formato IEEE 1028, inspección)

| Campo | Valor |
|---|---|
| Proyecto | Vigía, Parcial_1 de Proyecto Integrador (ING01207), 5-oct-2026 |
| Artefacto | PR #28 `FoxyYTs/Vigia`, `feature/app-login-mapa` → `develop` (10 commits, +3936/−20) |
| Autor | A1 |
| Revisor / registrador | A5 (revisor de calidad) |
| Fecha | 2026-10-04 |
| Tipo de revisión | Inspección (IEEE 1028): el revisor prepara solo, registra hallazgos y no corrige |
| Estado del PR | **Mergeado durante la revisión** (2026-10-04 19:29Z, merge `99546d5` en `develop`). Lo que hay que corregir va en una rama `fix/*` nueva |

## 1. Alcance

El objetivo es comprobar que la entrega de A1 cumple los criterios 8 (avance funcional
verificable) y 9 (calidad técnica) de la rúbrica del Parcial_1, que respeta el mapa de navegación
y el alcance del `anteproyecto.tex`, y que se ajusta a ISO/IEC 25010, OWASP Top 10, WCAG 2.1,
SOLID, Twelve-Factor, Conventional Commits, Git-Flow, buenas prácticas de PR, ISO/IEC 29119 y la
Ley 1581.

## 2. Materiales revisados

- `gh pr view 28` / `gh pr diff 28`, los 10 commits (`git log develop..feature/app-login-mapa`) y
  el worktree `agent-a5ed603de3ace2494` (HEAD `edfd4a4`, idéntico al contenido mergeado).
- Todo `app/lib/`, `app/test/`, `app/pubspec.yaml`, `app/web/`, `app/android/app/src/main/AndroidManifest.xml`
  y `app/design/README.md`. También `backend/apps/satelital/views.py` y sus tests,
  `backend/config/settings/{base,production}.py`, `nginx/nginx.conf`, `nginx/Dockerfile`,
  `docker-compose.yml`, `.gitignore`, `app/.gitignore` y `README.md`.
- Capturas de Stitch (`app/design/stitch/*.png`) y capturas reales
  (`papeleria/evidencias/a1-*.png`, 8 archivos).
- Vault: `Vigia-Mapa-Navegacion.md`, `Vigia-Plan-Agentes-Parcial1.md` y las notas de normas
  indicadas. Alcance: `anteproyecto.tex` §Alcance del Proyecto.

## 3. Pruebas ejecutadas por el revisor

| Prueba | Resultado |
|---|---|
| `flutter analyze` (copia limpia por `git archive`) | **No issues found** |
| `flutter test` | **18/18 pasan** |
| `pytest` del backend en Docker (`vigia-backend-a1`, red `vigia_default`, `.env` del stack, settings `local`, `--create-db`) | **129 passed**, cobertura 98 %, `satelital/views.py` 96 % |
| E2E con Playwright y Chromium headless contra **:8080** (stack real ya mergeado) y contra :8082 (respaldo) | Todo el flujo pasa en los dos (ver abajo) |
| Nginx con el `nginx.conf` del PR y **sin** `app/build/web` (contenedor desechable) | `/` → **403**, `/cualquier-ruta` → **500** (*rewrite or internal redirection cycle*). Docker crea el directorio del host **como root** |
| 130 logins fallidos con `X-Forwarded-For` fijo, y luego uno con otro valor | 107 × 401 antes del primer 429 (3 workers × 60/h). Con otra XFF vuelve a dar 401 (ver m2) |
| `EXPLAIN max(fecha_hora)` sobre 870 280 focos | Index Only Scan paralelo; `/api/focos/ultimo/` responde en unos 30 ms |

**Flujo E2E en :8080 (escritorio 1440×900 y móvil 390×844):**

- El mapa carga sin sesión: Flutter pinta a ~1,5 s y llegan `focos/ultimo/` + `focos/` (156
  focos en 48 h, 134 FIRMS y 22 INPE).
- Filtros: 7 días hace 4 páginas en paralelo. 31 días hace 10 páginas en unos 0,9 s, muestra
  7 029 en total y dibuja 5 000. El filtro INPE manda `fuente=INPE_QUEIMADAS`. El selector de
  fecha de corte abre en español.
- El detalle de un foco (clic sobre el círculo) muestra fuente, satélite, fecha, coordenadas,
  confianza y FRP.
- Login: enviar vacío muestra los dos errores sin llamar a la API. Con una contraseña mala sale
  401 y "Usuario o contraseña incorrectos.", y el campo se limpia. Con credenciales válidas se
  obtiene 200, se hace `auth/yo/` y se abre `#/panel` con el perfil real.
- Al recargar, la sesión se restaura en el panel. "Cerrar sesión" vuelve al mapa con un snackbar
  y borra los tokens. Abrir `#/panel` sin sesión muestra el login. El botón Atrás del navegador
  funciona.
- Móvil: el contador va en un chip, los filtros en una hoja inferior y el login y el panel se
  apilan bien.

**Stitch frente a la app real:** la app respeta la estructura, la paleta (#1B5E3A, #D9531E,
#7B1E5A) y los componentes: panel lateral con rango, fuente, contador y leyenda, tarjeta de
detalle y login en dos columnas. Se quitaron, y quedó documentado en `app/design/README.md`, lo
que Stitch inventó: "Notificar a Bomberos/UNGRD", "¿Olvidó su contraseña?", capas, descarga y
"nivel de alerta". Es una buena decisión para el criterio 8. Las capturas `a1-*.png` coinciden
con lo que hoy se ve en vivo.

## 4. Conformidades verificadas

- **Mapa de navegación:** raíz → `Mapa Interactivo` (público, `/`) + `Iniciar Sesión` (`/login`)
  → panel con los bloques "Gestionar X" con sus nombres exactos. El panel exige sesión
  (`_RequiereSesion`). La estructura no se modificó (ver m4 por dos nodos que faltan).
- **Alcance:** solo `Gestionar Usuario` muestra datos reales. Los otros 5 bloques llevan
  "Próximo incremento". No aparece ninguna función de *Visión Futura* ni de "No abarca".
- **OWASP:** no hay secretos en el diff. `.env`, `app/build/` y `.dart_tool/` están ignorados y
  `git ls-files` solo trae `.env.example`. El cliente no expone el cuerpo de un 500 y el mensaje
  de error nunca incluye tokens. El rol del JWT solo decide la interfaz y la API autoriza. La
  validación del usuario en el cliente usa el mismo patrón que Django (`^[\w.@+-]+$`, ≤150).
- **Endpoint `GET /api/focos/ultimo/`:** hereda `AllowAny` del viewset, igual que `focos/`,
  porque el mapa es público. Solo devuelve un timestamp, así que no expone datos. Es una
  `@action` de solo lectura con 2 tests (con datos y sin datos). La cobertura de pruebas del
  caso vacío es correcta.
- **`proxy_pass`:** el diagnóstico es correcto. `http://backend:8000/` recortaba `/api/` y
  `http://backend:8000` conserva la URI. Verificado en vivo: `/api/*` responde 200 detrás de
  Nginx.
- **Twelve-Factor III:** la URL de la API va por `--dart-define=API_BASE_URL`, y en web se usa el
  mismo origen.
- **SOLID/DIP:** `VigiaApi` recibe el `http.Client` y `AuthProvider` recibe `AlmacenTokens`, lo
  que permite probar con `MockClient` y almacenamiento en memoria. Las pantallas solo leen
  providers.
- **Usabilidad:** los mensajes salen en español para 401, 429, red caída, timeout y 5xx. Hay
  estado vacío ("No hay focos en este rango…") con botón Reintentar ante errores. Se evita el
  mapa vacío arrancando en el último foco, y se avisa al truncar a 5 000.
- **WCAG (parcial):** los campos tienen etiqueta visible, el botón de mostrar contraseña tiene
  tooltip y hay un test que lo verifica. Los errores van en `liveRegion`, el color siempre
  acompaña a la leyenda, el texto principal cumple AA y los botones miden ≥40 px (los
  principales, 48).
- **Commits/PR:** los 10 commits siguen Conventional Commits con tipos y alcances correctos
  (`fix(nginx)`, `feat(satelital)`, `build(docker)`, `test(app)`…) y ninguno lleva
  `Co-Authored-By`. Se respetó Git-Flow (`feature/*` → `develop`, merge hecho por José). El PR
  explica qué, por qué, cómo probar, capturas y *breaking changes*, y referencia #15.
- **Ley 1581:** el mapa público no muestra datos personales. El perfil solo se lo ve su dueño. El
  usuario de las evidencias es ficticio (`demo_vigia@vigia.local`).

## 5. Hallazgos

### 5.1 Corregir antes de la demo de mañana (rama `fix/*`)

#### M1 · Mayor: Sin `flutter build web`, Nginx queda roto y el directorio del build queda de root

- **Ubicación:** `docker-compose.yml:105-108`, `nginx/nginx.conf:48-53` y `nginx/Dockerfile:1-10`.
- **Norma / criterio:** ISO/IEC 25010 (fiabilidad: madurez y recuperabilidad), Twelve-Factor V
  (build/release/run) y rúbrica 8 (la demo depende de esto).
- **Evidencia:**
  - El bind mount reemplaza el placeholder del Dockerfile. Si `app/build/web` no existe, Docker
    lo crea vacío y **con dueño root** en el host. En ese caso `/` responde 403 y cualquier otra
    ruta responde 500 por el ciclo de `try_files … /index.html`. Lo verifiqué con un contenedor
    desechable.
  - Después, `flutter build web` falla por permisos y hay que usar `sudo rm`. El directorio de
    prueba que quedó en el scratchpad tampoco se puede borrar sin root.
  - El comentario de `nginx.conf:49` ("Sin build, queda el placeholder") es falso, y el del
    Dockerfile ("mientras tanto esta imagen sirve un placeholder") también dejó de ser cierto.
  - Hoy funciona porque José compiló antes de levantar, pero cualquier `docker compose up` desde
    un clon limpio o desde otra máquina deja la demo caída.
- **Corrección:** elegir una de estas dos:
  - (a) Nginx multi-stage: `FROM ghcr.io/cirruslabs/flutter AS build … RUN flutter build web`
    y `COPY --from=build /app/build/web /usr/share/nginx/html`, y quitar el bind mount.
  - (b) Si se mantiene el mount: `try_files $uri $uri/ /index.html =404;`, corregir los dos
    comentarios y agregar al README una verificación previa
    (`test -f app/build/web/index.html || { echo "falta flutter build web"; exit 1; }`).
  - Para mañana basta con (b) y con **no borrar `app/build/web`** antes de la demo.

#### m1 · Menor: El contador por fuente no suma el total cuando hay truncado

- **Ubicación:** `app/lib/widgets/panel_filtros.dart:133-163` y
  `app/lib/providers/focos_provider.dart:166`.
- **Norma / criterio:** ISO/IEC 25010 (adecuación funcional: corrección) y rúbrica 8
  ("demostración clara").
- **Evidencia:** con 31 días la tarjeta dice **7 029 focos**, pero el desglose dice NASA FIRMS
  4 102 + INPE 898 = 5 000. `contarPorFuente` cuenta solo los focos dibujados y `total` sale del
  `count` de la API. Si en la demo se elige 31 días, la docente ve cifras que no cuadran.
- **Corrección:** cuando `truncado` sea verdadero, rotular el desglose como "de los 5 000
  dibujados", u obtener el conteo real por fuente con dos peticiones `page_size=1&fuente=…` y
  leer `count`. Para mañana alcanza con el rótulo. La otra salida es hacer la demo con 48 h o
  7 días, donde no hay truncado.

### 5.2 Issue posterior

#### m2 · Menor: El límite de intentos del login se evade con `X-Forwarded-For` y es por proceso

- **Ubicación:** `nginx/nginx.conf:18` y `backend/config/settings/base.py:113-127` (sin
  `NUM_PROXIES` ni `CACHES`).
- **Norma / criterio:** OWASP A07:2021 (fallas de identificación y autenticación).
- **Evidencia:** Nginx agrega la XFF que manda el cliente (`$proxy_add_x_forwarded_for`). Sin
  `NUM_PROXIES`, DRF usa la cadena completa como identidad, así que basta con cambiar la cabecera
  para obtener un cupo nuevo. Verificado: después del 429 con XFF A, la XFF B vuelve a dar 401.
  Además, con LocMem y 3 workers, el límite real es de unos 180/h. El throttling es código
  anterior al PR, pero este PR es el que deja `/api/` accesible por Nginx por primera vez.
- **Corrección:** detrás de cloudflared, usar
  `proxy_set_header X-Forwarded-For $http_cf_connecting_ip;` (o `$remote_addr`), definir
  `"NUM_PROXIES": 1` en `REST_FRAMEWORK` y poner `CACHES` sobre Redis.

#### m3 · Menor: Nginx no envía cabeceras de seguridad y expone su versión

- **Ubicación:** `nginx/nginx.conf:5-9`.
- **Norma / criterio:** OWASP A05:2021 (configuración de seguridad incorrecta).
- **Evidencia:** `curl -I :8080/` devuelve `Server: nginx/1.27.5` y ninguna de estas cabeceras:
  `X-Content-Type-Options`, `X-Frame-Options`/`frame-ancestors`, `Referrer-Policy`,
  `Content-Security-Policy`.
- **Corrección:** `server_tokens off;` y
  `add_header X-Content-Type-Options nosniff always; add_header X-Frame-Options DENY always;
  add_header Referrer-Policy strict-origin-when-cross-origin always;`. La CSP debe permitir
  `tile.openstreetmap.org` (img) y `'wasm-unsafe-eval'` si se usa el renderer canvaskit.

#### m4 · Menor: Faltan dos nodos del mapa de navegación

- **Ubicación:** `app/lib/screens/panel_screen.dart:18-24` y `app/lib/screens/login_screen.dart`.
- **Norma / criterio:** regla del proyecto (el mapa no se reestructura) y rúbrica 9 (navegación
  coherente).
- **Evidencia:** el árbol tiene `Gestionar Usuario → Gestionar Permisos` (la única subpágina) y
  el nodo se llama `Iniciar Sesión/Registrar Sesión`. La app no muestra `Gestionar Permisos` ni
  el registro, ni siquiera como "Próximo incremento", aunque `POST /api/auth/registro/` ya
  existe. Si la docente compara el árbol con la app, faltan dos nodos.
- **Corrección:** agregar dentro de la tarjeta `Gestionar Usuario` un sub-bloque
  `Gestionar Permisos` (Próximo incremento) y en el login un enlace "Crear cuenta"
  (Próximo incremento, o funcional contra `auth/registro/`).

#### m5 · Menor: En web los tokens son legibles por cualquier XSS y el logout no revoca el refresh

- **Ubicación:** `app/lib/data/storage/almacen_tokens.dart:13-17`,
  `app/lib/providers/auth_provider.dart:62-65` y `backend/config/settings/base.py:130-133`.
- **Norma / criterio:** OWASP A07/A02 (tokens de larga vida mal custodiados) e ISO/IEC 25010
  (seguridad: confidencialidad).
- **Evidencia:** `localStorage` guarda `FlutterSecureStorage.vigia_access`,
  `FlutterSecureStorage.vigia_refresh` **y la clave de cifrado** (`FlutterSecureStorage`) en el
  mismo origen, así que el cifrado no protege contra XSS. El refresh dura 7 días y
  `cerrarSesion` solo borra la copia local, de modo que un refresh robado sigue sirviendo.
- **Corrección:** activar `rest_framework_simplejwt.token_blacklist` con un endpoint de logout
  que el cliente llame. En web, conservar el refresh solo en memoria o en `sessionStorage`, o
  migrar a cookie `HttpOnly; Secure; SameSite=Strict`. Ajustar el comentario "seguro" para que
  no prometa más de lo que hace.

#### m6 · Menor: La sesión no tiene pruebas (restaurar, renovar, cerrar)

- **Ubicación:** `app/test/` (no hay test de `AuthProvider`, `PanelScreen` ni `MapaScreen`).
- **Norma / criterio:** ISO/IEC 29119 (cobertura de los riesgos principales).
- **Evidencia:** los 18 tests cubren el cliente HTTP, la validación del login y `FocosProvider`.
  Queda sin probar la lógica más delicada: `restaurar()` con access vencido (debe renovar),
  refresh vencido (debe quedar anónima y borrar), `accessToken()` ante 401 (debe cerrar sesión),
  `cerrarSesion()` y la guarda `_RequiereSesion`. Tampoco hay test de `cambiarCorte` ni del
  descarte de respuestas viejas (`_consulta`).
- **Corrección:** agregar un `auth_provider_test.dart` con `MockClient` y JWT falsos
  (`test/helpers/jwt_falso.dart` ya existe) para esos 5 casos, y un widget test de
  `/panel` sin sesión que muestre el login.

#### m7 · Menor: Accesibilidad del mapa y del foco de teclado

- **Ubicación:** `app/lib/widgets/mapa_focos.dart:89-101`, `app/lib/widgets/panel_filtros.dart:26,42,49`
  y `app/lib/core/theme/vigia_theme.dart:97-100`.
- **Norma / criterio:** WCAG 2.1: 4.1.2 (nombre, función, valor), 2.1.1 (teclado), 2.4.7 (foco
  visible) y 1.4.11 (contraste no textual).
- **Evidencia:**
  - El árbol semántico tiene un `button` **sin nombre** de 390×780 que cubre el mapa: es el
    `GestureDetector` de la capa de círculos.
  - Los focos solo se pueden abrir con puntero y no hay forma de llegar a un detalle con
    teclado.
  - Al tabular por los chips, el foco se ve como un gris tenue (#E0E0E0 sobre blanco, unos
    1,3:1).
  - Los `ChoiceChip`, que son de selección única, se anuncian como `checkbox`.
- **Corrección:**
  - Poner `ExcludeSemantics` en el `GestureDetector`, porque la etiqueta del mapa ya la da el
    `Semantics` padre.
  - Ofrecer una lista accesible de focos (por ejemplo, "Ver lista" en el panel) que abra el
    mismo `DetalleFoco`.
  - Definir en el tema un `focusColor` o un borde de 2 px `VigiaColors.bosque` para chips y
    botones.
  - Envolver los grupos de chips en `Semantics(inMutuallyExclusiveGroup: true)`.

### 5.3 Observaciones (sin acción obligatoria)

- **O1, riesgo para la demo (internet):** las teselas vienen de `tile.openstreetmap.org`. Sin red
  en el salón, el mapa queda gris aunque los focos carguen. Hay que tener a mano el plan B de
  capturas (A4) y probar la red del aula o un hotspot antes de empezar.
- **O2, riesgo para la demo (datos):** la app arranca en la fecha del último foco, que hoy es
  04/10 13:00. Si Celery se detiene, el mapa sigue mostrando datos pero con fecha vieja. Conviene
  revisar `docker ps` y "Último foco cargado" antes de exponer.
- **O3:** atribución de OSM. La política pide "© OpenStreetMap contributors" y hoy se lee
  "© OpenStreetMap" (`mapa_focos.dart:115-117`).
- **O4:** en móvil (390 px) la cámara inicial no muestra todo el país: Amazonas y Leticia quedan
  fuera por `minZoom: 4` (`mapa_focos.dart:77`). Tampoco hay botones +/−, que Stitch sí tenía.
  Conviene usar `minZoom: 3` o un padding menor.
- **O5, coherencia (criterio 7):** `README.md:90` dice "109 tests" y el vault y el `.tex` (A2)
  dicen 127. Con este PR el backend tiene **129** y la app **18**. A3 y A4 deben usar 129 + 18.
  Además, el M3 de la revisión de A2 quedó desbloqueado: ya se puede repetir `a2-api-jwt-roles`
  contra `:8080`.
- **O6:** `.gitignore` no incluye `.mcp.json`, que la regla del plan de agentes exige, ni
  `.claude/`. En el checkout principal `.claude/worktrees/` aparece como no rastreado, y un
  `git add .` lo subiría.
- **O7, SOLID/SRP:** `colorFuente` vive en `panel_filtros.dart:67` y lo importan `mapa_focos` y
  `detalle_foco`. Pertenece al tema (`VigiaColors`).
- **O8:** en Android el valor por defecto es `http://10.0.2.2:8080/api/` (`app_config.dart:23`)
  y no hay `usesCleartextTraffic`, así que en Android 9+ fallaría. No afecta la demo web.
- **O9:** el texto del login, "Accede para reportar focos y gestionar alertas."
  (`login_screen.dart:231`), y el panel de marca (`login_screen.dart:62-66`) describen funciones
  del alcance que aún no están implementadas. No son funciones fuera del alcance, pero conviene
  que el guion (A4) lo aclare de palabra.
- **O10, Ley 1581:** cuando se habilite el registro, el formulario necesitará la autorización de
  tratamiento de datos y el enlace a la política de privacidad.
- **O11:** `focos/` es público y no tiene throttle, y la app lanza hasta 10 peticiones de 500 en
  paralelo. Para la demo es aceptable. Más adelante: un endpoint agregado o clustering.

## 6. Veredicto

**CAMBIOS REQUERIDOS** (menores en esfuerzo; el PR ya está en `develop`).

La entrega cumple lo esencial de los criterios 8 y 9. El flujo completo funciona contra la base
real en :8080, análisis y tests pasan (18 + 129), respeta el mapa de navegación y el alcance, el
diseño es fiel a Stitch sin inventar funciones y la higiene del repo y de los commits es buena.
Antes de la demo deben ir en una rama `fix/*`:

1. **M1:** que el despliegue no dependa en silencio de un build local, o como mínimo corregir los
   comentarios y el `=404` y verificar que `app/build/web` exista.
2. **m1:** rotular o corregir el desglose por fuente cuando se trunca.

Los hallazgos m2 a m7 van a issues del siguiente incremento. Al cerrar M1 y m1 se hace la
revisión de seguimiento (paso 5 de IEEE 1028).

---

## Ronda 2 (2026-10-04, seguimiento IEEE 1028)

**Materiales revisados:**

- PR #29 (`fix/demo-parcial1` → `develop`, 6 commits, HEAD `18d5c14`) con `gh pr diff 29`.
- Un clon de la rama en el scratchpad. No toqué el worktree de A1 ni el stack de :8080/:8082.
- Los issues #30–#35.

**Pruebas ejecutadas:**

- `flutter analyze` y `flutter test` → sin issues, **22/22**.
- `flutter build web --release` de la rama.
- Imagen de Nginx construida desde la rama en dos contenedores desechables sobre `vigia_default`:
  - **:8097**, sin build.
  - **:8098**, con build.
- E2E con Playwright contra :8098. Al terminar borré los contenedores y la imagen.

### Estado de los hallazgos

| ID | Estado | Verificación |
|---|---|---|
| M1 | **Cerrado** (solución de fondo en #34) | Sin build: `/`, `/panel/x` e `/index.html` dan **503** con la página explicativa, sin ciclo de redirección. `/api/focos/ultimo/` y `/admin/login/` dan 200. **No se crea ningún directorio de root**, porque se monta `./app`, que siempre existe. Con build: `/` y las rutas profundas dan 200 (`index.html`), `main.dart.js` da 200 `application/javascript` y todos los `.wasm` dan `application/wasm`. Los archivos fuente montados no se filtran: `/pubspec.yaml` y `/lib/main.dart` devuelven `index.html`, y `/../`, `/%2e%2e/` y `/..%2f` devuelven 400. Los comentarios de `nginx.conf`, del Dockerfile y de `docker-compose.yml` ya son correctos. |
| m1 | **Cerrado** | En vivo con 31 días: 7 267 = 6 189 FIRMS + 1 078 INPE. Se piden 2 `count` extra (`page_size=1`), solo cuando hay truncado y no hay filtro de fuente. Hay 2 tests nuevos: con truncado el desglose suma el total, y sin truncado no hay peticiones extra. |
| m2 | **Diferido → #30** | El issue es concreto: tiene evidencia, 3 cambios y el test a escribir. |
| m3 | **Cerrado parcialmente; el resto → #35** | En `/`, `/api/`, `/admin/`, la página 503 y `main.dart.js` hay exactamente un valor de cada cabecera: `nosniff`, `DENY`, `frame-ancestors 'none'` y `strict-origin-when-cross-origin`. `Server: nginx` ya no muestra la versión. **Las cabeceras no rompen Flutter web** (0 errores de consola) **ni las teselas** (48/48 respondieron 200 desde `tile.openstreetmap.org`). La CSP completa está en #35, que trae una política inicial y prueba en modo Report-Only. |
| m4 | **Cerrado** | `Gestionar Permisos` aparece dentro de `Gestionar Usuario`, y "¿No tienes cuenta? Registrar cuenta" aparece bajo el login. Los dos llevan "Próximo incremento" y no tienen acción, y un test lo verifica. El árbol coincide con `Vigia-Mapa-Navegacion.md`: 7 bloques y `ProximoIncremento` ×6 (test nuevo del panel). |
| m5 | **Diferido → #31** | Issue concreto. Incluye blacklist, rotación, logout en el backend y almacenamiento en web. |
| m6 | **Diferido → #32** | Issue concreto, con 6 casos enumerados. El PR ya suma un test del panel. |
| m7 | **Diferido → #33** | Issue concreto, con los 4 problemas de WCAG y O4 como opcional. |
| O3 | **Cerrado** | La atribución ahora dice "OpenStreetMap contributors". |
| O5 | **Cerrado parcialmente** | El README pasa a 129 tests de backend. La app ahora tiene **22** tests: A3 y A4 deben usar 129 + 22. |
| O6, O8 | Abiertas, sin issue | `.mcp.json` y `.claude/` siguen fuera del `.gitignore`. No bloquea. |

### Observación nueva

- **N1 · Observación:** `focos_provider.dart`, `cargar()`. `resto` y `conteoServidor` se lanzan
  juntos y se esperan uno detrás del otro. Si una de las dos falla mientras la otra está
  pendiente, el error de la otra queda como *uncaught* en la zona. En web solo aparece un error
  en la consola, y el `catch` muestra igual el mensaje. Se resuelve con
  `await Future.wait([resto, conteoServidor ?? Future.value(null)])`. Puede ir en el issue #32.

### Riesgo para la demo

El PR cambia el montaje de Nginx. Después del merge hay que correr `flutter build web` y luego
`docker compose build nginx && docker compose up -d nginx`, como dice el PR. Antes de exponer hay
que comprobar que `curl -I :8080/` devuelva 200 y que salgan las cabeceras nuevas.

### Veredicto de la ronda 2

**APROBADO para merge.** Los dos hallazgos que había que corregir antes de la demo (M1 y m1)
quedaron cerrados y verificados, al igual que m4 y la parte acordada de m3. Lo demás tiene un
issue concreto (#30–#35) con su norma, sus tareas y la referencia a #15.
