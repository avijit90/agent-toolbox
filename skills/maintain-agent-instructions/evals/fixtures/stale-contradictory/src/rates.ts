import { carriers } from "./carriers";
export const quote = (grams: number) => Math.min(...carriers.map((c) => c.base + c.perGram * grams));
