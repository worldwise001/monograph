import { vi } from "vitest";

import type { Graph, PaperDetail, PaperSummary, Related } from "../api";

export const summaryA: PaperSummary = {
  id: 1,
  title: "Foundations of Widget Analysis",
  filename: "a.pdf",
  authors: ["Ada Author", "Bob Writer"],
  doi: "10.5555/a",
  pages: 1,
  added_at: "2026-12-05T00:00:00",
  reference_count: 2,
};

export const summaryB: PaperSummary = { ...summaryA, id: 2, title: null, filename: "b.pdf", doi: null, pages: 3 };

export const detailA: PaperDetail = {
  ...summaryA,
  abstract: "We study widgets.",
  keywords: ["widgets", "analysis"],
  sections: [
    { heading: "Introduction", number: "1", level: 1, paragraphs: ["Widgets matter."] },
    { heading: "Acknowledgments", number: null, level: 1, paragraphs: [] },
  ],
  references: [
    {
      position: 0,
      raw: "B. Writer. Advanced widgets.",
      label: "1",
      title: "Advanced widgets",
      authors: ["B. Writer"],
      venue: null,
      year: 2020,
      doi: "10.5555/b",
      url: null,
      cited: 2,
      matched_paper_id: 2,
    },
    {
      position: 1,
      raw: "Unlabelled outside work.",
      label: null,
      title: null,
      authors: [],
      venue: null,
      year: null,
      doi: null,
      url: null,
      cited: 0,
      matched_paper_id: null,
    },
  ],
};

export const relatedA: Related[] = [{ paper: summaryB, shared: 2, cites: true, cited_by: false, score: 5 }];

export const graph: Graph = {
  nodes: [
    { id: "paper:1", kind: "paper", label: "Foundations of Widget Analysis for Practitioners", paper_id: 1, citations: 1 },
    { id: "paper:2", kind: "paper", label: "B", paper_id: 2, citations: 0 },
    { id: "work:doi:x", kind: "work", label: "Outside", paper_id: null, citations: 2 },
  ],
  edges: [
    { source: "paper:2", target: "paper:1", weight: 1 },
    { source: "paper:1", target: "work:doi:x", weight: 1 },
    { source: "paper:2", target: "work:doi:x", weight: 3 },
    { source: "paper:2", target: "missing", weight: 1 },
  ],
};

type Handler = (url: string, init?: RequestInit) => Response | Promise<Response>;

/** JSON response helper. */
export function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

/** The URL a fetch call asked for. */
function requestUrl(input: RequestInfo | URL): string {
  if (typeof input === "string") return input;
  return input instanceof URL ? input.href : input.url;
}

/** Replace fetch with `handler`, returning the mock so tests can inspect calls. */
export function mockFetch(handler: Handler) {
  const mock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => Promise.resolve(handler(requestUrl(input), init)));
  vi.stubGlobal("fetch", mock);
  return mock;
}
