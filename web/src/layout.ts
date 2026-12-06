import { forceCenter, forceCollide, forceLink, forceManyBody, forceSimulation, type SimulationNodeDatum } from "d3-force";

import type { Graph, GraphNode } from "./api";

/** A graph node with a computed position and radius. */
export interface PlacedNode extends GraphNode {
  x: number;
  y: number;
  r: number;
}

/** An edge between two placed nodes. */
export interface PlacedEdge {
  source: PlacedNode;
  target: PlacedNode;
  weight: number;
}

type SimNode = PlacedNode & SimulationNodeDatum;

/** Radius of a node: papers are larger, and both grow with the number of citing papers. */
export function radius(node: GraphNode): number {
  return (node.kind === "paper" ? 8 : 4) + 2 * Math.sqrt(node.citations);
}

/**
 * Lay the graph out with a force simulation, run to completion synchronously so the result is static.
 * Positions are centred on (width / 2, height / 2).
 */
export function layoutGraph(graph: Graph, width: number, height: number): { nodes: PlacedNode[]; edges: PlacedEdge[] } {
  const nodes: SimNode[] = graph.nodes.map((node, index) => ({
    ...node,
    r: radius(node),
    // Deterministic start on a spiral, so layouts are repeatable.
    x: width / 2 + 10 * Math.sqrt(index) * Math.cos(index * 2.4),
    y: height / 2 + 10 * Math.sqrt(index) * Math.sin(index * 2.4),
  }));
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const edges = graph.edges.flatMap((edge) => {
    const source = byId.get(edge.source);
    const target = byId.get(edge.target);
    return source && target ? [{ source, target, weight: edge.weight }] : [];
  });
  forceSimulation(nodes)
    .force("link", forceLink(edges.map((edge) => ({ ...edge }))).distance(70))
    .force("charge", forceManyBody().strength(-180))
    .force("center", forceCenter(width / 2, height / 2))
    .force("collide", forceCollide<SimNode>((node) => node.r + 4))
    .stop()
    .tick(300);
  return { nodes, edges };
}
