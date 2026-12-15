import { Worker } from "bullmq";

new Worker("labels", async (job) => console.log("printing", job.data.id), { connection: { host: "localhost", port: 6379 } });
