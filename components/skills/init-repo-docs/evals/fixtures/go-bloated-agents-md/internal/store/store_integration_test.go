//go:build integration

package store

import "testing"

// Requires the postgres service from docker-compose.yml.
func TestStoreConnects(t *testing.T) {
	t.Skip("placeholder until the schema lands")
}
