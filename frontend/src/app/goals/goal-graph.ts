import {type GoalGraph, type GraphNode} from '../api/devclaw.model';

export type NodeStatus = 'queued' | 'ready' | 'in PR' | 'merged' | 'blocked';

export interface PlacedNode extends GraphNode {
  status: NodeStatus;
  layer: number;
  row: number;
}

export interface PlacedGraph {
  nodes: PlacedNode[];
  edges: {from: PlacedNode; to: PlacedNode}[];
  layers: number;
  rows: number;
}

/**
 * Where a sub-issue stands: merged (closed, or its PR merged), in PR (an open PR), blocked (an
 * open blocker), ready (labelled `ready`), else queued behind the parallelism cap.
 */
export function nodeStatus(node: GraphNode, openBlockers: number): NodeStatus {
  if (node.state === 'closed' || node.pr?.state === 'merged') {
    return 'merged';
  }
  if (node.pr?.state === 'open') {
    return 'in PR';
  }
  if (openBlockers > 0) {
    return 'blocked';
  }
  return node.labels.includes('ready') ? 'ready' : 'queued';
}

/** Layers by longest blocker chain; parallel branches share a layer and take separate rows. */
export function placeGraph(graph: GoalGraph): PlacedGraph {
  const byNumber = new Map(graph.nodes.map(n => [n.number, n]));
  const edges = graph.edges.filter(e => byNumber.has(e.from) && byNumber.has(e.to));
  const blockers = new Map<number, number[]>();
  for (const e of edges) {
    blockers.set(e.to, [...(blockers.get(e.to) ?? []), e.from]);
  }
  const layerOf = new Map<number, number>();
  const layer = (n: number, seen: ReadonlySet<number>): number => {
    const known = layerOf.get(n);
    if (known !== undefined) {
      return known;
    }
    const deeper = (blockers.get(n) ?? []).filter(b => !seen.has(b));
    const value = deeper.length
      ? 1 + Math.max(...deeper.map(b => layer(b, new Set([...seen, n]))))
      : 0;
    layerOf.set(n, value);
    return value;
  };
  const rowsUsed = new Map<number, number>();
  const placed = new Map<number, PlacedNode>();
  for (const n of graph.nodes) {
    const l = layer(n.number, new Set());
    const row = rowsUsed.get(l) ?? 0;
    rowsUsed.set(l, row + 1);
    const open = (blockers.get(n.number) ?? []).filter(b => {
      const blocker = byNumber.get(b);
      return blocker && blocker.state !== 'closed' && blocker.pr?.state !== 'merged';
    }).length;
    placed.set(n.number, {...n, status: nodeStatus(n, open), layer: l, row});
  }
  return {
    nodes: [...placed.values()],
    edges: edges.flatMap(e => {
      const from = placed.get(e.from);
      const to = placed.get(e.to);
      return from && to ? [{from, to}] : [];
    }),
    layers: Math.max(0, ...[...rowsUsed.keys()].map(l => l + 1)),
    rows: Math.max(0, ...rowsUsed.values()),
  };
}
