import Fastify from "fastify";
import { registerOrderRoutes } from "./routes/orders.js";

const app = Fastify({ logger: true });
registerOrderRoutes(app);
app.listen({ port: Number(process.env.PORT ?? 3000) });
