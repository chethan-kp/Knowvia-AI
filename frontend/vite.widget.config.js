
import { defineConfig } from "vite";
import { resolve } from "node:path";

export default defineConfig({
  build: {
    lib: {
      entry: resolve(
        process.cwd(),
        "widget-src/knowvia-widget.js"
      ),
      name: "KnowviaWidget",
      formats: ["iife"],
      fileName: () => "knowvia-widget.js"
    },
    outDir: "dist-widget",
    emptyOutDir: true
  }
});
