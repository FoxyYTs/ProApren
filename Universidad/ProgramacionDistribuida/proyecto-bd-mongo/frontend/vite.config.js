import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// En desarrollo /index va al backend local; en Docker lo hace nginx
export default defineConfig({
  plugins: [vue()],
  server: { proxy: { '/index': 'http://localhost:8080' } },
})
