// Subgrafo 1: dueño de la entidad Estudiante (datos personales).
import { ApolloServer } from "@apollo/server";
import { startStandaloneServer } from "@apollo/server/standalone";
import { buildSubgraphSchema } from "@apollo/subgraph";
import { parse } from "graphql";
import { estudiantes } from "../data.js";

const typeDefs = parse(`#graphql
  extend schema @link(url: "https://specs.apollo.dev/federation/v2.0", import: ["@key"])

  type Direccion {
    pais: String
    ciudad: String
    numeroDireccion: String
  }

  type Estudiante @key(fields: "id") {
    id: ID!
    nombre: String
    apellido: String
    email: String
    direccion: Direccion
  }

  type Query {
    estudiantes: [Estudiante]
    estudiante(id: ID!): Estudiante
  }
`);

const byId = (id) => estudiantes.find((e) => e.id === id);

const resolvers = {
  Query: {
    estudiantes: () => estudiantes,
    estudiante: (_, { id }) => byId(id),
  },
  Estudiante: {
    __resolveReference: ({ id }) => byId(id),
  },
};

const server = new ApolloServer({ schema: buildSubgraphSchema([{ typeDefs, resolvers }]) });
const { url } = await startStandaloneServer(server, { listen: { port: 4101 } });
console.log(`Subgrafo estudiantes en ${url}`);
