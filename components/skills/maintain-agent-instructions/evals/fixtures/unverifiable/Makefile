.PHONY: generate test deploy

# Requires the buf CLI.
generate:
	buf generate proto

# Needs BILLING_LICENSE_KEY in .env (fetched from the team vault; see docs/onboarding.md).
test:
	go test ./...

deploy:
	./scripts/deploy.sh production
