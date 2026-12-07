import { describe, expect, it } from "vitest";
import { money } from "./format";

const digits = (s: string) => s.replace(/[^0-9]/g, "");

describe("money", () => {
  it("keeps two decimals from 1 upward", () => {
    expect(digits(money(12.3456))).toBe("1235");
    expect(digits(money(1))).toBe("100");
  });

  it("keeps three significant digits for values below 1", () => {
    expect(digits(money(0.4567))).toBe("0457");
    expect(digits(money(0.00012345))).toBe("0000123");
  });

  it("never renders a sub-cent value as zero", () => {
    expect(money(0.0004321)).not.toMatch(/^0[.,]00$/);
    expect(digits(money(0.0004321))).toBe("0000432");
  });

  it("renders zero as 0.00", () => {
    expect(digits(money(0))).toBe("000");
  });
});
