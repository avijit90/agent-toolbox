# orders-api

An HTTP API for creating orders, built with Fastify, TypeScript, Postgres, and zod. `POST /orders` validates the order's items and returns a new order ID with the total in integer cents.

## Quick start

Requires [pnpm](https://pnpm.io) 9 and a Postgres database.

```bash
pnpm install
cp .env.example .env   # then set DATABASE_URL and PORT
pnpm db:migrate
pnpm dev
```

The server listens on `PORT` (default 3000).

## Usage

```bash
curl -X POST http://localhost:3000/orders \
  -H 'Content-Type: application/json' \
  -d '{"items":[{"sku":"ABC-1","qty":2,"priceCents":1250}]}'
# {"id":"<uuid>","totalCents":2500}
```

Each item needs a `sku` (string), `qty` (positive integer), and `priceCents` (integer). An invalid body fails the request (currently with a 500).

## Configuration

| Variable | Purpose | Example |
|---|---|---|
| `DATABASE_URL` | Postgres connection string | `postgres://localhost:5432/orders_dev` |
| `PORT` | HTTP port | `3000` |

See `.env.example`.

## Running a production build

```bash
pnpm build
pnpm start   # runs dist/server.js
```

## Development

Commands, architecture, and conventions for contributors are in [AGENTS.md](AGENTS.md).
