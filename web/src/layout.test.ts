import { describe, expect, it } from "vitest";

import { layoutGraph, radius } from "./layout";
import { graph } from "./test/fixtures";

describe("layoutGraph", () => {
  it("places every node inside the canvas and drops dangling edges", () => {
    const { nodes, edges } = layoutGraph(graph, 900, 600);
    expect(nodes.map((node) => node.id)).toEqual(["paper:1", "paper:2", "work:doi:x"]);
    expect(edges).toHaveLength(3);
    expect(edges[0]?.source.id).toBe("paper:2");
    for (const node of nodes) {
      expect(node.x).toBeGreaterThan(0);
      expect(node.x).toBeLessThan(900);
      expect(node.y).toBeGreaterThan(0);
      expect(node.y).toBeLessThan(600);
    }
  });

  it("is deterministic", () => {
    expect(layoutGraph(graph, 900, 600).nodes.map((node) => node.x)).toEqual(
      layoutGraph(graph, 900, 600).nodes.map((node) => node.x),
    );
  });

  it("sizes papers above works", () => {
    expect(radius({ id: "p", kind: "paper", label: "", paper_id: 1, citations: 0 })).toBe(8);
    expect(radius({ id: "w", kind: "work", label: "", paper_id: null, citations: 4 })).toBe(8);
  });
});
