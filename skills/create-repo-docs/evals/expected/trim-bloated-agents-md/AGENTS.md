# AGENTS.md

Go HTTP service (`example.com/inventory`) that tracks warehouse stock levels. Standard library only; no third-party modules.

## Commands

- Build: `make build`
- Run: `go run ./cmd/api` (listens on `:8080`)
- Unit tests: `make test`
- Single test: `go test -run TestName ./internal/store/`
- Integration tests: start Postgres first with `docker compose up -d postgres`, then `make test-integration`
- Single integration test: `go test -tags=integration -run TestStoreConnects ./internal/store/`
- Lint: `make lint` (runs `golangci-lint`, which must be installed separately; there is no `.golangci.yml`, so default linters apply)
- Format: `go fmt ./...`

## Architecture

- `cmd/api/main.go` is the only entry point: it serves `internal/http.Router()` on `:8080`.
- `internal/http` builds a `net/http.ServeMux` using Go 1.22+ method patterns (`"GET /healthz"`). Add routes there in the same style.
- `internal/store` owns persistence. It is the only package allowed to import `database/sql`; other packages go through `store.Store`.

## Gotchas

- The `internal/http` package is named `http`, which collides with `net/http`. Import it with the alias `ihttp`, as `cmd/api/main.go` does.
- Integration tests sit behind the `integration` build tag (`//go:build integration`), so `make test` and plain `go test` skip them. Put new integration tests behind the same tag.
- Integration tests need the `postgres` service from `docker-compose.yml` (database `inventory_test`, password `dev`, port 5432).
- `TestStoreConnects` currently calls `t.Skip` until the schema lands, so a green `make test-integration` does not yet prove the database works.
