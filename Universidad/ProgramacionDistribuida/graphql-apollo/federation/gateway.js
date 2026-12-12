// Router del diagrama: compone los subgrafos en un solo supergrafo y reparte cada consulta.
// shortcut: @apollo/gateway con IntrospectAndCompose sirve para clase; en producción Apollo recomienda Apollo Router + rover.
import { ApolloServer } from "@apollo/server";
import { startStandaloneServer } from "@apollo/server/standalone";
import { ApolloGateway, IntrospectAndCompose } from "@apollo/gateway";

const gateway = new ApolloGateway({
  supergraphSdl: new IntrospectAndCompose({
    subgraphs: [
      { name: "estudiantes", url: "http://localhost:4101/" },
      { name: "notas", url: "http://localhost:4102/" },
    ],
  }),
});

const server = new ApolloServer({ gateway });
const { url } = await startStandaloneServer(server, { listen: { port: 4100 } });
console.log(`🚀 Gateway federado en ${url}`);
