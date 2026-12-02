import {type GoalGraph, type GraphNode} from '../api/devclaw.model';
import {nodeStatus, placeGraph} from './goal-graph';

const node = (number: number, extra: Partial<GraphNode> = {}): GraphNode => ({
  number,
  title: `#${number}`,
  state: 'open',
  labels: [],
  pr: null,
  ...extra,
});

describe('the goal graph', () => {
  it('colors a node by what GitHub says of it', () => {
    expect(nodeStatus(node(1, {state: 'closed'}), 0)).toBe('merged');
    expect(nodeStatus(node(1, {pr: {url: 'u', state: 'merged'}}), 0)).toBe('merged');
    expect(nodeStatus(node(1, {pr: {url: 'u', state: 'open'}}), 0)).toBe('in PR');
    expect(nodeStatus(node(1, {labels: ['ready']}), 1)).toBe('blocked');
    expect(nodeStatus(node(1, {labels: ['ready']}), 0)).toBe('ready');
    expect(nodeStatus(node(1), 0)).toBe('queued');
  });

  it('puts parallel branches in one layer and a blocked node after its blocker', () => {
    const placed = placeGraph({
      parent: {number: 9, title: 'p', state: 'open', url: ''},
      nodes: [node(1, {state: 'closed'}), node(2), node(3), node(4)],
      edges: [
        {from: 1, to: 2},
        {from: 1, to: 3},
        {from: 2, to: 4},
        {from: 3, to: 4},
      ],
    } satisfies GoalGraph);
    const at = (n: number) => placed.nodes.filter(p => p.number === n)[0];
    expect([at(1).layer, at(2).layer, at(3).layer, at(4).layer]).toEqual([0, 1, 1, 2]);
    expect(at(2).row).not.toBe(at(3).row);
    expect(at(4).status).toBe('blocked');
    expect(at(2).status).toBe('queued');
    expect(placed.rows).toBe(2);
  });
});
