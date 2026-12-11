import { describe, expect, it } from "vitest";
import committed from "../../docs/contract/v1.schema.json";
import * as limits from "../generated/limits";
import { customName } from "./UploadSheet";

type Def = Record<string, unknown>;

const schema = committed as unknown as { $defs: Record<string, Def> };

const def = (name: string): Def => {
  const found = schema.$defs[name];
  if (!found) throw new Error(`the schema has no ${name}`);
  return found;
};

describe("the app's limits", () => {
  it("equal the committed schema", () => {
    expect(limits.DIMENSION_NAME_MAX_LENGTH).toBe(def("DimensionName").maxLength);
    expect(limits.DIMENSION_NAME_PATTERN).toBe(def("DimensionName").pattern);
    expect(limits.DIMENSION_HEADER_MAX_LENGTH).toBe(def("DimensionHeader").maxLength);
    expect(limits.DIMENSION_HEADER_PATTERN).toBe(def("DimensionHeader").pattern);
    expect(limits.NOTE_MAX_LENGTH).toBe(def("Note").maxLength);
    expect(limits.RECOMMENDATION_ID_MAX_LENGTH).toBe(def("RecommendationId").maxLength);
    expect(limits.ROUTE_ID_MAX_LENGTH).toBe(def("RouteId").maxLength);
    expect(limits.DAY_FORMAT_MINIMUM).toBe(def("Day").formatMinimum);
    expect(limits.LOCAL_FILE_MAX_BYTES).toBe(def("LocalFile").maxBytes);
    expect(limits.LIMIT_MINIMUM).toBe(def("Limit").minimum);
    expect(limits.LIMIT_MAXIMUM).toBe(def("Limit").maximum);
    expect(limits.OFFSET_MAXIMUM).toBe(def("Offset").maximum);
  });

  it("hold a custom breakdown name the upload sheet makes from any header", () => {
    const pattern = new RegExp(limits.DIMENSION_NAME_PATTERN, "u");
    for (const header of [
      "Audience",
      "  Audience  ",
      "Région",
      "!!!",
      "",
      "a".repeat(200),
      `${"a".repeat(37)} b`,
      `${"a".repeat(38)}__tail`,
      "Ünïcödé ".repeat(20),
    ]) {
      const name = customName(header);
      expect(name.length).toBeLessThanOrEqual(limits.DIMENSION_NAME_MAX_LENGTH);
      expect(name).toMatch(pattern);
      expect(name).toMatch(/^x_[a-z0-9]/);
    }
    expect(customName("Audience")).toBe("x_audience");
  });

  it("drop the underscore a cut at the length limit leaves at the end of a custom name", () => {
    const cut = customName(`${"a".repeat(37)} b`);
    expect(cut).toBe(`x_${"a".repeat(37)}`);
    expect(cut.endsWith("_")).toBe(false);
  });
});
