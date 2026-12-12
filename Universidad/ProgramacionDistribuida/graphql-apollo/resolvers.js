import { estudiantes, books } from "./data.js";

// fetch nativo de Node (>= 18): reemplaza node-fetch y axios.
async function getJson(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url} respondió ${res.status}`);
  return res.json();
}

const RICK = "https://rickandmortyapi.com/api/character";
const JIKAN = "https://api.jikan.moe/v4/anime";

export const resolvers = {
  Query: {
    estudiantes: () => estudiantes,
    estudiante: (_, { id }) => estudiantes.find((e) => e.id === id),
    books: () => books,
    characters: async () => (await getJson(RICK)).results,
    character: (_, { id }) => getJson(`${RICK}/${id}`),
    anime: async (_, { id }) => {
      const { data } = await getJson(`${JIKAN}/${id}/full`);
      // Corregido: en el PDF usaba genre.mal_id / genre.title fuera del map.
      return {
        mal_id: data.mal_id,
        title: data.title,
        genres: data.genres.map(({ mal_id, name }) => ({ mal_id, name })),
      };
    },
  },
};
