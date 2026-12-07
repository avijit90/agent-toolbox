import { Queue } from "bullmq";

// Requires Redis on localhost:6379 (docker compose up -d redis).
export const labelQueue = new Queue("labels", { connection: { host: "localhost", port: 6379 } });
