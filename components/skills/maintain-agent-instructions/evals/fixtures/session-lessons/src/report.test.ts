import { expect, test } from "vitest";
import { header } from "./report";
// Snapshot dates assume UTC; the package test script sets TZ=UTC.
test("header", () => expect(header(new Date("2026-01-01T00:30:00Z"))).toMatchSnapshot());
