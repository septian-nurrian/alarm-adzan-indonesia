import { defineConfig } from "cf/config";

export default defineConfig({
  accountId: "7392a5094059a385557b4fb7e3136c39",
  worker: {
    name: "red-wood-de03",
    compatibilityDate: "2026-12-04",
    workersDev: true,
    assets: {
      htmlHandling: "auto-trailing-slash",
      notFoundHandling: "single-page-application",
    },
    observability: {
      enabled: true,
      traces: {
        enabled: true,
      },
    },
  },
});
