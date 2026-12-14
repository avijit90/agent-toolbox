import type { FastifyInstance } from "fastify";
import { labelQueue, printJobOptions } from "../jobs/queue.js";

export function registerShipmentRoutes(app: FastifyInstance) {
  app.post("/shipments/:id/label", async (req, reply) => {
    // Label printing is slow; never do it inline. Enqueue and return 202.
    await labelQueue.add("print", { id: (req.params as { id: string }).id }, printJobOptions);
    reply.code(202);
    return { queued: true };
  });
}
