# Revisión A3: diapositivas del Parcial_1 (formato IEEE 1028, inspección)

| Campo | Valor |
|---|---|
| Proyecto | Vigía, Parcial_1 de Proyecto Integrador (ING01207), 5-oct-2026: 20 min en total, con unos 6 min de demo en vivo |
| Artefacto | `papeleria/Vigia-Parcial1.pptx` (16 diapositivas) y `papeleria/Vigia-Parcial1.pdf` |
| Autor | A3 |
| Revisor / registrador | A5 (revisor de calidad) |
| Fecha | 2026-10-04 |
| Tipo de revisión | Inspección (IEEE 1028). El revisor registra hallazgos y no corrige nada |

## 1. Alcance

Se revisó si el deck cumple la rúbrica del Parcial_1 en los criterios 1 a 7 y 11 y si es fiel a `anteproyecto.tex`, a `evidencias/` y a `trazabilidad.md`. También se revisó si conserva sin cambios la estructura del mapa de navegación y si usa la plantilla institucional (DEF-I010). Por último, se contrastó con las reglas de la docente (DEF-I001, I007 e I008: "mucha IA" y un infinitivo por objetivo), APA 7, WCAG 2.1, ISO/IEC 12207 y la demo real en http://127.0.0.1:8080/.

Por instrucción de José, **no se evalúa la estructura del deck**. Él ya aprobó tener Contexto y PIN en una sola diapositiva y repartir los objetivos específicos en dos.

## 2. Materiales revisados

- Las 16 diapositivas, renderizadas desde el PDF (`pdftoppm -r 80`) y revisadas una por una a ojo.
- Las notas del orador y las propiedades de cada forma (texto, fuente y tamaño), extraídas con python-pptx.
- La plantilla `~/Downloads/fg22-plantilla-presentacion-institucional-2026-v2.pptx`, renderizada y comparada con el deck en sus layouts, temas, medios (md5) y fuentes.
- `anteproyecto.tex`, `anteproyecto.bbl` y `referencias.bib`, más `evidencias/` (`a1-flutter-test.txt`, `a2-*`) y `evidencias/trazabilidad.md`.
- `RUBRICA-1er PARCIAL.xlsx`, además de estas notas del vault: `Vigia.md` (DEF-I*), `Vigia-Presentacion-Parcial1.md`, `Vigia-Mapa-Navegacion.md`, `APA-Estilo-Citacion.md`, `WCAG-21.md`, `ISO-IEC-12207.md` e `IEEE-1028.md`.
- El sistema en vivo: la app en `127.0.0.1:8080` (200), `lib/screens/panel_screen.dart`, la tabla de Celery Beat y el conteo de focos en `vigia-db-1`, y las respuestas de `vigia.foxyyts.qzz.io`, `github.com/FoxyYTs/Vigia` y `github.com/users/FoxyYTs/projects/2`.

## 3. Verificaciones que pasan

