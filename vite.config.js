import { defineConfig } from "vite";

// GitHub Pages serves this repo at https://<user>.github.io/trade/, so every asset path needs the /trade/ prefix.
// Locally, `npm run dev` serves at http://localhost:5173/trade/
export default defineConfig({
  base: "/trade/",
  build: { outDir: "dist", sourcemap: false },
});
