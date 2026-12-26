import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const API_TARGET = process.env.VITE_API_TARGET || "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": API_TARGET,
      "/auth": API_TARGET,
      "/jobs": API_TARGET,
      "/users": API_TARGET,
      "/admin": API_TARGET,
      "/static": API_TARGET,
    },
  },
  build: {
    outDir: "dist",
    sourcemap: false,
  },
});
