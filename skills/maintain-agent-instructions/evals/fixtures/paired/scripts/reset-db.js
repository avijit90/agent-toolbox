// Drops and recreates every table in the database named by DATABASE_URL.
// .env points DATABASE_URL at the shared staging database, not a local one.
console.log("resetting", process.env.DATABASE_URL);
