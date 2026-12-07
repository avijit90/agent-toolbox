import type { FastifyInstance } from "fastify";
import { CreateOrder } from "../schemas/order.js";

export function registerOrderRoutes(app: FastifyInstance) {
  app.post("/orders", async (req) => {
    const order = CreateOrder.parse(req.body);
    return { id: crypto.randomUUID(), totalCents: order.items.reduce((s, i) => s + i.priceCents * i.qty, 0) };
  });
}
