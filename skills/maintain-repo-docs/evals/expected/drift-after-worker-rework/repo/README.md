# shipments

Service that manages shipments for the warehouse.

## Quick start

```bash
pnpm install
docker compose up -d redis
pnpm dev             # API on port 3000
pnpm worker:labels   # in a second terminal; prints queued labels
```

## Usage

`POST /shipments/:id/label` queues a label print for shipment `:id`; the worker prints it.
