# Revisión final de coherencia integral: Parcial_1 de Vigía (formato IEEE 1028, inspección)

| Campo | Valor |
|---|---|
| Proyecto | Vigía · Proyecto Integrador ING01207 |
| Evento | Parcial_1, lunes 5-oct-2026, 20 min con demo en vivo |
| Tipo de revisión | Inspección (IEEE 1028-2008, cláusula 6) · revisión final de la Fase 4 |
| Criterio de la rúbrica | 7 · Coherencia integral (trazabilidad entre PIN, justificación, objetivos, alcance, metodología y aplicativo) |
| Revisor | A5 (revisor de calidad) |
| Fecha | 2026-10-04, 22:30–23:30 (-05) |
| Rol | Solo reporta; no corrige. Cada hallazgo indica el agente que lo corrige |

## 1. Alcance

Coherencia de todo el conjunto que se va a exponer: deck, notas del orador, guion y banco de
preguntas, anteproyecto, evidencias, app desplegada y tablero Kanban. Se revisan las cifras,
la trazabilidad, el tiempo, el mapa de navegación, las reglas de la docente, las normas del
vault, los riesgos operativos de la demo y la veracidad de las respuestas preparadas. También
se comprueba que siguen cerrados los hallazgos de las revisiones A1, A2 y A3.

## 2. Materiales revisados

