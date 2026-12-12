// Single Redis connection config for the queue and the worker.
const url = new URL(process.env.REDIS_URL ?? "redis://localhost:6379");

export const redis = { host: url.hostname, port: Number(url.port || 6379) };
