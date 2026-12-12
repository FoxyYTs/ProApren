import { test } from "node:test";
import assert from "node:assert/strict";
import { ApolloServer } from "@apollo/server";
import { typeDefs } from "./schema.js";
import { resolvers } from "./resolvers.js";

const server = new ApolloServer({ typeDefs, resolvers });

async function run(query) {
  const { body } = await server.executeOperation({ query });
  assert.equal(body.singleResult.errors, undefined, JSON.stringify(body.singleResult.errors));
  return body.singleResult.data;
}

test("estudiantes con campos anidados", async () => {
  const d = await run(`{ estudiantes { nombre direccion { ciudad } informeNotas { nota1 } } }`);
  assert.equal(d.estudiantes.length, 2);
  assert.equal(d.estudiantes[1].direccion.ciudad, "Bogota");
});

test("books", async () => {
  const d = await run(`{ books { title } }`);
  assert.equal(d.books[1].title, "Jurassic Park");
});

// Los siguientes llaman APIs públicas: requieren internet.
test("character por id (Rick & Morty)", async () => {
  const d = await run(`{ character(id: 1) { name } }`);
  assert.equal(d.character.name, "Rick Sanchez");
});

// Jikan se simula: a veces no responde y aquí se prueba el mapeo corregido del resolver.
test("anime por id (Jikan simulado) con título y géneros", async (t) => {
  t.mock.method(globalThis, "fetch", async (url) => {
    assert.equal(url, "https://api.jikan.moe/v4/anime/1/full");
    return Response.json({
      data: { mal_id: 1, title: "Cowboy Bebop", genres: [{ mal_id: 1, name: "Action", type: "anime" }] },
    });
  });
  const d = await run(`{ anime(id: 1) { mal_id title genres { mal_id name } } }`);
  assert.deepEqual(structuredClone(d.anime), { mal_id: 1, title: "Cowboy Bebop", genres: [{ mal_id: 1, name: "Action" }] });
});
