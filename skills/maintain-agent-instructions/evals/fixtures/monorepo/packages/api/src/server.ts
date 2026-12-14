// Every handler returns times in UTC ISO-8601; the web package localizes them.
export const health = () => ({ ok: true, at: new Date().toISOString() });
