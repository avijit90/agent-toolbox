// Fails fast when the database is not up: start it with `docker compose up -d db`.
export default async function setup() {
  if (!process.env.DATABASE_URL) {
    throw new Error("DATABASE_URL is not set; run `docker compose up -d db` and source .env.test");
  }
}
