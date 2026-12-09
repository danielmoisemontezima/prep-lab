import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development run the API with `python prepitd.py --no-browser` and the UI with `npm run dev`.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  build: {
    outDir: "dist",
    chunkSizeWarningLimit: 4000,
  },
});
