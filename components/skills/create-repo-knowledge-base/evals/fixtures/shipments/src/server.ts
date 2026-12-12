import Fastify from "fastify";
import { registerShipmentRoutes } from "./routes/shipments.js";

const app = Fastify();
registerShipmentRoutes(app);
app.listen({ port: 3000 });