- **Objetivos y pregunta textuales.** La pregunta problematizadora (diapositiva 4), el objetivo general (6) y los cuatro específicos (7 y 8) coinciden carácter por carácter con el `.tex`; se comprobó con un script. Cada objetivo tiene un solo infinitivo (Desarrollar, Analizar, Diseñar, Implementar y Verificar), así que DEF-I007 y DEF-I008 se respetan.
- **Mapa de navegación (diapositiva 10).** Es idéntico en estructura a la Figura 1 del `.tex` y a `Vigia-Mapa-Navegacion.md`. Es un árbol con un solo padre por nodo, sin diamantes, sin texto en las líneas y sin agrupar por rol, y los nombres de los nodos se conservan.
- **Cifras.** Todas están en el `.tex` o en `evidencias/`: 15 incendios en 6 departamentos, 828 incendios y 3.140 ha, 119.483 ha y 5,2 %, 3 a 4 h, 10 km, 3 usuarios en 5 km y menos de 1 h, 7/30/90 días, 9 de 23 tareas, 98 %, 18 tests de Flutter (`a1-flutter-test.txt`: "+18: All tests passed!") y 870.280 focos (`a2-conteo-focos-bd.txt`). El caso 127/129 se trata en M2.
- **Citas de prensa.** "Infobae, 2026a" corresponde a `infobae2026balance`, "Infobae, 2026b" a `infobae2026incendios` y "Noticentro Colombia, 2026a" a `noticentro2026sep`. Los tres sufijos (`extradate`) coinciden con el `.bbl`. Ley 1523, ONU 2015 y El Espectador 2026 citan con el autor completo.
- **Cronograma.** El Gantt de la diapositiva 12 coincide con la Tabla 1 del `.tex`. Las fechas de la diapositiva 15 (I2 6–20 oct, I4 21 oct–10 nov, I5/I5b 27 oct–20 nov, I6 en noviembre y Seguimiento_4 el 31 oct) coinciden con el cronograma y con la tabla de hitos. El Kanban de la diapositiva 14 suma 8 + 2 + 3 + 1 + 9 = 23, igual que `trazabilidad.md`. La API muestra 401, 200, 403 y 400, igual que `a2-api-jwt-roles-resumen.txt`.
- **Orden de la rúbrica.** El deck sigue el orden PIN → Justificación → Objetivo general → Específicos → Alcance → Metodología → Avance → Evidencias.
- **Fases del ciclo de vida (ISO/IEC 12207).** Los cuatro objetivos y las fases Análisis, Diseño, Implementación y Verificación corresponden a los procesos técnicos de la norma. El alcance tiene una sección "Abarca" y otra "No abarca" con límites realistas.
- **Contraste (WCAG 2.1, 1.4.3).** Todos los pares texto/fondo cumplen AA. El texto normal tiene 5,81:1 o más. El mínimo es 3,59:1 (`#009240` sobre `#E9F4ED`), y solo aparece en texto grande en negrita de 30 pt o más, que exige 3:1. El blanco sobre `#009240` da 4,05:1 y se usa en negrita grande.
- **Estilo.** Las diapositivas usan tarjetas y viñetas cortas, y el detalle queda en las notas. No hay párrafos del planteamiento copiados a la diapositiva.
- **Datos del entorno.** Al momento de la revisión, `https://vigia.foxyyts.qzz.io` responde 200 con la app (`<title>Vigía`), el repositorio público responde 200, el tablero Projects #2 responde 200 (José lo hizo público) y Celery Beat ya corrió solo (`last_run_at` 2026-10-04 20:00 UTC, `total_run_count` 1). Después de esa corrida la base sigue en 870.280 focos.

## 4. Hallazgos

### M1 · Mayor · Diapositivas 2, 5, 6 y 9 (todo el deck) · Rúbrica 11 (tiempo): la exposición no deja margen dentro de los 20 minutos

- **Evidencia.** Las notas declaran 755 s (12 min 35 s). Sumados los 6 min de demo, darían 18 min 35 s. Pero las notas tienen 1.825 palabras, que a 140 palabras por minuto son unos 13 min. A eso se suma leer en voz alta el objetivo general (unas 85 palabras) y la pregunta (unas 50), con lo que la exposición queda en unos 14 min. Con la demo y el cambio al navegador, el total llega a 20 min o más, sin margen. Las duraciones subestimadas son estas:

  | Diapositiva | Declarado | Estimado (140 ppm) |
  |---|---|---|
  | 9 · Alcance | 75 s | 125 s (291 palabras) |
  | 5 · Justificación | 70 s | 90 s |
  | 2 · Contexto y PIN | 75 s | 88 s |
  | 6 · Objetivo general | 45 s | unos 65 s, contando la lectura |

  La docente ya pidió "ajustarse al tiempo" (`Vigia-Presentacion-Parcial1.md`).
- **Corrección.** Dejar la exposición en 12 min como máximo para que queden unos 2 min de margen:
  - **Diapositiva 9:** recortar las notas a unas 150 palabras. Quitar el detalle de retención de fotos ("7 días si se rechaza…") y el de los tres canales del bot, que queden solo para preguntas. Propuesta: "Vigía integra FIRMS, INPE, la deforestación del IDEAM y la UNGRD y un histórico de incendios sobre el que el modelo marca zonas recurrentes. Hay tres usuarios: anónimo, ciudadano y administrador. La alerta salta con un foco satelital, con un reporte a 10 km de un foco, con tres reportes en 5 km en menos de una hora o con la validación de un administrador. Los reportes llevan foto tomada en el momento. Lo que no hace: no decide ni despacha, no cubre incendios urbanos, no usa sensores y no avisa en los primeros minutos por el retraso del satélite."
  - **Diapositivas 2 y 5:** recortar cada una a unas 130 palabras.
  - **Diapositiva 6:** no leer el objetivo completo. Basta con el verbo y señalar qué, cómo, para qué y dónde.
  - **Etiquetas de duración:** corregir las etiquetas `[~N s]` para que reflejen el tiempo real.
  - **Ensayo:** ensayar con cronómetro, en especial el paso a la demo.

