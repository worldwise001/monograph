/** Typed client for the monograph HTTP API (see /docs on the server for the full schema). */

export interface Reference {
  position: number;
  raw: string;
  label: string | null;
  title: string | null;
  authors: string[];
  venue: string | null;
  year: number | null;
  doi: string | null;
  url: string | null;
  cited: number;
  matched_paper_id: number | null;
}

export interface Section {
  heading: string;
  number: string | null;
  level: number;
  paragraphs: string[];
}

export interface PaperSummary {
  id: number;
  title: string | null;
  filename: string;
  authors: string[];
  doi: string | null;
  pages: number;
  added_at: string;
  reference_count: number;
}

export interface PaperDetail extends PaperSummary {
  abstract: string | null;
  keywords: string[];
  sections: Section[];
  references: Reference[];
}

export interface Related {
  paper: PaperSummary;
  shared: number;
  cites: boolean;
  cited_by: boolean;
  score: number;
}

export interface GraphNode {
  id: string;
  kind: "paper" | "work";
  label: string;
  paper_id: number | null;
  citations: number;
}

export interface GraphEdge {
  source: string;
  target: string;
  weight: number;
}

export interface Graph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface Work {
  doi: string;
  title: string;
  authors: string[];
  year: number | null;
  venue: string | null;
  url: string | null;
  citations: number;
}

export interface SearchResult {
  items: Work[];
  total: number;
}

export type SortOrder = "relevance" | "published" | "citations";

/** An error response from the API, carrying its status and FastAPI's `detail` message. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** Fetch a JSON endpoint, throwing ApiError for error statuses. Resolves to undefined for 204. */
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  if (!response.ok) {
    let message = response.statusText || `HTTP ${response.status}`;
    try {
      const body = (await response.json()) as { detail?: unknown };
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      // Not JSON: keep the status text.
    }
    throw new ApiError(response.status, message);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}

/** List the library, newest first. */
export const listPapers = () => request<PaperSummary[]>("/api/papers");

/** Load one paper with its sections and references. */
export const getPaper = (id: number) => request<PaperDetail>(`/api/papers/${id}`);

/** Upload a PDF; an already-stored PDF resolves to the existing paper. */
export function uploadPaper(file: File): Promise<PaperDetail> {
  const form = new FormData();
  form.append("file", file);
  return request<PaperDetail>("/api/papers", { method: "POST", body: form });
}

/** Remove a paper from the library. */
export const deletePaper = (id: number) => request<undefined>(`/api/papers/${id}`, { method: "DELETE" });

/** Other library papers related to one, best first. */
export const getRelated = (id: number) => request<Related[]>(`/api/papers/${id}/related`);

/** The library's citation graph; outside works appear when at least `minShared` papers cite them. */
export const getGraph = (minShared: number) => request<Graph>(`/api/graph?min_shared=${minShared}`);

/** Search CrossRef works from the configured publishers. */
export function searchWorks(query: string, sort: SortOrder, limit = 20): Promise<SearchResult> {
  const params = new URLSearchParams({ q: query, sort, limit: String(limit) });
  return request<SearchResult>(`/api/search?${params.toString()}`);
}

/** URL of a paper's stored PDF. */
export const pdfUrl = (id: number) => `/api/papers/${id}/pdf`;
