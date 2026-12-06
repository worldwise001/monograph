import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { App } from "./App";
import { relationText } from "./pages/PaperPage";
import { detailA, graph, json, mockFetch, relatedA, summaryA, summaryB } from "./test/fixtures";

function api(url: string, init?: RequestInit): Response {
  if (url === "/api/papers" && init?.method === "POST") {
    const file = (init.body as FormData).get("file") as File;
    return file.name === "bad.txt" ? json({ detail: "not a PDF" }, 415) : json(detailA, 201);
  }
  if (url === "/api/papers") return json([summaryA, summaryB]);
  if (url === "/api/papers/1" && init?.method === "DELETE") return new Response(null, { status: 204 });
  if (url === "/api/papers/1") return json(detailA);
  if (url === "/api/papers/1/related") return json(relatedA);
  if (url === "/api/papers/2") return json({ ...detailA, ...summaryB, abstract: null, keywords: [], references: [] });
  if (url === "/api/papers/2/related") return json([]);
  if (url.startsWith("/api/graph")) return json(url.endsWith("=1") ? { nodes: [], edges: [] } : graph);
  if (url.startsWith("/api/search?q=boom")) return json({ detail: "CrossRef request failed" }, 502);
  if (url.startsWith("/api/search")) {
    return json({
      items: [
        { doi: "10.1/x", title: "Found", authors: ["A"], year: 2020, venue: "V", url: null, citations: 4 },
        { doi: "10.1/y", title: "", authors: [], year: null, venue: null, url: "https://example.org/y", citations: 0 },
      ],
      total: 1234,
    });
  }
  return json({ detail: "no route" }, 404);
}

function renderAt(path: string) {
  mockFetch(api);
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  );
}

describe("library", () => {
  it("lists papers and uploads files", async () => {
    const user = userEvent.setup({ applyAccept: false });
    renderAt("/");
    expect(await screen.findByText("Foundations of Widget Analysis")).toBeInTheDocument();
    expect(screen.getByText("b.pdf")).toBeInTheDocument();
    expect(screen.getByText(/1 page · 2 references/)).toBeInTheDocument();
    await user.upload(screen.getByLabelText("Upload PDFs"), [
      new File(["%PDF"], "a.pdf", { type: "application/pdf" }),
      new File(["hi"], "bad.txt", { type: "text/plain" }),
    ]);
    expect(await screen.findByText("Added “Foundations of Widget Analysis”")).toBeInTheDocument();
    expect(screen.getByText("bad.txt: not a PDF")).toBeInTheDocument();
  });

  it("accepts dropped files and shows the empty state", async () => {
    mockFetch((_url, init) => (init?.method === "POST" ? json(detailA, 201) : json([])));
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    );
    expect(await screen.findByText(/No papers yet/)).toBeInTheDocument();
    const zone = screen.getByText(/Drop PDFs here/);
    const file = new File(["%PDF"], "a.pdf");
    const { fireEvent } = await import("@testing-library/react");
    fireEvent.dragOver(zone);
    expect(zone).toHaveClass("dragging");
    fireEvent.dragLeave(zone);
    expect(zone).not.toHaveClass("dragging");
    fireEvent.drop(zone, { dataTransfer: { files: [file] } });
    expect(await screen.findByText("Added “Foundations of Widget Analysis”")).toBeInTheDocument();
  });

  it("shows load errors", async () => {
    mockFetch(() => json({ detail: "database is locked" }, 500));
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    );
    expect(await screen.findByText("database is locked")).toBeInTheDocument();
  });
});

