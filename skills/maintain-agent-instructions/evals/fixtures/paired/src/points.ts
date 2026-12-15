// Points are stored as integers; 100 points = 1 currency unit, converted only in src/format.ts.
export const award = (cents: number) => Math.floor(cents / 10);
