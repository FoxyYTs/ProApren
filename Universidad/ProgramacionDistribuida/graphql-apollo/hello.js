// Diapositiva 3 con graphql-http (reemplazo oficial de express-graphql, que está deprecado).
import express from "express";
import { createHandler } from "graphql-http/lib/use/express";
import { buildSchema } from "graphql";

const schema = buildSchema(`
  type Query {
    hello: String
  }
`);

const root = {
  hello: () => "Hello world!",
};

const app = express();
app.all("/graphql", createHandler({ schema, rootValue: root }));
app.listen(4001);
console.log("Running a GraphQL API server at http://localhost:4001/graphql");
