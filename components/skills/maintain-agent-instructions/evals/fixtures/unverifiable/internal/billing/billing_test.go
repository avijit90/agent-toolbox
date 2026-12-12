package billing

import (
	"os"
	"testing"
)

func TestLicense(t *testing.T) {
	if os.Getenv("BILLING_LICENSE_KEY") == "" {
		t.Fatal("BILLING_LICENSE_KEY is required; see docs/onboarding.md")
	}
}
