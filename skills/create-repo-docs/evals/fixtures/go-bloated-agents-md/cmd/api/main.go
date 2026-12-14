package main

import (
	"log"
	"net/http"

	ihttp "example.com/inventory/internal/http"
)

func main() {
	log.Fatal(http.ListenAndServe(":8080", ihttp.Router()))
}
