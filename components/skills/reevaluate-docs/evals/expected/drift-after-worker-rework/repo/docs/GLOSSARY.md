# Glossary

Domain terms as used in this repository. Code references show where each term lives.

- **Label**: The shipping label printed for one shipment, requested with `POST /shipments/:id/label` and printed by the worker (`src/jobs/label-worker.ts`), never inside the HTTP request. Not a UI label. Today the worker only logs `printing <id>`; no real printer is wired up yet.
- **Label queue**: The BullMQ queue named `labels` that carries print jobs from the API to the worker; exported as `labelQueue` from `src/jobs/queue.ts`. Lives in Redis. *Also called:* `labels` queue.
- **Print job**: A job named `print` on the label queue, with payload `{ id }` where `id` is the shipment id; added by `registerShipmentRoutes` in `src/routes/shipments.ts`. *Not to be confused with:* the label itself, which is the result of processing the job.
- **Shipment**: A warehouse shipment managed by this service, identified by the `:id` path parameter in `src/routes/shipments.ts`. The code holds only its id; there is no shipment model or datastore in this repo yet.
- **Worker**: The separate process started with `pnpm worker:labels` (`src/jobs/label-worker.ts`) that consumes the label queue and prints labels. Must be running for any label to print. *Not to be confused with:* the API server (`src/server.ts`, `pnpm dev`).
