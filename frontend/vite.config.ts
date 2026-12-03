import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    allowedHosts: true,
    // La comprobación de Origin del backend necesita el Host del navegador.
    // El formato abreviado de Vite fuerza changeOrigin: true y lo reemplaza.
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: false,
      },
    },
  },
});
