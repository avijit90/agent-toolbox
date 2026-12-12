# AGENTS.md

## Project Structure

```
inventory/
├── cmd/
│   └── api/
│       └── main.go
├── internal/
│   ├── http/
│   │   └── router.go
│   └── store/
│       └── store.go
├── go.mod
├── Makefile
├── README.md
└── AGENTS.md
│   (reserved 0)
│   (reserved 1)
│   (reserved 2)
│   (reserved 3)
│   (reserved 4)
│   (reserved 5)
│   (reserved 6)
│   (reserved 7)
```

## Common Development Tasks

- Write clean code and follow best practices.
- Handle errors appropriately.
- Write unit tests for all new code.
- Make sure to run the tests before committing.

## Tips for Development

- Go is a statically typed language, so the compiler will catch many errors.
- Use `go fmt` to format code.

## Testing

- Unit tests: `make test`
- Integration tests need Postgres: run `docker compose up -d postgres` first, then `make test-integration`.

## Support and Documentation

- See the Go documentation at https://go.dev/doc/ for language questions.
