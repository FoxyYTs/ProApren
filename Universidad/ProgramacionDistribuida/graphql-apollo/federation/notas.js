// Subgrafo 2: extiende Estudiante con datos académicos sin conocer sus datos personales.
import { ApolloServer } from "@apollo/server";
import { startStandaloneServer } from "@apollo/server/standalone";
import { buildSubgraphSchema } from "@apollo/subgraph";
import { parse } from "graphql";
import { estudiantes } from "../data.js";

// En un sistema real esta sería otra base de datos (DB2 del diagrama), indexada por id del estudiante.
const academico = new Map(estudiantes.map((e) => [e.id, { informeNotas: e.informeNotas, carnet: e.carnet }]));

const typeDefs = parse(`#graphql
  extend schema @link(url: "https://specs.apollo.dev/federation/v2.0", import: ["@key"])

  type Notas {
    nota1: String
    nota2: String
    nota3: String
  }

  type Carnet {
    foto: String
    grado: String
    ie: String
  }

  type Estudiante @key(fields: "id") {
    id: ID!
    informeNotas: Notas
    carnet: Carnet
    promedio: Float
  }
`);

const resolvers = {
  Estudiante: {
    // El gateway solo manda { id }; con eso se completan los campos de este subgrafo.
    __resolveReference: ({ id }) => ({ id, ...academico.get(id) }),
    promedio: ({ informeNotas }) => {
      if (!informeNotas) return null;
      const notas = Object.values(informeNotas).map(Number);
      return notas.reduce((a, b) => a + b, 0) / notas.length;
    },
  },
};

const server = new ApolloServer({ schema: buildSubgraphSchema([{ typeDefs, resolvers }]) });
const { url } = await startStandaloneServer(server, { listen: { port: 4102 } });
console.log(`Subgrafo notas en ${url}`);
