import { useCallback, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";

import { getGraph, type Graph } from "../api";
import { layoutGraph } from "../layout";
import { Status } from "../Status";
import { useAsync } from "../useAsync";

const WIDTH = 900;
const HEIGHT = 600;

/** SVG drawing of a laid-out graph. Clicking a library paper opens it. */
function GraphDrawing({ graph }: { graph: Graph }) {
  const navigate = useNavigate();
  const { nodes, edges } = useMemo(() => layoutGraph(graph, WIDTH, HEIGHT), [graph]);
  if (nodes.length === 0) return <p className="muted">The library is empty.</p>;
  return (
    <svg className="graph" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" aria-label="Citation graph">
      <defs>
        <marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="6" markerHeight="6" orient="auto">
          <path d="M0,0 L10,5 L0,10 z" className="arrow" />
        </marker>
      </defs>
      {edges.map((edge) => {
        const dx = edge.target.x - edge.source.x;
        const dy = edge.target.y - edge.source.y;
        const length = Math.hypot(dx, dy) || 1;
        return (
          <line
            key={`${edge.source.id}>${edge.target.id}`}
            className="edge"
            x1={edge.source.x}
            y1={edge.source.y}
            x2={edge.target.x - (dx / length) * edge.target.r}
            y2={edge.target.y - (dy / length) * edge.target.r}
            markerEnd="url(#arrow)"
          />
        );
      })}
      {nodes.map((node) => (
        <g
          key={node.id}
          className={`node ${node.kind}`}
          transform={`translate(${node.x},${node.y})`}
          onClick={() => {
            if (node.paper_id !== null) void navigate(`/papers/${node.paper_id}`);
          }}
        >
          <title>{node.label}</title>
          <circle r={node.r} />
          {node.kind === "paper" && (
            <text y={node.r + 12} textAnchor="middle">
              {node.label.length > 32 ? `${node.label.slice(0, 30)}…` : node.label}
            </text>
          )}
        </g>
      ))}
    </svg>
  );
}

/** The citation graph of the library, at /graph. */
export function GraphPage() {
  const [minShared, setMinShared] = useState(2);
  const graph = useAsync(useCallback(() => getGraph(minShared), [minShared]));
  return (
    <section>
      <h1>Citation graph</h1>
      <p className="muted">
        Large dots are library papers; small dots are outside works cited by at least{" "}
        <input
          type="number"
          min={1}
          value={minShared}
          aria-label="Minimum citing papers"
          onChange={(event) => {
            setMinShared(Math.max(1, Number(event.target.value) || 1));
          }}
        />{" "}
        library papers. Arrows point from the citing paper.
      </p>
      <Status state={graph}>{(data) => <GraphDrawing graph={data} />}</Status>
    </section>
  );
}
