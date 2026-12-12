# Spring con GraphQL

Basado en `6. Spring con GraphQL.pdf` (sesión 12). Perfiles y billeteras en MongoDB, consultados y modificados con GraphQL (queries + mutaciones).

```bash
docker compose up -d --build   # http://localhost:8082/graphiql (8080 lo usa vigia-nginx)
docker compose down            # agrega -v para borrar los datos
```

Al arrancar por primera vez se cargan los 3 perfiles de la guía (ids `"1"`, `"2"`, `"3"`) y sus billeteras (1234, 4567, 7890).

Los perfiles nuevos siguen la numeración (`"4"`, `"5"`…): la colección `contadores` guarda el último número y `crearPerfil` lo incrementa con un `$inc` atómico, así dos creaciones a la vez nunca repiten id. Los números de perfiles eliminados no se reutilizan.

## Queries (leer)

```graphql
{
  perfilById(id: "1") {
    name
    last_name
    billetera { id balance }
  }
}

{ perfiles { id name } }
```

## Mutaciones (modificar)

```graphql
mutation {
  crearPerfil(name: "Ana", last_name: "Perez", billetera: 4567) {
    id
    billetera { balance }
  }
}

# Solo cambia los campos enviados; devuelve null si el id no existe
mutation { actualizarPerfil(id: "1", name: "Nuevo nombre") { name last_name } }

# true si lo borró, false si no existía
mutation { eliminarPerfil(id: "1") }
```

## Estructura

| Archivo | Rol |
|---|---|
| `src/main/resources/graphql/schema.graphqls` | Contrato: `Query`, `Mutation`, `Perfil`, `Billetera` |
| `models/Perfil.java`, `models/Billetera.java` | `record` con `@Document` (colecciones de Mongo) |
| `repositories/` | `MongoRepository` de cada modelo |
| `controllers/PerfilController.java` | `@QueryMapping` (leer), `@MutationMapping` (crear/actualizar/eliminar) y `@SchemaMapping billetera` (campo anidado, solo se ejecuta si se pide) |
| `models/Contador.java` | Último id numérico usado (Mongo no tiene autoincremento) |
| `GqlApplication.java` | `CommandLineRunner` con los datos iniciales (solo si la BD está vacía) y el contador inicializado al mayor id existente |
| `application.properties` | GraphiQL activado y `spring.data.mongodb.uri=${URI_DB:...}` |
| `docker-compose.yml` | `mongo:7` + la app en el puerto 8082 |

Diferencia con REST: un solo endpoint (`POST /graphql`); leer es `query`, modificar es `mutation`, y el cliente elige qué campos recibe en ambos casos.
