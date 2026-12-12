# Taller 7 — GraphQL y Apollo Server (actualizado)

Versión corregida de los ejemplos del PDF *7 Graphql y apollo* (Diego Ramírez) para Node ≥ 18.

## Uso

```bash
npm install
npm start        # Apollo Server v5 en http://localhost:4000 (abre Apollo Sandbox en el navegador)
npm run hello    # ejemplo "hello" con graphql-http en http://localhost:4001/graphql
npm test         # 4 pruebas (Rick & Morty necesita internet; Jikan está simulado)
```

## Archivos

| Archivo | Contenido |
|---|---|
| `index.js` | Servidor Apollo (`@apollo/server` + `startStandaloneServer`) |
| `schema.js` | typeDefs: Estudiante, Book, Character, Anime |
| `resolvers.js` | Resolvers; Rick & Morty y Jikan con `fetch` nativo |
| `data.js` | Estudiantes y libros de las diapositivas |
| `hello.js` | Diapositiva 3 migrada de `express-graphql` a `graphql-http` |
| `server.test.js` | Pruebas con `node:test` y `server.executeOperation` |

## Consultas de ejemplo

```graphql
{
  estudiantes { nombre apellido direccion { ciudad } informeNotas { nota1 nota2 nota3 } }
  books { title author }
  character(id: 1) { name status species }
  anime(id: 1) { title genres { name } }
}
```

## Arreglos respecto al PDF

1. `apollo-server` / `apollo-server-express` (v2/v3, sin soporte desde 2024) → `@apollo/server` v5.
2. `require("node-fetch")` falla (v3 es solo ESM) y `axios` sobra → `fetch` nativo de Node.
3. `express-graphql` (deprecado) → `graphql-http`.
4. Resolver de anime: usaba `genre.mal_id` / `genre.title` fuera del `map` → `data.mal_id` / `data.title`.
5. URL de Jikan inválida (`api/jikan.moe/anime/...`) → `https://api.jikan.moe/v4/anime/{id}/full`.
6. `Estudiante` solo tenía `nombre` → todos los campos con tipos anidados `Direccion`, `Notas`, `Carnet`, más `estudiante(id)`.
7. `fetchCharacterById` existía pero no estaba en el esquema → `character(id: ID!)`.
8. Errores HTTP de las APIs externas se reportan como error GraphQL en lugar de devolver basura.
