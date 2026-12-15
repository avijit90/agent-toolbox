import { expect, test } from "vitest";
import { createInvoice } from "./invoices";
test("drafts", () => expect(createInvoice(100).status).toBe("draft"));
