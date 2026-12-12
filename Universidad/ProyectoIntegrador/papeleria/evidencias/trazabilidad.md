# Vigía — Trazabilidad objetivo → fase → issues → evidencia

Estado al 4-oct-2026, verificado contra los issues y el tablero Kanban de `FoxyYTs/Vigia`
(GitHub Projects #2), los PR mergeados a `develop` y las corridas guardadas en esta carpeta.
Las rutas sin carpeta son archivos de esta carpeta (`papeleria/evidencias/`). "Vault" es
`Obsidian-Brain/Proyectos/Vigia/`.

## Por objetivo específico

| Objetivo específico | Fase / incremento | Issues | Evidencia | Estado |
|---|---|---|---|---|
| 1. Analizar requisitos, fuentes satelitales e históricas y necesidades de usuarios | Análisis (A1–A3) | #1, #2, #3 (cerrados) | `anteproyecto.tex`: Planteamiento, Alcance y Fuentes de datos · Vault `Vigia-Credenciales-APIs.md` (credenciales de FIRMS y UNGRD verificadas contra los endpoints) · `a2-kanban-github.png` | Hecho |
| 2. Diseñar arquitectura, BD, roles, modelo de ML e interfaces | Diseño (D1–D5) | #4, #5, #6 cerrados · #7 en revisión · #8 por hacer | Vault `Vigia-Modelo-Datos.md`, `Vigia-UML-Clases.md`, `Vigia-UML-Casos-Uso.md`, `Vigia-UML-Secuencia.md`, `Vigia-UML-Despliegue.md` · Mapa de navegación (Figura 1 del `.tex`, vault `Vigia-Mapa-Navegacion.md`) · Vault `Vigia-Modelo-Recurrencia.md` (D4, propuesta sin aprobar) | Parcial: 3 de 5. D4 vencido (30 sep), D5 vence 5 oct |
| 3. Implementar la plataforma web y móvil | Implementación (I1–I6, I5b) | ver tabla siguiente | ver tabla siguiente | Parcial: 3 de 9 tareas cerradas (I1, I1b, I3), 2 en curso (I2, I5) |
| 4. Verificar con pytest, plan de pruebas y simulaciones | Verificación (V1–V3) | #18 (En curso) · #17, #19 (Backlog) | `a2-pytest-backend-resumen.png` / `.txt` y `a2-pytest-backend.txt` (129 pruebas de backend, 129 pasan, cobertura 98 %) · `a1-flutter-test.txt` (22 pruebas de la app Flutter, `develop` 5069b89) | Parcial: V2 en curso (pruebas continuas por incremento); faltan el plan de pruebas (V1) y las simulaciones (V3) |

## Objetivo 3 por incremento

| Incremento | Issue | PR en `develop` | Evidencia | Estado |
|---|---|---|---|---|
| I1 · Cliente NASA FIRMS | #9 (cerrado 23 sep) | #23, #26 (ambos mergeados 23 sep) | `a2-conteo-focos-bd.png`: 869 375 focos NASA_FIRMS (1-abr-2018 a 4-oct-2026; 2 362 desde el 24-sep) · `a2-api-jwt-roles.txt` caso 6 (20 focos NASA_FIRMS del 1 al 4-oct-2026 en un recuadro de Antioquia, por la API) · pruebas `satelital/tests/test_clientes.py` | Hecho |
| I1b · Cliente INPE QUEIMADAS | #10 (cerrado 23 sep) | #23 | `a2-conteo-focos-bd.png`: 905 focos INPE_QUEIMADAS (22-sep a 4-oct-2026) | Hecho |
| I1c · Clientes IDEAM y UNGRD | #11 | — | `a2-conteo-focos-bd.png`: `historico_historicodeforestacion` con 0 filas | Vencido (2 oct), por hacer |
| I2 · Histórico y modelo de recurrencia | #12 (En curso) | #24 (modelos `ZonaRecurrente`, `CorridaModeloML`, 23 sep) | Tablero: "En curso" · modelos y API de predicción cubiertos por `prediccion/tests` en `a2-pytest-backend.txt` | En curso; el modelo de ML no está implementado |
| I3 · API REST, autenticación y roles | #13 (cerrado 23 sep) | #24, #25 (mergeados 23 sep) | `a2-api-jwt-roles-resumen.png`: JWT (200), sin token (401), ciudadano validando reportes (403), validación de fechas (400), por `curl` contra Nginx en 127.0.0.1:8080 · pruebas `usuarios/tests/test_api.py`, `reportes/tests/test_api.py` | Hecho |
| I4 · Motor de alertas y notificaciones | #14 | — (solo modelos y API de lectura, en #24/#25) | `alertas/tests`, `notificaciones/tests` cubren modelos y API, no el motor | Pendiente |
| I5 · App Flutter | #15 (En curso) | #28 y #29 (mergeados 4 oct) | Capturas de la app en 127.0.0.1:8080 tomadas tras el PR #29 (4-oct, 23:02): `a1-login*.png` (con "Registrar cuenta"), `a1-panel-sesion.png` (con Gestionar Permisos bajo Gestionar Usuario), `a1-mapa-*.png`; las anteriores quedan como `*-pre29.png` · `a1-flutter-test.txt` (22 pruebas, `develop` 5069b89) | En curso desde el 4 oct |
| I5b · Fotos de reportes ciudadanos | #27 (Backlog) | — | — | Pendiente (periodo de I5: 27 oct a 20 nov) |
| I6 · Panel de administración y reportes | #16 | — | — | Pendiente |

## Archivos de evidencia (A2)

| Archivo | Qué muestra | Cómo se obtuvo |
|---|---|---|
| `a2-pytest-backend-resumen.png` / `.txt` | 129 passed, cobertura total 98 % | `pytest` en un contenedor temporal de la imagen `vigia-backend` con `backend/` montado, rama `develop` 99546d5 |
| `a2-pytest-backend.png` / `.txt` | Las 129 pruebas, una por línea (`-v`) | Igual, con `-v` y reporte de cobertura completo |
| `a2-api-jwt-roles.png` / `.txt` | Ocho casos: sin token en `/api/reportes/`, endpoint protegido (401), JWT (200), perfil y reportes propios (200), ciudadano validando un reporte (403), focos (200; `/api/focos/` es público por diseño porque lo usa el Mapa Interactivo), rango y formato de fecha inválidos (400) | `curl` real contra el stack (Nginx 127.0.0.1:8080 → gunicorn, `develop` 99546d5 con el PR #28), 4-oct-2026 14:32 (-05) |
| `a2-api-jwt-roles-resumen.png` / `.txt` | La misma corrida, con la lista de focos del caso 6 recortada para la diapositiva | Igual |
| `a2-api-evidencia.sh` | Script que ejecutó los `curl` e imprimió cada comando tal cual | Sin contraseña (se leía de un archivo temporal ya borrado) |
| `a2-conteo-focos-bd.png` / `.txt` | Focos por fuente y año (870 280 en total, 1-abr-2018 a 4-oct-2026), focos nuevos desde el 24-sep, tarea periódica de Celery Beat y tablas aún vacías | `psql` en `vigia-db-1` |
| `a2-kanban-github.png` / `.html` / `.json` | Reconstrucción del tablero a partir de la API, tomada a las 14:12 (-05) cuando el tablero todavía era privado; hoy es público en https://github.com/users/FoxyYTs/projects/2. Las columnas coinciden con el tablero real al 4-oct 23:03 (Backlog 8, Por hacer 2, En curso 3, En revisión 1, Hecho 9). Incluye los PR #23–#26 | API GraphQL de GitHub (campo Status de Projects #2) y `gh issue/pr list` |
| `../gantt-cronograma.png` | Gantt: planeado frente al estado real | `matplotlib` a partir de `cronograma-clickup.csv` más el estado de GitHub |

Las fechas de cierre y de merge están en hora de Colombia (UTC−5).

**M3 de la revisión A5, cerrado (4-oct-2026, 14:32):** la primera evidencia de la API se tomó en un
gunicorn temporal (127.0.0.1:8001), porque Nginx respondía 404 en `/api/`. Después de que José
mergeó el PR #28 (incluye el arreglo de Nginx) y reconstruyó `backend` y `nginx`, se repitió con
`curl` real contra `http://127.0.0.1:8080/api/` y se reemplazaron los archivos `a2-api-jwt-roles*`.

Contraseñas y tokens enmascarados. El usuario `demo_ciudadano` (rol ciudadano) se creó con
`manage.py` solo para la evidencia de la API.
