# Revisión A2 — Cronograma y evidencias (formato IEEE 1028, inspección)

| Campo | Valor |
|---|---|
| Proyecto | Vigía — Parcial_1 de Proyecto Integrador (ING01207), 5-oct-2026 |
| Artefacto | Entrega de A2: cronograma del `anteproyecto.tex`, Gantt y evidencias |
| Autor | A2 |
| Revisor / registrador | A5 (revisor de calidad) |
| Fecha | 2026-10-04 |
| Tipo de revisión | Inspección (IEEE 1028): preparación individual y hallazgos; el revisor no corrige |

## 1. Alcance

Revisar que la entrega de A2 cumpla la rúbrica del Parcial_1 en los criterios 6 (diseño
metodológico y avance del cronograma), 7 (coherencia integral) y 10 (evidencias concretas), que
sea veraz frente al repositorio y a GitHub, y que respete las normas del vault: ISO/IEC 12207,
ISO/IEC 29119, Kanban, OWASP Top 10, Ley 1581, APA 7 y las reglas de la docente (DEF-I001,
DEF-I007, DEF-I008).

## 2. Materiales revisados

- `papeleria/anteproyecto.tex` frente a `anteproyecto.tex.bak-2026-10-04` (diff completo).
- `papeleria/anteproyecto.pdf` (19 páginas): páginas 13–16 renderizadas y revisadas a ojo.
- `papeleria/gantt-cronograma.png` (3800×2500) y `papeleria/cronograma-clickup.csv`.
- `papeleria/evidencias/`: `a2-pytest-backend(-resumen).{png,txt}`,
  `a2-api-jwt-roles(-resumen).{png,txt}`, `a2-conteo-focos-bd.{png,txt}`,
  `a2-kanban-github.{png,html,json}` y `trazabilidad.md`.
- Contraste: `gh issue list` / `gh pr list` de `FoxyYTs/Vigia`, repo `~/Proyectos/Vigia`
  (rama `develop` 5f095f2), `docker ps` / `docker images`, vault (`Vigia.md`,
  `Vigia-Modelo-Recurrencia.md`, `Vigia-Presentacion-Parcial1.md`,
  `Vigia-Plan-Agentes-Parcial1.md`).

## 3. Verificaciones que pasan

