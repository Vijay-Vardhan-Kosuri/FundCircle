import { describe, it, expect } from "vitest";
import { formatCurrency, hasRole } from "../utils/format";

describe("format utilities", () => {
  it("formats currency values safely", () => {
    expect(formatCurrency("1250.5", "USD")).toBe("$1,250.50");
    expect(formatCurrency(null, "USD")).toBe("$0.00");
  });

  it("checks role authorization accurately", () => {
    expect(hasRole("SUPER_ADMIN", ["SUPER_ADMIN", "ORG_ADMIN"])).toBe(true);
    expect(hasRole("GROUP_MEMBER", ["SUPER_ADMIN", "TREASURER"])).toBe(false);
    expect(hasRole(undefined, ["GROUP_MEMBER"])).toBe(false);
  });
});
