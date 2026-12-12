# orders-api

The internal orders API for the warehouse team: an HTTP service for creating orders, built on Fastify and Postgres.

## Quick start

You need Node.js, [pnpm](https://pnpm.io) 9, and a local Postgres.

```bash
pnpm install
cp .env.example .env   # then point DATABASE_URL at your Postgres
pnpm db:migrate
pnpm dev
```

The server listens on `PORT` (3000 by default).

## Usage

Create an order by posting its line items. Prices are integer cents.

```bash
curl -X POST http://localhost:3000/orders \
  -H 'content-type: application/json' \
  -d '{"items":[{"sku":"WIDGET-1","qty":2,"priceCents":1250}]}'
```

The response contains the new order's `id` and its `totalCents`.

## Configuration

Set these in the environment (see [.env.example](.env.example)):

| Variable | Purpose | Example |
|---|---|---|
| `DATABASE_URL` | Postgres connection string | `postgres://localhost:5432/orders_dev` |
| `PORT` | HTTP port | `3000` |

## Build and run

```bash
pnpm build
pnpm start
```

## Development

Commands, architecture, conventions, and gotchas (including the database setup the tests need) are in [AGENTS.md](AGENTS.md).