describe("paper page", () => {
  it("shows content, links matched references and related papers", async () => {
    renderAt("/papers/1");
    expect(await screen.findByRole("heading", { name: "Foundations of Widget Analysis" })).toBeInTheDocument();
    expect(screen.getByText("We study widgets.")).toBeInTheDocument();
    expect(screen.getByText("Keywords: widgets, analysis")).toBeInTheDocument();
    expect(screen.getByText("1 Introduction")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "in library" })).toHaveAttribute("href", "/papers/2");
    expect(screen.getByRole("link", { name: "doi" })).toHaveAttribute("href", "https://doi.org/10.5555/b");
    expect(screen.getByRole("link", { name: "PDF" })).toHaveAttribute("href", "/api/papers/1/pdf");
    expect(await screen.findByText("cited by this paper · 2 shared references")).toBeInTheDocument();
  });

  it("handles papers without extras", async () => {
    renderAt("/papers/2");
    expect(await screen.findByRole("heading", { name: "b.pdf" })).toBeInTheDocument();
    expect(await screen.findByText(/No related papers/)).toBeInTheDocument();
    expect(screen.queryByText("Abstract")).not.toBeInTheDocument();
  });

  it("removes a paper after confirmation", async () => {
    const user = userEvent.setup();
    const confirm = vi.fn().mockReturnValueOnce(false).mockReturnValueOnce(true);
    vi.stubGlobal("confirm", confirm);
    renderAt("/papers/1");
    const remove = await screen.findByRole("button", { name: "Remove" });
    await user.click(remove);
    expect(screen.getByRole("heading", { name: "Foundations of Widget Analysis" })).toBeInTheDocument();
    await user.click(remove);
    expect(await screen.findByRole("heading", { name: "Library" })).toBeInTheDocument();
    expect(confirm).toHaveBeenCalledTimes(2);
  });

  it("describes relations", () => {
    expect(relationText({ paper: summaryA, shared: 0, cites: false, cited_by: true, score: 3 })).toBe("cites this paper");
  });
});

describe("graph page", () => {
  it("draws nodes and opens papers", async () => {
    const user = userEvent.setup();
    const { container } = renderAt("/graph");
    expect(await screen.findByRole("img", { name: "Citation graph" })).toBeInTheDocument();
    expect(container.querySelectorAll("g.node")).toHaveLength(3);
    expect(container.querySelectorAll("line.edge")).toHaveLength(3);
    expect(screen.getByText("Foundations of Widget Analysis…")).toBeInTheDocument();
    await user.click(container.querySelector("g.node.work") as Element);
    expect(screen.getByRole("heading", { name: "Citation graph" })).toBeInTheDocument();
    await user.click(container.querySelector("g.node.paper") as Element);
    expect(await screen.findByText("We study widgets.")).toBeInTheDocument();
  });

  it("refetches when the threshold changes", async () => {
    const user = userEvent.setup();
    renderAt("/graph");
    const input = await screen.findByLabelText("Minimum citing papers");
    await user.clear(input);
    await waitFor(() => {
      expect(screen.getByText("The library is empty.")).toBeInTheDocument();
    });
    expect(input).toHaveValue(1);
  });
});

describe("search page", () => {
  it("searches and shows results", async () => {
    const user = userEvent.setup();
    renderAt("/search");
    await user.type(screen.getByLabelText("Search text"), "widgets");
    await user.selectOptions(screen.getByLabelText("Sort by"), "citations");
    await user.click(screen.getByRole("button", { name: "Search" }));
    expect(await screen.findByText("1,234 matches")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Found" })).toHaveAttribute("href", "https://doi.org/10.1/x");
    expect(screen.getByRole("link", { name: "10.1/y" })).toHaveAttribute("href", "https://example.org/y");
    expect(screen.getByText("A · V · 2020 · cited 4×")).toBeInTheDocument();
  });

  it("shows search errors", async () => {
    const user = userEvent.setup();
    renderAt("/search");
    await user.type(screen.getByLabelText("Search text"), "boom");
    await user.click(screen.getByRole("button", { name: "Search" }));
    expect(await screen.findByText("CrossRef request failed")).toBeInTheDocument();
  });
});

describe("routing", () => {
  it("shows a not-found page", () => {
    renderAt("/nowhere");
    expect(screen.getByText("Nothing here.")).toBeInTheDocument();
  });
});
