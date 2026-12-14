import { defineConfig } from "vitest/config";

// Integration tests talk to the Postgres container from docker-compose.yml.
export default defineConfig({
  test: {
    include: ["test/integration/**/*.test.ts"],
    globalSetup: ["test/integration/setup.ts"],
  },
});
