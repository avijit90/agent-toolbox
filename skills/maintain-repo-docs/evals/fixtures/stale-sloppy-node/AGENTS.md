# AGENTS.md

## Overview

This section describes the shipments service. Our robust, scalable API leverages Fastify to seamlessly handle shipment requests and empowers the warehouse team.

## Commands

- Install: `pnpm install`
- Test: `npm test`
- Lint: `pnpm lint`
- Dev: `pnpm dev`

## Architecture

- HTTP handlers live in `src/api/`.
- Decisions: see [ADR 1](docs/adr/0001-use-fastify.md) and [ADR 2](docs/adr/0002-use-bullmq.md).

## Common Development Tasks

- Write clean code and follow best practices.
- It is important to note that you should handle errors appropriately.
