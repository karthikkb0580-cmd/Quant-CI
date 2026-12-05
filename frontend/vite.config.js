import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const revision =
  process.env.VERCEL_GIT_COMMIT_SHA ||
  process.env.QUANTCI_BUILD_REVISION ||
  process.env.RENDER_GIT_COMMIT ||
  "unknown";

export default defineConfig({
  plugins: [
    react(),
    {
      name: "deployment-manifest",
      generateBundle() {
        this.emitFile({
          type: "asset",
          fileName: "build.json",
          source: JSON.stringify({
            revision: /^[a-f0-9]{40,64}$/i.test(revision)
              ? revision.toLowerCase()
              : "unknown",
            capabilities: ["repository-workspace", "shadow-evaluation"],
          }),
        });
      },
    },
  ],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/api": {
        target: process.env.QUANTCI_API_PROXY || "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
});
