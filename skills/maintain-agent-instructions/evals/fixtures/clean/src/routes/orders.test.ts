import { expect, test } from "vitest";
import { orders } from "./orders";
test("lists", () => expect(orders.handler()).toHaveLength(1));
