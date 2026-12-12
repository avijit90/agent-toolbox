.PHONY: build test test-integration lint

build:
	go build ./...

test:
	go test ./...

test-integration:
	go test -tags=integration ./...

lint:
	golangci-lint run