- El diff toca solo la subsección *Cronograma* (líneas 463–544 del `.tex`). No hay cambios fuera.
- Las fechas planeadas de la Tabla 1 coinciden una a una con `cronograma-clickup.csv`.
- Los estados de los 23 issues (#1–#22 y #27) coinciden con la columna *Issue*/*Estado*,
  salvo lo del hallazgo M2. El conteo "9 de las 23 tareas" es correcto.
- Las cifras de focos (867 013 FIRMS, 883 INPE, total 867 896, rango 2018-04-01 a 2026-09-24)
  coinciden entre `.txt`, `.png` y `trazabilidad.md`. Las 127 pruebas (127 passed, cobertura
  98 %) son consistentes entre el resumen y la salida `-v`.
- Los 4 objetivos específicos del `.tex` (Analizar, Diseñar, Implementar, Verificar; un solo
  infinitivo cada uno) mapean 1:1 con las filas de `trazabilidad.md`.
- El párrafo nuevo está en prosa, sin viñetas, con datos concretos y sin giros formulaicos
  (DEF-I001 respetado).
- OWASP / Ley 1581: los tokens solo muestran la cabecera estándar `eyJhbGciO` y 6 caracteres
  finales, la contraseña está enmascarada, el correo es ficticio (`demo@vigia.local`) y no hay
  datos personales. No se encontraron claves de API en ninguna evidencia.
- I5b (#27) creada el 30-sep-2026 (18:10, -05), como dice el texto.

## 4. Hallazgos

### M1 · Mayor — La metodología dice que el cronograma "se lleva en ClickUp", y no es cierto

- **Ubicación:** `anteproyecto.tex` líneas 415–416 (*Metodología de Desarrollo*: "El cronograma
  se lleva en ClickUp."); pie de `gantt-cronograma.png` ("Fuente: cronograma-clickup.csv").
- **Criterio / norma:** rúbrica 7 (coherencia) y regla de veracidad del plan; ISO/IEC 12207
  (proceso de gestión del proyecto: el registro del plan debe ser el que se usa).
- **Evidencia:** el plan de agentes (línea 121) registra "José no usa ClickUp". El CSV sigue
  con I1b e I3 en `to do`. La subsección *Cronograma* ahora dice, con razón, que el estado sale
  de los issues y del tablero Kanban. Si la docente pide ver el ClickUp, no existe o está
  desactualizado.
- **Corrección sugerida:** cambiar la frase por "El cronograma se planificó en una hoja de
  tareas con fechas (exportable a herramientas de Gantt) y su seguimiento se hace con los
  *issues* del tablero de GitHub Projects." En el pie del Gantt, cambiar a "Fuente: plan base
  del proyecto (fechas planeadas) e *issues* de github.com/FoxyYTs/Vigia (estado)". Opcional:
  renombrar el CSV a `cronograma-base.csv`. Hay que tocar *Metodología*, fuera del alcance
  original de A2, así que José tiene que autorizarlo.

### M2 · Mayor — I5 figura "En curso" en el `.tex` y en el Gantt, pero está en Backlog en el tablero

- **Ubicación:** Tabla 1, fila I5 ("En curso desde el 4 oct (adelantado)"); párrafo posterior
  ("la aplicación Flutter (I5) comenzó el 4 de octubre"); Gantt fila I5; `trazabilidad.md`
  fila I5; `a2-kanban-github.png` (#15 en *Backlog*, *En curso (1)* solo con #12).
- **Criterio / norma:** rúbrica 10 y 7 (la evidencia contradice el texto que dice que "el
  estado sale de los issues y del tablero Kanban"); Kanban (la tarjeta tiene que estar en la
  columna que corresponde al trabajo real).
- **Corrección sugerida:** mover #15 a *En curso* en GitHub Projects #2. Eso deja el WIP en
  2/2, dentro del límite declarado. Después, regenerar `a2-kanban-github.{png,json,html}`. Ya
  que se toca el tablero, asignar también un Status a #27 (ver m6).

### M3 · Mayor — Riesgo de demo: el stack en ejecución no sirve la API y la ingesta está detenida

- **Ubicación:** encabezado de `a2-api-jwt-roles.txt` (nota sobre Nginx y la imagen del 9-sep);
  `a2-conteo-focos-bd.txt` (último foco 2026-09-24).
- **Criterio / norma:** rúbrica 10 (demostración en vivo); ISO/IEC 12207 (proceso de
  transición/despliegue); coherencia con *Fuentes y Técnicas de Recolección*, donde dice que la
  ingesta se ejecuta "periódicamente mediante Celery Beat".
- **Evidencia:** `docker images` muestra `vigia-backend`, `vigia-celery-worker`,
  `vigia-celery-beat` y `vigia-nginx` construidas el 2026-09-09, antes de la API (PR #24/#25 del
  23-sep). Los contenedores de Celery no están corriendo. La evidencia de la API se obtuvo en
  un gunicorn temporal en el puerto 8001, no en el stack real (Nginx :8080). La corrección de
  Nginx (`268be6d fix(nginx): reenviar la ruta completa /api/`) está solo en
  `feature/app-login-mapa`, no en `develop`. Con los datos parados en el 24-sep, en la demo el
  mapa "en tiempo casi real" mostraría focos de hace 10 días.
- **Corrección sugerida (antes de la demo):** mergear (o aplicar en `develop`) el fix de Nginx;
  ejecutar `docker compose build backend celery-worker celery-beat nginx && docker compose up -d`;
  lanzar una sincronización manual de FIRMS e INPE y dejar Celery Beat encendido; repetir el
  `curl` de la API contra `http://127.0.0.1:8080/api/` y la consulta de conteo, y reemplazar
  las evidencias. Plan B: tener abiertas las capturas por si la demo falla.

### m1 · Menor — Conteo errado de tareas de implementación en la trazabilidad

- **Ubicación:** `trazabilidad.md`, fila del objetivo 3: "Parcial: 3 de 8 tareas cerradas".
- **Criterio:** veracidad / rúbrica 6. La fase tiene 9 filas (I1, I1b, I1c, I2, I3, I4, I5,
  I5b, I6), igual que en el conteo de 23 del `.tex`.
- **Corrección:** "Parcial: 3 de 9 tareas cerradas, 2 en curso".

### m2 · Menor — Fechas de cierre en UTC mezcladas con hora local

- **Ubicación:** Tabla 1 fila I3 ("Hecho (24 sep, adelantado)"); párrafo ("se cerró el 24 de
  septiembre"); etiqueta del Gantt I3; `trazabilidad.md` ("#13 (cerrado 24 sep)");
  `a2-kanban-github.png` (#13 "cerrado 2026-09-24"; PR #24–#26 "merged 2026-09-24").
- **Evidencia:** `closedAt` de #13 = 2026-09-24T00:55Z = **23-sep 19:55 (-05)**. El PR #26 se
  mergeó el 23-sep a las 21:03 (-05). En cambio, I1b se reporta en hora local (23 sep), así que
  el criterio es inconsistente.
- **Corrección:** usar hora de Colombia en todo: I3 cerrada el 23 sep; PR #24–#26 mergeados el
  23-sep. Mover el triángulo de I3 en el Gantt.

### m3 · Menor — La leyenda de triángulos del Gantt no se cumple para la mayoría de filas "Hecho"

- **Ubicación:** caption de la Figura 2 ("triángulos: fecha real de cierre del *issue*") y
  `gantt-cronograma.png`. Solo I1b e I3 tienen triángulo. I2 dice "iniciado antes de lo
  previsto", pero no tiene marca de inicio real (I5 sí la tiene, con la línea punteada).
- **Evidencia:** los issues #1–#6 y #9 se cerraron todos el 23-sep entre 16:39 y 16:40 UTC,
  cuando se creó el tablero. Su fecha de cierre no es la de terminación, y por eso se omitieron.
  No hay que ocultar esa decisión: hay que explicarla.
- **Corrección:** agregar bajo la figura una *Nota.* (APA 7): "Las tareas A1–D3 e I1 se
  registraron como *issues* el 23 de septiembre, ya terminadas; solo se marca la fecha real de
  cierre de las tareas abiertas después de esa fecha". Para I2, marcar el inicio real (PR #24,
  23-sep, modelos `ZonaRecurrente`/`CorridaModeloML`) o quitar "iniciado antes de lo previsto".

### m4 · Menor — La Figura 2 queda dentro de la sección *Visión Futura*

- **Ubicación:** PDF p. 16. La figura `[p]` flota después del título "Visión Futura" (p. 15).
- **Norma:** APA 7 (la figura va cerca de su primera mención y dentro de su sección).
- **Corrección:** poner `\clearpage` (o `\FloatBarrier` del paquete `placeins`) justo antes de
  `\section{Visión Futura}`.

### m5 · Menor — La evidencia de la API muestra comandos `curl` que no son los que se ejecutaron

- **Ubicación:** `a2-api-jwt-roles(-resumen).{txt,png}`, casos 6 y 8 (URL con `&` sin comillas:
  en una shell real ese comando pasa a segundo plano y falla). `trazabilidad.md` reconoce que
  se usó un "script Python equivalente". El resumen numera 1, 2, 3, 5, 6, 8 sin decir que es un
  extracto.
- **Criterio:** rúbrica 10 (que la evidencia permita verificar y reproducir); ISO/IEC 29119-3
  (el registro de prueba debe reflejar el procedimiento real).
- **Corrección:** poner las URL entre comillas en los comandos mostrados y agregar al
  encabezado "Peticiones equivalentes a `curl`, ejecutadas con un script Python". En el
  resumen, agregar "Extracto de `a2-api-jwt-roles.txt` (casos 1, 2, 3, 5, 6 y 8)". Lo ideal es
  repetirlo con `curl` real contra el stack corregido (M3).

### m6 · Menor — El "tablero Kanban" es una reconstrucción y deja una tarjeta sin columna

- **Ubicación:** `a2-kanban-github.png` ("Reconstruido desde la API GraphQL…"; columna "Sin
  columna (1)" con #27).
- **Norma:** Kanban (toda tarjeta vive en una columna del flujo); rúbrica 10 (si la docente ve
  algo "reconstruido", puede dudar de que el tablero exista).
- **Corrección:** asignarle a #27 el Status *Backlog* (o *Por hacer*). Además de la
  reconstrucción, tomar una captura real de la vista del tablero en github.com (Projects #2), o
  tener la pestaña abierta para la demo.

### m7 · Menor — El vault y la estructura de la presentación siguen diciendo 110 pruebas

- **Ubicación:** `Vigia.md` línea 67 y `Vigia-Presentacion-Parcial1.md` línea 56 ("110 tests"),
  frente a "127 pruebas" en el `.tex` y en las evidencias.
- **Criterio:** rúbrica 7. A3 arma las diapositivas a partir de la estructura de la
  presentación, y una cifra distinta en voz alta o en una diapositiva contradice el documento.
- **Corrección:** José actualiza las dos notas a 127 (al 4-oct, `develop` 5f095f2), y A3/A4
  usan solo 127.

### m8 · Menor — La Tabla 1 y la Figura 2 no tienen *Nota* de fuente (APA 7)

- **Ubicación:** caption de la Tabla 1 y de la Figura 2. La explicación de barras y triángulos
  está metida en el título de la figura.
- **Norma:** APA 7, tablas y figuras: número, título breve y *Nota.* debajo con fuente o
  explicación.
- **Corrección:** acortar el título de la Figura 2 a "Diagrama de Gantt del proyecto al 4 de
  octubre de 2026" y pasar la leyenda a una *Nota.*. Agregar a la Tabla 1 "*Nota.* Elaboración
  propia; estado tomado de los *issues* de github.com/FoxyYTs/Vigia el 4 de octubre de 2026".
  El formato de los captions ("Tabla 2: …") es igual en todo el documento: no conviene
  cambiarlo hoy solo en esta sección.

### O1 · Observación — La fase *Cierre* no aparece en la metodología por fases

- **Ubicación:** *Metodología de Trabajo* ("una fase por cada objetivo específico", 4 fases)
  frente a la Tabla 1 y el Gantt (5 fases, con *Cierre* C1–C3).
- **Criterio:** rúbrica 6 (coherencia fases ↔ objetivos). Viene de antes de A2.
- **Sugerencia:** agregar una frase: "Además, una fase de cierre (manual técnico, póster y
  sustentación) responde a los entregables académicos y no a un objetivo específico". Otra
  opción es llevar preparada la respuesta oral.

### O2 · Observación — Detalles de las pruebas para tener listos ante preguntas (ISO/IEC 29119)

- Las pruebas corren con `config.settings.production`. Conviene saber explicarlo o usar
  settings de test.
- La cobertura global es del 98 %, pero `cargar_historico_firms.py` tiene 0 %.
- `test_clientes.py` aparece dos veces en la salida porque pytest ordena por *fixtures*/marcas.
  Es un solo archivo, con 18 pruebas.

### O3 · Observación — Seguridad y datos (OWASP A07, Ley 1581)

- La cuenta `demo_ciudadano` quedó creada en la base local. Hay que borrarla o cambiarle la
  contraseña después de la demo, y no reutilizarla en un despliegue.
- No se debe abrir `Vigia-Credenciales-APIs.md` (lo cita la trazabilidad) mientras se proyecta.

### O4 · Observación — Todos los issues de Análisis y Diseño se cerraron en lote el 23-sep

- Si la docente revisa el historial de GitHub, va a ver #1–#6 y #9 cerrados en un minuto.
  Conviene tener lista una explicación de una línea: "el tablero se creó el 23-sep con las tareas
  ya terminadas". Encaja con la corrección de M1.
- La nota de D4 en el vault habla de 2,03 M de focos, y la base tiene 867 896. La diferencia
  viene del filtro por frontera de Colombia (PR #26). Conviene tenerla preparada.

## 5. Veredicto

**CAMBIOS REQUERIDOS.**

La entrega es sólida en lo esencial: el diff tiene el alcance correcto, las cifras están
respaldadas, la trazabilidad 1:1 con los objetivos está completa y las evidencias no filtran
secretos. Hay tres hallazgos mayores que exponen al proyecto frente a la docente en los criterios
7 y 10:

- M1: la frase de ClickUp es falsa.
- M2: el estado de I5 contradice el tablero que se presenta como fuente.
- M3: la demo en vivo correría sobre un stack sin API y con datos de hace 10 días.

M1 y M2 son correcciones de minutos. M3 es lo prioritario para mañana. Los menores m1, m2 y m7
también deberían corregirse antes de que A3 tome el texto. Al cerrar los hallazgos, se vuelve a
revisar (paso 5 de IEEE 1028, seguimiento).

---

## Ronda 2 (2026-10-04, seguimiento IEEE 1028)

**Materiales:** `anteproyecto.tex` frente a `anteproyecto.tex.bak-2026-10-04-r2`; PDF
recompilado (pp. 14–17 renderizadas); `gantt-cronograma.png`; evidencias regeneradas
(`a2-api-*`, `a2-conteo-focos-bd.*`, `a2-kanban-github.*`, `a2-api-evidencia.py`);
`trazabilidad.md`; tablero GitHub Projects #2 consultado por GraphQL; vault (cifra de pruebas);
`docker ps`.

**Decisiones de José que se toman como válidas:**

- El seguimiento se lleva en GitHub Projects, ya no en ClickUp.
- V2 queda "En curso".
- I5b tiene el mismo periodo que I5.

### Estado de los hallazgos

| ID | Estado | Verificación |
|---|---|---|
| M1 | **Cerrado** | `.tex` líneas 416–418: "se planificó como una lista de tareas con fechas… su seguimiento se lleva en el tablero Kanban de GitHub Projects". No queda ninguna mención a ClickUp en el `.tex`. El pie del Gantt ahora dice "plan base del proyecto". El CSV conserva el nombre `cronograma-clickup.csv` (solo aparece en `trazabilidad.md`), lo cual es aceptable. |
| M2 | **Cerrado** | GraphQL: #15 tiene Status *En curso*. Coinciden la Tabla 1, el Gantt, la trazabilidad y `a2-kanban-github.png`. |
| M3 | **Pendiente, bloqueado** (no cuenta en esta ronda) | La API sigue detrás de un Nginx que responde 404 en `/api/`, hasta que se mergee el PR de A1. Está documentado en `trazabilidad.md`. La parte de datos sí se resolvió: `celery-beat` y `celery-worker` están corriendo y hay focos hasta el 4-oct (870 280 en total, 2 388 desde el 24-sep). Tras el merge, hay que repetir `a2-api-jwt-roles` con `curl` real contra `:8080`. |
| m1 | **Cerrado** | "3 de 9 tareas cerradas (I1, I1b, I3), 2 en curso (I2, I5)". |
| m2 | **Cerrado** | I3 aparece "23 sep" en la tabla, el párrafo, el Gantt, la trazabilidad y el tablero. Los PR #23–#26 figuran como mergeados el 2026-09-23 (hora de Colombia), lo que coincide con `mergedAt` −5 h. La Nota de la Tabla 1 aclara la zona horaria. |
| m3 | **Cerrado** | La Nota de la Figura 2 explica qué marca el triángulo, qué marca el punto con línea punteada y el registro en lote del 23-sep. I2 ahora tiene marca de inicio real (23-sep, PR #24), coherente con el párrafo nuevo. |
| m4 | **Cerrado** | `\FloatBarrier` antes de *Visión Futura*: la Figura 2 queda en la p. 16 y la sección empieza después. |
| m5 | **Cerrado** | Las URL van entre comillas. El encabezado declara "peticiones equivalentes a curl, ejecutadas con un script Python" y el resumen se identifica como extracto (1, 2, 3, 5, 6 y 8). El script `a2-api-evidencia.py` va publicado sin contraseña (la lee de un `.pw` que ya no existe en la carpeta) y enmascara los tokens. |
| m6 | **Cerrado parcialmente** | #27 está en *Backlog* (GraphQL) y la imagen dice explícitamente que es una reconstrucción. No hay captura real porque el tablero es privado (ver N2). |
| m7 | **Cerrado** | `Vigia.md:67` y `Vigia-Presentacion-Parcial1.md:56` dicen 127. Quedan 110 en `Vigia-Modelo-Datos.md:384` y `Vigia-UML-Despliegue.md:158` (ver N3). La mención de 110 en `Vigia-Plan-Agentes-Parcial1.md:58` es la instrucción histórica, no hace falta cambiarla. |
| m8 | **Cerrado** | La Tabla 1 y la Figura 2 tienen *Nota.* con la fuente. El título de la Figura 2 quedó corto, como pide APA 7. |

### Hallazgos nuevos

#### N1 · Menor — El tablero viola el límite WIP que declara el propio documento

- **Ubicación:** `.tex`, *Metodología de Desarrollo* ("se limita el trabajo en curso a dos
  tarjetas simultáneas"), frente a GitHub Projects #2 y `a2-kanban-github.png`. La imagen
  muestra *En curso (3)*: #12, #15 y #18, y la leyenda de la misma imagen dice "Límite WIP
  declarado de 'En curso': 2".
- **Origen:** pasar V2 a "En curso" (decisión válida de José) sin ajustar la regla.
- **Norma / criterio:** Kanban (el límite WIP es la regla central); rúbrica 7. La contradicción
  queda impresa en la evidencia misma.
- **Corrección sugerida:** precisar la regla en el `.tex`: "…se limita a dos las tarjetas de
  desarrollo en curso; las pruebas continuas (V2) avanzan junto con cada incremento y no cuentan
  para ese límite". Reflejar lo mismo en la leyenda de la imagen ("Límite WIP: 2 tarjetas de
  desarrollo; V2 es continua"). Es una frase, y conviene hacerlo antes de que A3 tome el texto.

#### N2 · Observación — El tablero es privado y el repositorio es público

- La docente no puede abrir el tablero que se cita como fuente del estado. Conviene hacer
  público Projects #2 (solo contiene títulos de tareas) y tener la pestaña abierta en la demo, o
  bien mostrarlo con la sesión iniciada.

#### N3 · Observación — Quedan dos notas del vault con "110 tests"

- `Vigia-Modelo-Datos.md:384` y `Vigia-UML-Despliegue.md:158`. No alimentan las diapositivas.
  Basta con actualizarlas cuando José haga commit del vault.

#### N4 · Observación — Celery Beat todavía no se ha ejecutado

- `a2-conteo-focos-bd.txt` afirma que `celery-beat` corre cada 3 h, pero el registro de la
  consulta muestra `total_run_count = 0` (el texto lo reconoce). Antes de la demo, comprobar
  que `last_run_at` ya tenga valor, para poder decir "se actualiza solo" con respaldo.

### Veredicto ronda 2

**APROBADO**, con M3 pendiente y bloqueado por el merge del PR de A1.

- Los dos Mayores de la ronda 1 (M1 y M2) y los ocho Menores están cerrados. m6 queda limitado
  solo por la privacidad del tablero.
- El único hallazgo nuevo con severidad es N1 (Menor). Se recomienda corregirlo, con una frase
  en el `.tex` y la leyenda de la imagen, antes de que A3 tome el texto. No bloquea la entrega.
- Seguimiento pendiente: después del merge de A1, rehacer la evidencia de la API contra el stack
  real (`:8080`) y verificar N4.
