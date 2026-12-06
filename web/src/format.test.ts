import { describe, expect, it } from "vitest";

import { authorList, displayTitle, plural } from "./format";

describe("format", () => {
  it("shortens author lists", () => {
    expect(authorList([])).toBe("");
    expect(authorList(["A", "B"])).toBe("A and B");
    expect(authorList(["A", "B", "C"])).toBe("A et al.");
  });

  it("titles and plurals", () => {
    expect(displayTitle({ title: null, filename: "x.pdf" })).toBe("x.pdf");
    expect(displayTitle({ title: "T", filename: "x.pdf" })).toBe("T");
    expect(plural(1, "page")).toBe("1 page");
    expect(plural(0, "page")).toBe("0 pages");
  });
});