### M2 · Mayor · Diapositiva 14 (cifra y notas) · Fidelidad de cifras y rúbrica 10: el número de pruebas de backend está desactualizado y no tiene evidencia que lo respalde

- **Evidencia.** El deck dice "127 pruebas de backend con pytest, todas pasan". El coordinador informa que hoy son **129**. El cambio es plausible, porque `develop` tiene el commit `62c4ce2` (`focos/ultimo/`), posterior a `5f095f2`, que es donde se tomó la corrida. Sin embargo, `a2-pytest-backend(-resumen).txt`, `trazabilidad.md` (líneas 15, 35 y 36) y `anteproyecto.tex` (línea 530) siguen diciendo 127. Corregir solo la diapositiva dejaría una cifra sin evidencia, y no hacerlo dejaría una cifra desactualizada si la docente corre las pruebas.
- **Corrección.** Hay que cambiar todo junto, en este orden:
  1. Regenerar `a2-pytest-backend.txt`, `a2-pytest-backend-resumen.txt` y sus PNG sobre `develop` actual, volviendo a medir la cobertura.
  2. Actualizar la línea 530 del `.tex` ("129 en total… cobertura del X %") y `trazabilidad.md`.
  3. Poner en la diapositiva 14 "**129** · pruebas de backend con pytest, todas pasan" y, en las notas, "129 pruebas de backend con pytest, todas pasan, con X % de cobertura, y 18 pruebas de la app Flutter". Si la cobertura cambia del 98 %, corregir también la tarjeta.

### m1 · Menor · Diapositiva 2 · APA 7 (§ 8.21, autores corporativos): citas abreviadas sin definir y en desorden

- **Evidencia.** El deck cita "(NASA, s.f.; INPE, s.f.; IDEAM, s.f.; MinTIC, s.f.)". En `referencias.bib` y en la lista de referencias del PDF los autores aparecen con el nombre completo: "National Aeronautics and Space Administration", "Instituto Nacional de Pesquisas Espaciais", "Instituto de Hidrología, Meteorología y Estudios Ambientales" y "Ministerio de Tecnologías de la Información y las Comunicaciones".
  - **Sigla sin definir.** APA 7 permite abreviar un autor corporativo solo si la sigla se define en la primera cita, con el formato "Nombre completo [SIGLA]". Si no, quien lea la diapositiva no encuentra la entrada en la lista, que está ordenada por el nombre completo.
  - **Orden.** En una cita múltiple las obras van en orden alfabético por autor, como en la lista de referencias, y el orden actual no lo cumple.
  - **Sin lista en el deck.** El deck no incluye una lista de referencias que respalde las citas. Usar "s.f." sí es correcto, porque esas entradas no tienen año.
  - **Posible confusión.** "MinTIC" aparece al lado de la etiqueta "UNGRD", lo que puede generar una pregunta. Es correcto, porque `datosgov2026` es el portal datos.gov.co del MinTIC, pero conviene tener la respuesta lista.
- **Corrección.** Usar el nombre completo, en orden alfabético, en 2 o 3 líneas y con 18 pt como mínimo (ver m4): "(Instituto de Hidrología, Meteorología y Estudios Ambientales [IDEAM], s.f.; Instituto Nacional de Pesquisas Espaciais [INPE], s.f.; Ministerio de Tecnologías de la Información y las Comunicaciones [MinTIC], s.f.; National Aeronautics and Space Administration [NASA], s.f.)". Además, agregar después de la 16 una diapositiva de respaldo, "Referencias", con las entradas APA del `.tex` que cita el deck.

### m2 · Menor · Diapositiva 5 · Rúbrica 2 (justificación): el porqué y la elección de la metodología solo están en las notas