| Material | Versión |
|---|---|
| `papeleria/Vigia-Parcial1.pptx` y `.pdf` | 4-oct 19:51; 18 diapositivas renderizadas a 70 ppp (`scratchpad/a5-final/s-*.png`), notas leídas con python-pptx |
| `papeleria/anteproyecto.tex` y `.pdf` | 4-oct 19:51, con la bibliografía (`.bbl`) |
| `Vigia-Guion-Parcial1.md` (vault) | 352 líneas |
| `Vigia-Mapa-Navegacion.md` (vault) | Versión del 30-sep |
| `papeleria/evidencias/` | `trazabilidad.md`, `a1-flutter-test.txt` (19:54, 22 pruebas, `develop` 5069b89), `a2-pytest-backend*` (19:50, 129 pruebas, 99546d5), `a2-api-jwt-roles*`, `a2-conteo-focos-bd*`, `a2-kanban-github*`, capturas `a1-*` |
| Revisiones previas | `A1-revision.md` (rondas 1 y 2), `A2-revision.md` (rondas 1 y 2), `A3-revision.md` (ronda 1) |
| App | `develop` 5069b89 (PR #28 y #29) en `http://127.0.0.1:8080/`; plan B en `:8082`; `https://vigia.foxyyts.qzz.io/` |
| GitHub | `gh issue list` / `gh pr list` de `FoxyYTs/Vigia`; `gh project item-list 2` |
| Normas | `Proyectos/Normas/` (IEEE-1028, ISO-IEC-25010, OWASP-Top-10, WCAG-21) y `APA-Estilo-Citacion.md` |

## 3. Pruebas que ejecutó el revisor

1. **Recorrido de la demo en Chromium headless** (puppeteer-core, 1440 × 900, script
   `scratchpad/shots/a5-final.mjs`; la contraseña se pasó por variable de entorno y no quedó
   escrita en ningún archivo). Capturas en `scratchpad/a5-final/demo/`. Todos los pasos del guion
   existen tal cual:

   | Paso del guion | Resultado en `:8080` |
   |---|---|
   | 1 · Mapa sin sesión, 48 h, "Todas" | Sale por defecto. 377 focos (167 FIRMS + 210 INPE), "Último foco cargado: 04/10/2026 19:10", naranja FIRMS y morado INPE, leyenda de FRP |
   | 2 · 7 días, FIRMS, INPE, vuelta | La API vuelve a consultar (`/api/focos/?…&fuente=…`, 200). Con INPE: 210 = 0 + 210 |
   | 3 · Detalle de un foco | Tarjeta "Foco de calor #2029389" con fuente, satélite, fecha, latitud y longitud, confianza y FRP; se cierra con la X ("Cerrar detalle") |
   | 4 · Ingresar con los campos vacíos | Aparecen "Escribe tu nombre de usuario." y "Escribe tu contraseña.", sin llamar a la API |
   | 4b · Registro | "¿No tienes cuenta? Registrar cuenta" con el rótulo **Próximo incremento**, sin acción |
   | 5 · Contraseña incorrecta | `POST /api/auth/token/` responde 401 y la app muestra "Usuario o contraseña incorrectos."; el campo de contraseña se vacía |
   | 6 · Credenciales válidas | 200 en `token/` y en `yo/`. Panel "Hola, demo_vigia · ciudadano". Gestionar Usuario muestra usuario, correo y rol; **Gestionar Permisos** está dentro, con "Próximo incremento"; los otros 5 bloques también llevan "Próximo incremento" |
   | 7 · Cerrar sesión | Vuelve a `/` con "Iniciar sesión" |

2. **Stack** (`docker compose ps`): `db`, `redis`, `backend`, `nginx`, `celery-worker`,
   `celery-beat` y `cloudflared` en `Up`; `vigia-nginx-a1` y `vigia-backend-a1` también arriba.
   Responden 200 `:8080/`, `:8082/`, `https://vigia.foxyyts.qzz.io/` y `/api/focos/ultimo/`. El
   dominio público sirve el build con PR #29 y las cabeceras `nosniff`, `DENY` y
   `frame-ancestors 'none'`.
3. **Build:** `grep -c "Gestionar Permisos" app/build/web/main.dart.js` da 1 en `:8080` y **0 en
   el plan B (`:8082`)**, que sirve el worktree `feature/app-login-mapa` edfd4a4, anterior al
   PR #29.
4. **Celery:** `sincronizar-focos-satelitales` tiene `total_run_count = 3` y su última corrida
   fue el 4-oct a las 21:00 (-05). Los logs del worker muestran corridas a las 15:00, 18:00 y
   21:00, así que la cadencia de 3 h queda comprobada en vivo. Hay 870.533 focos en total
   (869.440 de FIRMS y 1.093 de INPE).
5. **Satélites por fuente (BD):** el histórico anterior al 20-sep es 100 % `N20`. El NRT de
   FIRMS trae `N20`, `N` (Suomi NPP), `Aqua` y `Terra`; **no trae NOAA-21**. El de INPE trae
   NOAA-20, NOAA-21, NPP-375, AQUA, TERRA y GOES-19.
6. **Backend tras la corrida de pytest:** `git diff 99546d5 5069b89 -- backend` está vacío; solo
   cambian `nginx/`. Las 129 pruebas siguen siendo válidas para `develop`.
7. **Kanban** (`gh project item-list 2`): el tablero es público. Backlog 8 (#14, #16, #17, #19–#22,
   #27), Por hacer 2 (#8, #11), En curso 3 (#12, #15, #18), En revisión 1 (#7), Hecho 9.
   Suman 23 y coinciden con la diapositiva 14 y la Tabla 1.
8. **Tiempo:** las etiquetas `[~N s]` suman 625 s. A 140 palabras por minuto, ninguna diapositiva
   pasa de su etiqueta (la 4 queda en 35 s con la lectura de la pregunta, frente a 40 s
   declarados).

## 4. Conformidades verificadas

### 4.1 Cifras (punto 1)

| Cifra | Deck | Notas | Guion | `.tex` | Trazabilidad | Evidencia | App/BD |
|---|---|---|---|---|---|---|---|
| 129 pruebas de backend | D11, D14 | D14 | P19 | §Cronograma | OE4 | `a2-pytest-backend-resumen.txt`: 129 passed | — |
| 98 % de cobertura | D14 | D14 | P19 | §Cronograma | OE4 | TOTAL 98 % | — |
| 22 pruebas de Flutter | D11, D14 | D14 | P19 | §Cronograma | OE4, I5 | `a1-flutter-test.txt`: +22 All tests passed | — |
| Más de 870.000 focos | D11 y D14: 870.280 | D14: "más de 870.000" | paso 2: "más de 870.000" | — | I1 | `a2-conteo`: 870.280 | 870.533 en vivo (ver O1) |
| FIRMS desde 2018, INPE desde sep-2026 | D14 | — | P15 | — | I1, I1b | 2018-04-01 / 2026-09-22 | Igual |
| Sincronización cada 3 h | D14 | D14 | paso 1, P16 | — (solo "periódicamente") | — | Texto de `a2-conteo` | 15:00, 18:00 y 21:00 |
| 9 de 23 tareas, 2 vencidas (D4, I1c) | D12, D15 | D12 | P11, P22 | Tabla 1 y párrafo | OE1–OE4 | Kanban | Tablero 8/2/3/1/9 |
| OE2 3 de 5 · OE3 3 de 9, 2 en curso | D7, D8, D11 | Igual | — | Párrafo | Igual | — | Igual |

Todas las cifras coinciden. La única desactualización es la de la evidencia en vivo (O1).

### 4.2 Reglas de la docente (punto 5)

- **Plantilla institucional:** portada, fondos, escudo, sello y cierre institucionales en las
  18 diapositivas (A3 O1, sin cambios).
- **Un solo infinitivo por objetivo:** Desarrollar · Analizar · Diseñar · Implementar · Verificar.
  Los objetivos son textuales e idénticos en el `.tex` y en las diapositivas 6–8. La pregunta
  ("diseñarse e implementarse") no es un objetivo.
- **Poco texto:** el detalle está en las notas. El único párrafo largo es el objetivo general,
  que es textual y está marcado con QUÉ, CÓMO, PARA QUÉ y DÓNDE.
- **Estilo no formulaico:** el deck, las notas y el banco usan frases directas, en primera
  persona, sin muletillas. La única repetición es "Por qué incremental" en las diapositivas 5
  y 11 (O5).

### 4.3 Mapa de navegación (punto 4)

`.tex` (forest), diapositiva 10, vault (mermaid) y app tienen el mismo árbol: Vigía → {Iniciar
Sesión/Registrar Sesión, Mapa Interactivo}. Del login cuelgan 6 bloques Gestionar (Usuario,
Reportar Focos de Incendios, Estadísticas, Históricos, Informes y Bot de Telegram), y
Gestionar Permisos cuelga de Gestionar Usuario. En la app, el mapa es la única pantalla
anónima, el login muestra el registro como próximo incremento y el panel tiene los 7 bloques
con Permisos dentro de Usuario. Sin diferencias de estructura. Hay un detalle de redacción en
el `.tex` (m6).

### 4.4 Hallazgos de revisiones anteriores (siguen cerrados)

| Revisión | Hallazgo | Estado hoy |
|---|---|---|
| A1 | M1 (Nginx sin build) | Cerrado: `:8080` responde 200 con build; la 503 explicativa no se pudo probar sin borrar el build y no se tocó |
| A1 | m1 (desglose por fuente) | Cerrado en `:8080` (PR #29 desplegado). **Sigue abierto en `:8082`** (plan B), ver m3 |
| A1 | m4 (Permisos y Registro) | Cerrado en `:8080` y en el dominio público. Falta en `:8082` y en las capturas del plan C (m3, m4) |
| A1 | m2, m5, m6, m7, m3 (resto) | Diferidos a los issues #30–#35, todos abiertos |
| A2 | M1, M2, m1–m8 | Siguen cerrados |
| A2 | M3 (API detrás de Nginx, ingesta) | Cerrado: evidencia con `curl` real contra `:8080`, Celery corriendo |
| A2 | N1 (WIP) | Cerrado: el `.tex` y la leyenda del Kanban excluyen V2 del límite |
| A2 | N2 (tablero privado) | Cerrado: el proyecto #2 es público (`public: true`). Quedan textos que todavía dicen "privado" (m5) |
| A2 | N4 (Celery sin correr) | Cerrado en vivo (3 corridas). La evidencia guardada sigue mostrando 0 (O3) |
| A3 | M1 (tiempo) | Cerrado: 625 s y etiquetas realistas |
| A3 | M2 (129 pruebas) | Cerrado |
| A3 | m1, m2, m5, m6, m7, O2, O3, O4 | Cerrados |
| A3 | m3 (notas frente a la app) | Diapositiva 10 cerrada. **Diapositiva 13 sigue abierta** (m1) |
| A3 | m4 (letra pequeña) | Aceptado: mínimo de 18–20 pt en una diapositiva de 20 in (unos 12–13 pt en 13,33 in) |

### 4.5 Normas (punto 6), en lo que se va a mostrar

- **IEEE 1028:** este informe sigue la estructura de inspección: alcance, materiales, pruebas,
  conformidades, hallazgos clasificados y veredicto.
- **ISO/IEC 25010:** idoneidad funcional (los 8 pasos funcionan), usabilidad (validaciones en el
  cliente, mensajes en español, "Próximo incremento" en lugar de botones muertos), seguridad
  (401, 403 y un error genérico en el login) y fiabilidad (plan B y plan C). La mantenibilidad
  está respaldada por 129 + 22 pruebas.
- **OWASP Top 10:** A07 (mensaje genérico, límite de 60/h en el login, con la evasión conocida
  en #30), A05 (cabeceras `nosniff`, `DENY`, `frame-ancestors` y `Server` sin versión) y A02/A07
  sobre los tokens en `localStorage` (#31). La P21 del banco lo reconoce sin exagerar.
- **WCAG 2.1:** el botón del ojo tiene la etiqueta "Mostrar contraseña", el mapa tiene una
  descripción accesible ("Mapa de Colombia con 377 focos…") y el texto de las diapositivas
  contrasta bien. Pendiente: el rótulo "Próximo incremento" es gris de 11 px (#33, O8).
- **APA 7:** citas con autor corporativo completo y abreviatura entre corchetes, en orden
  alfabético (diapositiva 2). Las letras a/b son las mismas que en el `.tex`, y la lista de
  referencias de las diapositivas 17–18 es igual a la del anteproyecto. Hay una desviación menor
  de formato (O2).

## 5. Hallazgos

No hay hallazgos **Mayores**.

### m1 · Menor · Deck, notas de la diapositiva 13 · Rúbrica 7 y 11 · Corrige **A3**

- **Evidencia:** confirmado. La nota dice `[~20 s, luego DEMO de ~6 min]`, incluye "(2) Vista
  móvil." y no menciona el plan B en `:8082`. El guion dura 5:00 y deja fuera la vista móvil
  (§2, "Qué digo de palabra"). Si José sigue la nota, gasta más de un minuto cambiando el tamaño
  de la ventana y el total pasa de 15:25 a unos 16:30.
- **Corrección:** reemplazar la nota completa por este texto:

  > [~20 s, luego DEMO de ~5 min]
  > Esto es lo que ya se puede usar, dentro del objetivo 3: el mapa con los focos reales sin
  > necesidad de cuenta, los filtros y el detalle de cada foco, el inicio de sesión y el panel
  > del usuario. Vamos a verlo.
  > GUION DE LA DEMO (detalle en Vigia-Guion-Parcial1.md):
  > (1) Mapa sin sesión, 48 h y fuente Todas → 7 días, FIRMS, INPE y de vuelta → clic en un foco
  > grande → detalle (fuente, satélite, fecha, FRP).
  > (2) Ingresar con los campos vacíos → validaciones; debajo, «Registrar cuenta» como próximo
  > incremento; contraseña equivocada → «Usuario o contraseña incorrectos.»
  > (3) Ingresar bien → panel: Gestionar Usuario con perfil y rol reales; Gestionar Permisos
  > (dentro de Usuario) y los otros cinco bloques, como próximo incremento. Permisos llega con
  > el panel de administración, I6.
  > (4) Cerrar sesión → vuelve al mapa público.
  > La vista móvil no se muestra en vivo; si la piden, a1-mapa-movil.png.
  > PLAN B: http://127.0.0.1:8082/ (no tiene Permisos ni Registro: decirlos de palabra).
  > PLAN C: capturas a1-* en papeleria/evidencias.

### m2 · Menor · Guion §2 y §4 · Rúbrica 11 (tiempo) · Corrige **A4**

- **Evidencia:** la columna Tiempo de la tabla de la demo suma 15 + 60 + 45 + 40 + 30 + 15 + 30
  + 60 + 20 = **315 s (5:15)**, no 5:00. Con el Kanban son 5:45, no 5:30. Además, el guion dice
  "unos 6 de demo" en la introducción y "(~6 min)" en el título de §2, lo que contradice su
  propia tabla de tiempos (5:00).
- **Corrección** (la mínima, que no cambia la tabla de §4):
  - Paso 1: cambiar `1:00` por `0:45`. El texto que se dice tiene unas 75 palabras, que caben
    en 35 s.
  - Introducción: "20 minutos en total, con unos 5 de demo en vivo".
  - Título de §2: "## 2. Guion de la demo (~5 min)".
  - Con eso siguen siendo válidos "Total: unos 5:00 sin el Kanban y 5:30 con él", 15:25 y el
    margen de 4:35.
  - Quitar de §4 la frase "La nota de la diapositiva 13 todavía dice 'DEMO de ~6 min'…" cuando
    A3 cierre m1.

### m3 · Menor · Guion §1, §2 y P19 · Coherencia con la app desplegada y riesgo de la demo · Corrige **A4**

- **Evidencia:** el PR #29 ya está desplegado en `:8080` y en el dominio público (`grep` da 1;
  recorrido del §3). El guion sigue escrito como si no lo estuviera:
  - El recuadro "De dónde sale esto" dice que el recorrido se hizo antes del PR #29.
  - El checklist dice "El 4-oct a las 19:45 daba 0".
  - Los pasos 4b y 6 ofrecen las dos variantes como si fuera incierto cuál aplica.
  - La nota de P19 dice "`a1-flutter-test.txt` todavía muestra la corrida de 18", y el archivo
    ya muestra 22 en `develop` 5069b89.
  - El Pendiente "regenerar `a1-flutter-test.txt`" ya está hecho.
  - **Riesgo real:** la tabla "Si algo falla" dice que en el plan B "repito los mismos pasos",
    pero `:8082` no tiene el PR #29: no muestra Registrar cuenta ni Gestionar Permisos, y conserva
    el defecto A1-m1 del desglose. Las capturas del plan C tampoco los muestran (m4).
- **Corrección:**
  - Recuadro: cambiar la frase por "El PR #29 quedó mergeado y desplegado el 4-oct a las 19:54
    (`develop` 5069b89); A5 repitió el recorrido completo a las 23:00 y todos los pasos existen
    tal cual."
  - Checklist del PR #29: "Tiene que dar 1 (el 4-oct a las 23:00 daba 1). Si da 0, alguien
    recompiló sin el PR: usar la variante *sin PR #29*."
  - Pasos 4b y 6: dejar como texto principal la variante con PR #29 y renombrar la otra a
    "**En el plan B (8082) o C (capturas):**", con el mismo texto que dice de palabra.
  - Fila "La página no carga…": "Paso a `http://127.0.0.1:8082/` y repito los pasos 1–7; ahí
    Registrar cuenta y Gestionar Permisos no aparecen, así que los digo de palabra (variante del
    plan B). No elijo 31 días."
  - P19: borrar la nota "Para José" o reemplazarla por "`a1-flutter-test.txt` (19:54, `develop`
    5069b89) ya muestra las 22. Huecos: `cargar_historico_firms.py` sin pruebas."
  - Pendiente: marcar como hecho el ítem de `a1-flutter-test.txt`.

### m4 · Menor · `evidencias/a1-login-validaciones.png`, `a1-login-error.png`, `a1-panel-sesion.png` · Plan C y rúbrica 10 · Corrige **A2**

- **Evidencia:** las capturas son del 4-oct a las 14:15, antes del PR #29. `a1-panel-sesion.png`
  no tiene Gestionar Permisos y las capturas del login no tienen "Registrar cuenta". Son el
  plan C del guion y lo que respalda la nota de la diapositiva 10 ("En la demo verán el panel
  con estos bloques"). Si se usa el plan C, la docente ve un árbol al que le faltan dos nodos.
- **Corrección:** volver a tomar las tres capturas en `http://127.0.0.1:8080/` a 1440 × 900 con
  `demo_vigia`. De referencia sirven `scratchpad/a5-final/demo/04-validaciones.png`,
  `05-error.png` y `06-panel.png`, que salieron de ese mismo recorrido. Si no hay tiempo, basta
  con que A4 aplique m3 (decirlo de palabra en el plan C).

### m5 · Menor · `evidencias/trazabilidad.md` y `a2-kanban-github.html/.png` · Rúbrica 7 y 10 · Corrige **A2**

- **Evidencia:** hay tres afirmaciones que ya no son ciertas:
  - En `trazabilidad.md`, fila I5: "`a1-flutter-test.txt` (22 pruebas de Flutter, **PR #29
    pendiente de merge**)". El PR #29 se mergeó el 4-oct a las 19:52 (-05).
  - En `trazabilidad.md`, fila `a2-kanban-github`: "(no es captura: **el tablero es privado**)".
  - En el subtítulo de `a2-kanban-github.html/.png`: "no es una captura de la página: el
    tablero es privado".

  El tablero ya es público. La diapositiva 14 dice "Reconstrucción…" y su nota dice "Es
  público", lo cual es correcto.
- **Corrección:**
  - Fila I5: "… PR #28 y #29 (mergeados 4 oct) · `a1-flutter-test.txt` (22 pruebas, `develop`
    5069b89)".
  - Fila Kanban: "Reconstrucción del tablero a partir de la API, tomada a las 14:12 cuando el
    tablero todavía era privado; hoy es público en github.com/users/FoxyYTs/projects/2. Las
    columnas coinciden con el tablero real al 4-oct 23:00 (8/2/3/1/9)".
  - En el `.html/.png`, cambiar "el tablero es privado" por "el tablero era privado cuando se
    tomaron los datos".

### m6 · Menor · `anteproyecto.tex` §Mapa de Navegación, párrafo previo a la Figura 1 · Rúbrica 7 · Corrige **A2**

- **Evidencia:** el texto dice que la Figura 1 "ilustra las pantallas y flujos disponibles para
  los distintos niveles de usuario, **así como los tres canales del bot de Telegram**". La
  figura no dibuja los canales: hay un solo nodo, "Gestionar Bot de Telegram". El vault dice que
  los canales "se explican en prosa, en el texto que presenta la Figura 1, y no se dibujan como
  nodos". Si la docente compara el texto con la figura (o con la diapositiva 10), encuentra una
  contradicción.
- **Corrección:** reemplazar el párrafo por: "La Figura~\ref{fig:mapa-navegacion} presenta el
  mapa de navegación de la plataforma: el Mapa Interactivo es de acceso anónimo y todas las
  funciones que requieren cuenta cuelgan de Iniciar Sesión como bloques Gestionar. Los tres
  canales del bot de Telegram (público de alertas, privado para administradores e interno de
  monitoreo) no son pantallas, por lo que se describen en el Alcance y no se dibujan como
  nodos." Recompilar el PDF.

### m7 · Menor · Guion P15 (recuadro) frente a la leyenda de la app · Rúbrica 12 (dominio) · Corrige **A4** (la leyenda, José después del parcial)

- **Evidencia:** el recuadro de P15 dice que el NRT viene de "NOAA-20, Suomi NPP y MODIS en
  FIRMS, y NOAA-21 en el INPE". La leyenda de la app, que se ve en pantalla durante toda la demo
  y en la captura de la diapositiva 13, dice "NASA FIRMS · VIIRS (NOAA-20, **NOAA-21**, Suomi
  NPP)". En la BD, FIRMS no tiene ningún foco de NOAA-21, pero sí de Aqua y Terra (MODIS). El
  INPE trae NOAA-20, NOAA-21, NPP, MODIS y GOES-19. Si la docente lee la leyenda y José dice lo
  del recuadro, se contradicen delante de ella.
- **Corrección:**
  - Recuadro de P15: "La serie histórica, de 2018 a 2026, es de un solo sensor, VIIRS NOAA-20
    en su versión científica, y es la que alimenta el modelo. El mapa en tiempo casi real usa
    datos NRT de varios satélites: en FIRMS, VIIRS NOAA-20 y Suomi NPP más MODIS (Aqua y
    Terra); en el INPE, también NOAA-21 y el geoestacionario GOES-19. Cada foco dice su
    satélite en el detalle."
  - Si preguntan por la leyenda: "La leyenda está simplificada; el satélite exacto está en el
    detalle de cada foco".
  - No recompilar la app esta noche. Abrir un issue para corregir la leyenda a "VIIRS (NOAA-20,
    Suomi NPP) y MODIS".

### m8 · Menor · Guion §1 (checklist) · Riesgos operativos · Corrige **A4**

- **Evidencia:** el checklist cubre el stack, el túnel, Celery, el hotspot y los planes B y C.
  Le faltan tres riesgos que dejan sin demo o la cortan:
  1. **En qué equipo se proyecta.** La demo y el plan B solo existen en `127.0.0.1` del
     portátil. La nota de la diapositiva 1 y la respuesta sobre la fuente hablan del "PC del
     aula". Si el deck se proyecta desde el PC del aula, `127.0.0.1` no sirve allí.
  2. **Energía y suspensión.** Si el portátil se suspende, se caen Docker y el túnel.
  3. **Límite de 60 intentos de login por hora.** Si José ensaya el login muchas veces antes de
     clase, puede recibir el 429 en vivo. El contador vive en la memoria del proceso.
- **Corrección:** añadir al checklist:
  - [ ] **Se proyecta desde el portátil** (HDMI o adaptador probado). Si obligan a usar el PC
    del aula: deck en `.pdf` desde una USB y demo en `https://vigia.foxyyts.qzz.io/`, que sirve
    el mismo build con el PR #29 (comprobado el 4-oct). En ese caso no hay plan B: se pasa
    directo al plan C.
  - [ ] Cargador conectado y suspensión desactivada mientras dure la clase.
  - [ ] Si ensayé el login más de unas 30 veces en la última hora:
    `docker compose restart backend` antes de salir (no en vivo).

## 6. Observaciones (sin acción obligatoria)

- **O1 · D11 y D14 (A3).** "870.280" es la cifra del 4-oct a las 14:11; hoy hay 870.533 y
  mañana habrá más. Las notas y el guion dicen "más de 870.000", así que no hay contradicción.
  Si alguien pregunta, decir "al 4 de octubre". Opcional: añadir "(al 4 oct)" a la etiqueta de
  la diapositiva 14.
- **O2 · APA 7, `.bib`, `.tex` y D17–18 (A2/A3, después del parcial).** Las noticias en línea
  llevan "(2026a, septiembre)" sin día. La nota del vault pide `(Año, Mes Día)`, por ejemplo
  "(2026a, 19 de septiembre)". Además, el deck conserva "Noticentro Colombia, 2026a" aunque su
  propia lista no tiene 2026b. Eso es coherente con el `.tex`, pero no es la forma pura de APA.
- **O3 · `a2-conteo-focos-bd.txt` (A2).** La evidencia guardada muestra `total_run_count = 0`.
  En vivo ya hay 3 corridas, a las 15:00, 18:00 y 21:00. Si se quiere respaldo escrito de "cada
  3 h", repetir la última consulta y agregarla al archivo.
- **O4 · D13 (A3).** La píldora del mapa dice "I1 · I5" y omite I1b (INPE), aunque el mapa
  muestra focos del INPE. Mejor sería "I1 · I1b · I5".
- **O5 · D5 y D11.** "Por qué incremental" aparece dos veces. Aprovecharlo para ahorrar tiempo:
  en la 11 no repetirlo de palabra.
- **O6 · Vault.** `Vigia.md` todavía marca DEF-I010 (plantilla) como **Pendiente**, y ya está
  resuelto en el deck. Actualizar cuando José haga commit del vault.
- **O7 · GitHub.** Los issues #30–#35 (deuda técnica de la revisión A1) no están en el tablero
  ni en las 23 tareas del cronograma. Es coherente, porque son mejoras dentro de I5 y V2. Si
  preguntan: "son hallazgos de revisión, se resuelven dentro de I5 y V2".
- **O8 · WCAG 2.1 (app, #33).** El rótulo "Próximo incremento" es texto gris de 11 px sobre
  gris claro. Se lee bien en un monitor, pero puede quedar justo de contraste en el proyector.
  Ya está cubierto por #33.

## 7. Matriz de trazabilidad verificada

| PIN / barrera | Pregunta | Objetivo | Alcance (abarca) | Fase · tareas | Issue · estado 4-oct | Evidencia | Demo / app |
|---|---|---|---|---|---|---|---|
| Datos repartidos, sin avisos (acceso, integración) | "integre datos satelitales…" | OG: "mediante la integración…" · OE1 (fuentes) | FIRMS, INPE, IDEAM, UNGRD e histórico | Análisis A1–A3 · Implementación I1, I1b, I1c | #1–#3, #9, #10 Hecho · #11 Vencido | `a2-conteo` (870.280), credenciales en el vault, Kanban | Pasos 1–3: mapa con FIRMS e INPE, filtro por fuente, detalle |
| Histórico sin usar | "…datos históricos… modelo de aprendizaje automático… zonas de incendio recurrente" | OG: "predicción de zonas…" · OE2 (modelo) · OE3 (visualización) | Mapa de zonas recurrentes | D4, D5 · I2 | #7 En revisión (vencido) · #8 Por hacer · #12 En curso | `Vigia-Modelo-Recurrencia.md` (prototipo), modelos de `prediccion` cubiertos por pytest | No se muestra; D15 y P18 lo explican |
| Tiempo (3–4 h de retraso) | "alertas tempranas… oportunos" | OG: "notificación oportuna" · OE3 (recepción de alertas, reporte de focos) | 4 disparadores de alerta, foto en vivo · No abarca: primeros minutos | I4, I5b | #14, #27 Backlog | Modelos y API de lectura de alertas cubiertos por pytest | Paso 6: "Gestionar Reportar Focos" como próximo incremento |
| Institucional (monitoreo manual) | "sistema que integre…" | OG · OE3 | Celery Beat, ingesta automática | I1, I1b | Hecho | Celery cada 3 h (en vivo: 3 corridas) | Paso 1: "Último foco cargado" |
| Sin reportes para decidir | "reportes accesibles" | OG: "generación de reportes" · OE2 (módulo de reportes) · OE3 | Panel con CSV, Excel y PDF; Telegram | D5 · I6 · I4 | #8, #16, #14 | — | Paso 6: Informes, Estadísticas y Bot como próximo incremento |
| Acceso para ciudadanos y entidades | "entidades públicas y ciudadanos" | OG · OE2 (roles) · OE3 | Anónimo, ciudadano y administrador | D1–D3 · I3 · I5 | #4–#6, #13 Hecho · #15 En curso | `a2-api-jwt-roles` (401, 200, 403, 400), Figura 1 | Pasos 1, 4–7: mapa anónimo, login con validaciones, 401, panel con rol, Permisos y Registro como próximo incremento |
| Calidad | — | OE4 | — | V1–V3 | #18 En curso · #17, #19 Backlog | 129 pruebas pytest (98 %) y 22 de Flutter | P19 (se pueden correr en vivo) |
| Gestión | — | Metodología: incremental con prototipos, Kanban y GitFlow | — | Tabla 1, Gantt | Tablero público 8/2/3/1/9 = 23 | Kanban y Gantt | Paso 8 (opcional): tablero real |

No hay saltos. Cada barrera llega a una parte de la pregunta, al objetivo general, a al menos
un objetivo específico, a una fase con issue y a una evidencia o a un paso de la demo. Lo que
la demo no muestra (modelo, alertas, reportes) está declarado como pendiente con fecha en la
Tabla 1, en la diapositiva 15 y en la P22, y se muestra en el panel como "Próximo incremento".

## 8. Veredicto

**LISTO PARA EXPONER.**

No hay hallazgos Mayores. Las cifras, los objetivos, el mapa de navegación y la demo coinciden
en el deck, el `.tex`, las evidencias, el tablero y la app desplegada, y los 8 pasos del guion
existen tal cual en `:8080`. Los ocho Menores no afectan lo que ve la docente en el camino
normal. Afectan las notas y el guion de José (m1, m2, m3, m7, m8), el plan B/C (m3, m4) y dos
textos de respaldo (m5, m6). Se recomienda cerrarlos antes del ensayo, en este orden: m3, m8,
m1 y m2 (A4/A3, unos 20 min), luego m7 y por último m4–m6 (A2).
