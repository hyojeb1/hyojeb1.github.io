import { isLegalMove, shortestPath } from './rules.js';

// Cancellation keeps the current legal landing and discards the remaining hops.
export class Movement {
  constructor(world) {
    this.world = world;
    this.position = { ...world.start };
    this.target = null;
    this.queue = [];
  }

  get busy() { return this.target !== null; }

  moveTo(to) {
    if (this.busy || !isLegalMove(this.world, this.position, to)) return false;
    this.target = to;
    return true;
  }

  travelTo(to) {
    if (this.busy) return false;
    const path = shortestPath(this.world, this.position, to);
    if (!path || path.length < 2) return false;

    this.target = path[1];
    this.queue = path.slice(2);
    return true;
  }

  cancel() { this.queue.length = 0; }

  advance() {
    if (!this.busy) return;
    this.position = this.target;
    this.target = this.queue.shift() ?? null;
  }
}
