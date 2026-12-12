// Package store is the only package allowed to import database/sql.
package store

import "database/sql"

type Store struct{ db *sql.DB }