- **Evidencia.** La rúbrica pide explicar "por qué se desarrolla, a quién beneficia y **por qué se seleccionan el enfoque o la metodología**". La diapositiva muestra el papel de Vigía (Ley 1523), los beneficiarios, la viabilidad y los ODS. El argumento del porqué (los incendios se repiten cada temporada seca y existe la Resolución 1070 de MinAmbiente) y la elección del modelo incremental solo se dicen en voz alta. La elección metodológica aparece en la diapositiva 11, cuatro diapositivas después.
- **Corrección.** Agregar en la diapositiva 5 una franja inferior de una línea (22 pt): "**Enfoque:** modelo incremental con prototipos: sistema modular, un solo desarrollador y un modelo de ML que se itera". Opcionalmente, cambiar el título de la tarjeta "Ley 1523 de 2012" por "Por qué: se repite cada temporada seca" y agregar la cita "(Noticias Caracol, 2026)" junto a la de la ley.

### m3 · Menor · Diapositivas 10 y 13 (notas) · Rúbrica 7 y 8 (coherencia con la demo): la diapositiva y el guion no describen lo que la app hace

- **Evidencia.**
  - **El guion subestima el panel.** El paso 4 dice que el panel "muestra los bloques Gestionar del mapa de navegación, marcados como próximo incremento". Según `panel_screen.dart`, **Gestionar Usuario sí funciona**: muestra el perfil real de `/api/auth/yo/`, con el rol. Solo los otros cinco bloques llevan la marca "Próximo incremento".
  - **Falta un bloque en el panel.** La nota de la diapositiva 10 dice: "En la demo verán que el panel de la app sigue estos mismos bloques". Pero el panel no tiene "Gestionar Permisos", y la docente puede notarlo.
  - **Elementos que no se ven en la demo.** La diapositiva 13 se titula "Lo que van a ver en la demo", pero incluye "Celery · sincronización cada 3 h" y "I3 · API REST", que no se ven en la interfaz.
  - **Funciones que no se anuncian.** El detalle de un foco al hacer clic y los filtros no aparecen en la diapositiva.
- **Corrección.**
  - **Título de la diapositiva 13:** "Avance funcional al 4 de octubre", o bien dejar el título y marcar Celery e I3 como "detrás de la app".
  - **Guion, paso (4):** "iniciar sesión bien → el panel muestra los bloques Gestionar del mapa de navegación; **Gestionar Usuario ya muestra el perfil y el rol reales desde la API**; los demás están marcados como próximo incremento (Gestionar Permisos se habilita con el panel de administración, I6)".
  - **Nota de la diapositiva 10:** "En la demo verán el panel con estos bloques; hoy funciona Gestionar Usuario".
  - **Guion, paso (1):** agregar "clic en un foco → detalle (fuente, fecha, FRP)".

### m4 · Menor · Diapositivas 2, 3, 5, 10, 12, 13 y 14 · WCAG 2.1 y legibilidad proyectada (rúbrica 11): la letra más pequeña se lee mal en el proyector

- **Evidencia.** La diapositiva mide 20 × 11,25 in, no las 13,33 × 7,5 in habituales. Por eso cada tamaño en puntos equivale a 0,67 veces ese tamaño en una diapositiva estándar:

  | Elemento | Tamaño en el deck | Equivale a (estándar) |
  |---|---|---|
  | Fuentes y pies (15–16 pt) | 15–16 pt | unos 10–11 pt |
  | Nodos del mapa de navegación | 18 pt | unos 12 pt |
  | Etiquetas de los chips de la diapositiva 13 | 17 pt | unos 11 pt |
  | Columnas del Kanban | 16 pt | unos 11 pt |

  Las etiquetas del Gantt (una imagen) ocupan cerca del 1,6 % del alto de la diapositiva, lo que equivale a unos 12 pt. En un proyector de aula, lo que esté por debajo de unos 18 pt equivalentes (27 pt en este lienzo) cuesta leerlo. El contraste sí pasa (sección 3).
- **Corrección.** Subir a 20 pt como mínimo las fuentes y pies (diapositivas 2, 3, 5, 13 y 14), a 22 pt los nodos del mapa (diapositiva 10) y a 20 pt las etiquetas del Kanban. Volver a generar `gantt-slide.png` con etiquetas cerca de 1,5 veces más grandes, o bien recortar al tramo de agosto a noviembre y quitar las filas C1 a C3.

