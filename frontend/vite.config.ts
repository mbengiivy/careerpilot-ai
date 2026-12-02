import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    proxy: {
      "/auth": { target: "http://localhost:8000", changeOrigin: true },
      "/jobs": { target: "http://localhost:8000", changeOrigin: true },
      "/matches": { target: "http://localhost:8000", changeOrigin: true },
      "/applications": { target: "http://localhost:8000", changeOrigin: true },
      "/candidates": { target: "http://localhost:8000", changeOrigin: true },
    },
  },
});
