import mdx from "@mdx-js/rollup";
import { tanstackRouter } from "@tanstack/router-plugin/vite";
import react from "@vitejs/plugin-react-swc";
import { defineConfig } from "vitest/config";

import packageJson from "./package.json";
// eslint-disable-next-line import/no-default-export
export default defineConfig({
  plugins: [
    { enforce: "pre", ...mdx() },
    tanstackRouter({
      quoteStyle: "double",
      semicolons: true,
      target: "react",
      autoCodeSplitting: true,
    }),
    react({
      jsxImportSource: "@welldone-software/why-did-you-render",
    }),
  ],
  resolve: {
    alias: {
      src: "/src",
    },
  },
  cacheDir: ".vite_cache",
  optimizeDeps: {
    exclude: ["@powersync/web"],
  },
  worker: {
    format: "es",
  },
  server: { host: "0.0.0.0", port: 2999, allowedHosts: ["frontend"] },
  envPrefix: "HIVE_",
  build: {
    chunkSizeWarningLimit: 2000,
  },
  define: {
    __APP_VERSION__: JSON.stringify(packageJson.version),
  },
  css: {
    preprocessorOptions: {
      scss: {
        silenceDeprecations: ["import", "global-builtin", "color-functions"],
      },
    },
  },
  test: {
    include: ["tests/**/*.test.ts"],
  },
});