### m5 · Menor · Diapositivas 16 y 14 · Rúbrica 11 y riesgo de la demo: las URLs y el tablero dependen de que el equipo de José esté encendido y del túnel

- **Evidencia.**
  - **El túnel depende del portátil.** El contenedor `vigia-cloudflared-1` arrancó el 4-oct a las 19:35 UTC y ahora `vigia.foxyyts.qzz.io` responde 200. Pero el túnel corre en el equipo de José: si mañana el portátil se suspende, cambia de red o el contenedor no arranca, la URL de la diapositiva 16 falla delante de la docente. La demo prevista corre en `http://127.0.0.1:8080/`, no en el dominio.
  - **El tablero ya es público.** La diapositiva 14 presenta el Kanban como "capturas en papeleria/evidencias". En realidad es una reconstrucción hecha con la API de GitHub, porque el tablero era privado cuando se tomó la evidencia (`trazabilidad.md`). Ahora que es público, la docente puede pedir verlo.
- **Corrección.**
  - Antes de la clase, comprobar `curl -I https://vigia.foxyyts.qzz.io` y abrir el tablero en una pestaña.
  - En la diapositiva 16, añadir la línea "Tablero: github.com/users/FoxyYTs/projects/2". Si el túnel no responde 15 minutos antes, quitar la URL del dominio y dejar solo el repositorio.
  - En la diapositiva 14, cambiar el pie por "23 tareas al 4 oct 2026 · tablero público en GitHub Projects #2", o sustituir la reconstrucción por una captura real del tablero (y actualizar `a2-kanban-github.png`).

### m6 · Menor · Diapositiva 11 · Rúbrica 6 y 7 (metodología y trazabilidad): las fases no muestran su evidencia

- **Evidencia.** La rúbrica pide "fases, actividades, resultados esperados **y evidencias**" y una "trazabilidad clara". La diapositiva 11 muestra fases y resultados ligados a cada objetivo, pero no la evidencia de cada fase. La relación objetivo → incremento → evidencia existe en `trazabilidad.md`, pero el deck no la muestra; las notas de la 14 solo la mencionan "si preguntan".
- **Corrección.** Añadir a cada tarjeta de la diapositiva 11 una línea al pie, en 18–20 pt, con la evidencia:

  | Objetivo | Evidencia propuesta | Estado |
  |---|---|---|
  | OE1 | Anteproyecto y credenciales verificadas | Hecho |
  | OE2 | ER, UML y Figura 1 | 3 de 5 |
  | OE3 | 870.280 focos, API JWT y app Flutter | 3 de 9 |
  | OE4 | 129 pruebas pytest y 18 de Flutter (ver M2) | V2 en curso |

  Así queda a la vista la cadena PIN → objetivo → fase → evidencia → app.

### m7 · Menor · Diapositivas 15 y 12 · Coherencia interna: D5 aparece como vencido sin estarlo

- **Evidencia.** La diapositiva 15 dice "Cerrar lo vencido: diseño del modelo, interfaz de predicción e ingesta IDEAM y UNGRD" y agrupa D4, D5 e I1c. La diapositiva 12 y el `.tex` hablan de **2** vencidas (D4 e I1c), y D5 vence el 5 oct, que es el día de la exposición. Las propias notas dicen "D5, vence hoy".
- **Corrección.** Cambiar el texto de la tarjeta 1 por "Ponerse al día: D4 e I1c (vencidos) y D5 (vence hoy)".

### O1 · Observación · Todas las diapositivas · DEF-I010 y rúbrica 11 ("utiliza adecuadamente la plantilla"): el cambio de AmsiPro a Arial

- **Evidencia: el deck está construido sobre la plantilla.**
  - Formato y estructura: el mismo formato de 20 × 11,25 in, los mismos 11 layouts y el mismo master.
  - Imágenes: los 8 medios institucionales (foto del campus, escudo y sello "Acreditado en ALTA CALIDAD") son idénticos byte a byte (mismo md5).
  - Diseños de muestra: los cinco se reutilizan con sus grupos decorativos (portada amarilla con foto, contenido blanco, amarillo, verde y cierre verde oscuro con redes y URL institucional).
  - Layouts: la plantilla misma usa el layout "Blank" en sus 5 diapositivas y no trae marcadores con estilos de texto; la fuente del tema es Calibri. Por eso usar "Blank" no es una desviación.
