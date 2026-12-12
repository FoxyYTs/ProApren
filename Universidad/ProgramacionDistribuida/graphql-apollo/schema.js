export const typeDefs = `#graphql
  type Direccion {
    pais: String
    ciudad: String
    numeroDireccion: String
  }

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

  type Estudiante {
    id: ID!
    nombre: String
    apellido: String
    email: String
    direccion: Direccion
    informeNotas: Notas
    carnet: Carnet
  }

  type Book {
    title: String
    author: String
  }

  type Character {
    id: ID!
    name: String
    status: String
    species: String
    image: String
  }

  type Genre {
    mal_id: Int
    name: String
  }

  type Anime {
    mal_id: Int
    title: String
    genres: [Genre]
  }

  type Query {
    estudiantes: [Estudiante]
    estudiante(id: ID!): Estudiante
    books: [Book]
    characters: [Character]
    character(id: ID!): Character
    anime(id: ID!): Anime
  }
`;
