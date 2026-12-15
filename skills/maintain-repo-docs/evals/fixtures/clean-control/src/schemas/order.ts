import { z } from "zod";

export const CreateOrder = z.object({
  items: z.array(z.object({ sku: z.string(), qty: z.number().int().positive(), priceCents: z.number().int() })),
});