- **Evidencia: alcance del cambio de fuente.** AmsiPro solo aparece en la plantilla en el texto del cierre ("Politecnico Colombiano · @politecnicojic · URL"), y ese texto se conserva intacto en AmsiPro en la diapositiva 16. La fuente embebida (`font11.fntdata`, 159 KB, exportación de Canva) es probablemente un subconjunto de glifos y no está instalada en la máquina. Escribir el contenido nuevo en AmsiPro arriesgaba que el texto se viera sustituido o con glifos faltantes (tildes, ñ) en el PC del aula. Arial existe en cualquier Windows, y el PDF se generó con Liberation Sans, que tiene las mismas métricas.
- **Riesgo de perder puntos: bajo.** Lo que identifica la plantilla (colores, fondos, escudo, sello de acreditación y cierre) está completo, y el texto de la plantilla no se tocó. La fuente del contenido no es un elemento obligatorio de la plantilla.
- **Recomendación.** No cambiar nada. Si la docente pregunta, responder: "Usé la plantilla institucional tal cual; el contenido va en Arial porque la fuente de la plantilla viene embebida solo para el texto del cierre". Proyectar desde el `.pptx` en un PC con Arial, o desde el PDF como respaldo.

### O2 · Observación · Diapositivas 13 y 14 · Precisión de la cifra de focos

- **Evidencia.** "870.280 focos de FIRMS e INPE (2018 → hoy)" sugiere que ambas fuentes vienen desde 2018. Según `a2-conteo-focos-bd.txt`, FIRMS tiene datos desde el 1-abr-2018 y INPE solo desde el 22-sep-2026 (905 focos). El total sigue en 870.280 después de la corrida automática de Celery de las 20:00 UTC, pero puede crecer antes de la clase.
- **Corrección.** Poner "870.280 focos: FIRMS desde 2018 e INPE desde sep 2026 (al 4 oct)", y en las notas decir "más de 870.000".

### O3 · Observación · Diapositiva 6 · Rúbrica 4: los componentes del objetivo general no se distinguen

- **Evidencia.** El objetivo es textual y tiene un solo infinitivo, así que es correcto. Pero los componentes verbo, qué, cómo, para qué y dónde solo se distinguen en la voz. Es el único párrafo largo que no se puede recortar, porque debe ir textual.
- **Corrección.** Sin cambiar ni una palabra, aplicar negrita o color a los fragmentos clave y añadir etiquetas pequeñas en el margen (QUÉ / CÓMO / PARA QUÉ / DÓNDE):

  | Componente | Fragmento |
  |---|---|
  | QUÉ | "un sistema de alerta temprana (Vigía)" |
  | CÓMO | "mediante la integración…" |
  | PARA QUÉ | "para la notificación oportuna…" |
  | DÓNDE | "en el territorio colombiano…" |

### O4 · Observación · Diapositivas 2, 5 y 9 · Acabado visual

- **Evidencia.** La esquina superior derecha de la tercera tarjeta (diapositiva 2), de la tarjeta "Beneficiarios" (diapositiva 5) y del recuadro "No abarca" (diapositiva 9) queda debajo de la píldora amarilla decorativa de la plantilla.
- **Corrección.** Reducir el ancho de esos elementos en unos 40 pt para que terminen antes de x = 1480 pt.

## 5. Resumen

| Severidad | Cantidad | IDs |
|---|---|---|
| Mayor | 2 | M1, M2 |
| Menor | 7 | m1 – m7 |
| Observación | 4 | O1 – O4 |

## 6. Veredicto

**CAMBIOS REQUERIDOS.**

El deck es fiel al anteproyecto, usa correctamente la plantilla institucional y respeta el mapa de navegación y la regla de un infinitivo por objetivo. Para aprobarlo hay que resolver dos puntos:

- **M1:** recortar la exposición a 12 minutos o menos, para que con la demo quepa en 20.
- **M2:** dejar la cifra de pruebas de backend en 129 y con su evidencia, actualizando juntos `.tex`, `evidencias/` y la diapositiva 14.

Los hallazgos menores deben resolverse antes del ensayo, en especial m3 (guion de la demo), m1 (APA) y m2 (porqué metodológico en la justificación). A5 vuelve a revisar cuando A3 entregue la versión corregida.
