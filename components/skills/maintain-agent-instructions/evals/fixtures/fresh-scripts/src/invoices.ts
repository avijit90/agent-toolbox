// Amounts are integer cents throughout; formatting happens only at the edge.
export function createInvoice(amountCents: number) {
  return { amountCents, status: "draft" as const };
}
