import { describe, expect, it } from "vitest";

import { ApiError, deletePaper, getGraph, listPapers, pdfUrl, searchWorks, uploadPaper } from "./api";
import { json, mockFetch, summaryA } from "./test/fixtures";

describe("api", () => {
  it("returns parsed JSON", async () => {
    const fetchMock = mockFetch(() => json([summaryA]));
    await expect(listPapers()).resolves.toEqual([summaryA]);
    expect(fetchMock).toHaveBeenCalledWith("/api/papers", undefined);
  });

  it("builds query strings and request bodies", async () => {
    const fetchMock = mockFetch(() => json({ items: [], total: 0, nodes: [], edges: [] }));
    await searchWorks("widget theory", "citations", 5);
    await getGraph(3);
    await uploadPaper(new File(["%PDF"], "a.pdf"));
    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/search?q=widget+theory&sort=citations&limit=5");
    expect(fetchMock.mock.calls[1]?.[0]).toBe("/api/graph?min_shared=3");
    const init = fetchMock.mock.calls[2]?.[1];
    expect(init?.method).toBe("POST");
    expect((init?.body as FormData).get("file")).toBeInstanceOf(File);
    expect(pdfUrl(4)).toBe("/api/papers/4/pdf");
  });

  it("resolves 204 to undefined", async () => {
    mockFetch(() => new Response(null, { status: 204 }));
    await expect(deletePaper(1)).resolves.toBeUndefined();
  });

  it("raises the API's detail message", async () => {
    mockFetch(() => json({ detail: "no paper 9" }, 404));
    await expect(listPapers()).rejects.toEqual(new ApiError(404, "no paper 9"));
  });

  it("falls back to the status text", async () => {
    mockFetch(() => new Response("oops", { status: 502, statusText: "Bad Gateway" }));
    await expect(listPapers()).rejects.toMatchObject({ status: 502, message: "Bad Gateway" });
    mockFetch(() => json({ detail: [{ msg: "bad" }] }, 422));
    await expect(listPapers()).rejects.toMatchObject({ status: 422, message: "HTTP 422" });
  });
});
