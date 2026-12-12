# Cifras del Parcial_2 (corte: 6-dic-2026)

Única fuente para la presentación, el manual, el documento final, el póster y `calidad.tex`.

| Dato | Valor | De dónde sale |
|---|---|---|
| Versión | 0.8.1, commit `15d48e0` | servidor y `main` |
| Pruebas de backend | 335, todas pasan | `p2-pytest-backend.txt` |
| Pruebas de la app | 117, todas pasan | `p2-flutter-test.json` |
| Total de pruebas | 452 | `scripts/casos.py` |
| Cobertura del backend, sin pruebas ni migraciones | 98,0 % (2.284 de 2.331 líneas) | `cov.json` de la misma corrida |
| Cobertura de la app | 80,5 % (2.198 de 2.732 líneas) | `lcov.info` de la misma corrida |
| ruff y flutter analyze | sin advertencias | `p2-pytest-backend.txt`, `p2-flutter-analyze.txt` |
| Focos guardados | 903.190 (FIRMS 878.467 desde abr-2018; INPE 24.723 desde sep-2026) | respaldo de producción del 6-dic, sincronizado |
| Alertas satelitales generadas | 5.213 | misma base |
| Municipios | 1.122 (1.121 con polígono) | misma base |
| Incendios de la UNGRD | 18.014 (2019-2024) | README |
| Deforestación del IDEAM | por municipio, 2019-2025 | API `historico/capa/disponible/` |
| Modelo, horizonte de 1 mes | AUC 0,892; recurrencia estacional 0,858 (prueba dic-2025 a nov-2026) | corrida 4, 2-dic-2026 |
| Predicción de noviembre contra lo ocurrido | 468 zonas más probables (5 %): 372 con focos (79 %). AUC 0,886; recurrencia estacional 0,801 | corrida 3 del 2-nov, `p2-modelo-noviembre.txt` |
| Zonas con focos en noviembre | esperadas 948, ocurridas 1.418 (el noviembre más alto desde 2019; el anterior máximo, 1.317 en 2021) | misma comparación |
| Modelo contra reportes de la UNGRD | AUC 0,69 | `i1c-validacion-ungrd.txt` (1-nov) |
| Versiones publicadas | 11 (v0.4.0 a v0.8.1) | `gh release list` |
| Simulación de alertas | 4 escenarios, 4 alertas, 7 notificaciones creadas | `p2-simular-alertas.txt` (local, sin Telegram: figuran como «fallido») |
| Envíos reales del bot, últimos 10 días | 1.235 registros enviados, 0 fallidos (agrupados en resúmenes) | base de producción, solo lectura |

Cobertura del backend por módulo: usuarios 99,8 · satelital 91,3 · histórico 99,0 · predicción 99,1 ·
reportes 97,4 · alertas 99,1 · notificaciones 98,5 · administración 100.
