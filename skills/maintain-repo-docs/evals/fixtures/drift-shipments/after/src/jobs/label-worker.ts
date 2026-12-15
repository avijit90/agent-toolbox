import { Worker } from "bullmq";
import { redis } from "./connection.js";

new Worker("labels", async (job) => console.log("printing", job.data.id), { connection: redis });
