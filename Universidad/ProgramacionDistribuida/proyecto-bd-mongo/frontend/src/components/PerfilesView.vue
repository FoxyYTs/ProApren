<template>
  <h1>Perfiles</h1>

  <form @submit.prevent="crear">
    <input v-model.trim="nuevo.docIdentidad" placeholder="Documento" aria-label="Documento" required>
    <input v-model.trim="nuevo.nombres" placeholder="Nombres" aria-label="Nombres" required>
    <input v-model.trim="nuevo.apellidos" placeholder="Apellidos" aria-label="Apellidos" required>
    <button type="submit">Agregar</button>
  </form>
  <p v-if="error" class="error" role="alert">{{ error }}</p>

  <ul>
    <li v-for="p in perfiles" :key="p.id">
      <span>{{ p.docIdentidad }} — {{ p.nombres }} {{ p.apellidos }}</span>
      <button @click="borrar(p.id)">Eliminar</button>
    </li>
  </ul>
  <p v-if="!perfiles.length">No hay perfiles todavía.</p>
</template>

<script>
import axios from 'axios'

const vacio = () => ({ docIdentidad: '', nombres: '', apellidos: '' })

export default {
  name: 'PerfilesView',
  data() {
    return { perfiles: [], nuevo: vacio(), error: '' }
  },
  mounted() {
    this.cargar()
  },
  methods: {
    async cargar() {
      try {
        this.perfiles = (await axios.get('/index/all')).data
      } catch (e) {
        this.error = 'No se pudo cargar la lista'
      }
    },
    async crear() {
      this.error = ''
      try {
        await axios.post('/index/perfiles', this.nuevo)
        this.nuevo = vacio()
        await this.cargar()
      } catch (e) {
        this.error = e.response?.status === 409 ? 'Ese documento ya existe' : 'No se pudo guardar'
      }
    },
    async borrar(id) {
      this.error = ''
      try {
        await axios.delete(`/index/perfiles/${id}`)
        await this.cargar()
      } catch (e) {
        this.error = 'No se pudo eliminar'
      }
    },
  },
}
</script>

<style scoped>
form { display: flex; flex-wrap: wrap; gap: 8px; }
input { flex: 1 1 140px; padding: 6px; }
ul { list-style-type: none; padding: 0; }
li { display: flex; justify-content: space-between; align-items: center; padding: 6px 0; border-bottom: 1px solid #ddd; }
.error { color: #b00020; }
</style>
