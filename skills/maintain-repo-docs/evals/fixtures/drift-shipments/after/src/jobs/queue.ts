import { Queue } from "bullmq";
import { redis } from "./connection.js";

export const labelQueue = new Queue("labels", { connection: redis });

// Printers drop jobs under load; retry with backoff instead of losing labels.
export const printJobOptions = { attempts: 3, backoff: { type: "exponential", delay: 1000 } };
