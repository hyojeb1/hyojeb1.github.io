import { inBounds, key, same } from './world.js';

export const KNIGHT_OFFSETS = [[1, 2], [2, 1], [-1, 2], [-2, 1], [1, -2], [2, -1], [-1, -2], [-2, -1]];
export function legalMoves(world, from) {
  return KNIGHT_OFFSETS.map(([x, y]) => ({ x: from.x + x, y: from.y + y })).filter(p => inBounds(world, p));
}
export const isLegalMove = (world, from, to) => legalMoves(world, from).some(p => same(p, to));

// Returns both endpoints; null means unreachable, [start] means already there.
export function shortestPath(world, start, goal) {
  if (!inBounds(world, start) || !inBounds(world, goal)) return null;
  const queue = [start];
  const parents = new Map([[key(start), null]]);
  for (let head = 0; head < queue.length; head++) {
    const current = queue[head];
    if (same(current, goal)) {
      const path = [];
      for (let p = current; p; p = parents.get(key(p))) path.push(p);
      return path.reverse();
    }
    for (const next of legalMoves(world, current)) {
      if (parents.has(key(next))) continue;
      parents.set(key(next), current);
      queue.push(next);
    }
  }
  return null;
}
