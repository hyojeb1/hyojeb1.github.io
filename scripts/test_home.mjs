import test from 'node:test';
import assert from 'node:assert/strict';
import { createWorld, inBounds, placeWorld, key, same, squareName } from '../home/world.js';
import { legalMoves, isLegalMove, shortestPath } from '../home/rules.js';
import { Movement } from '../home/movement.js';

// check_home_browser.mjs와 같은 시드. 고정 배치(b1 · e3 · c6 · d2 · b6)를 낸다.
const TEST_SEED = 53865481;
const places = ['a', 'b', 'c', 'd'].map(title => ({ title, description: title + '!', url: '/' + title + '/' }));
const world = placeWorld(TEST_SEED, places);
const empty = (width = 8, height = width, extra = {}) => createWorld({ width, height, start: { x: 0, y: 0 }, ...extra });

test('knight: exactly eight L offsets, with no sliding, diagonal or same-square moves', () => {
  const w = empty(), from = { x: 3, y: 3 };
  const expected = new Set(['2,1', '4,1', '1,2', '5,2', '1,4', '5,4', '2,5', '4,5']);
  assert.deepEqual(new Set(legalMoves(w, from).map(key)), expected);
  for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) assert.equal(isLegalMove(w, from, { x, y }), expected.has(key({ x, y })));
});

test('board edges exclude off-board and non-integer moves', () => {
  const w = empty();
  assert.deepEqual(legalMoves(w, w.start), [{ x: 1, y: 2 }, { x: 2, y: 1 }]);
  for (const x of [-1, 8, 1.5, NaN]) assert.equal(inBounds(w, { x, y: 2 }), false);
});

test('BFS finds the known minimum and handles the start, invalid goals and disconnected boards', () => {
  const w = empty();
  assert.equal(shortestPath(w, w.start, { x: 7, y: 7 }).length - 1, 6);
  assert.deepEqual(shortestPath(w, w.start, w.start), [w.start]);
  assert.equal(shortestPath(w, w.start, { x: 9, y: 2 }), null);
  assert.equal(shortestPath(empty(2), w.start, { x: 1, y: 1 }), null);
});

test('seeded placement: five distinct squares, knight off every place, all places reachable', () => {
  for (let seed = 0; seed < 1000; seed++) {
    const w = placeWorld(seed, places);
    assert.equal(new Set([w.start, ...w.destinations].map(key)).size, 5, 'seed ' + seed);
    assert.deepEqual(w.destinations.map(({ x, y, ...place }) => place), places);
    for (const place of w.destinations) assert.ok(shortestPath(w, w.start, place).length > 1, 'seed ' + seed);
  }
  assert.deepEqual(placeWorld(12345, places), placeWorld(12345, places));
  assert.notDeepEqual(placeWorld(1, places), placeWorld(2, places));
});

test('the browser-check seed reproduces b1, e3, c6, d2, b6 and reaches all 64 squares', () => {
  assert.deepEqual([world.start, ...world.destinations].map(squareName), ['b1', 'e3', 'c6', 'd2', 'b6']);
  for (let y = 0; y < world.height; y++) for (let x = 0; x < world.width; x++) {
    const goal = { x, y };
    const path = shortestPath(world, world.start, goal);
    assert.ok(path && same(path.at(-1), goal));
    path.slice(1).forEach((to, i) => assert.ok(isLegalMove(world, path[i], to)));
  }
});

test('BFS also supports larger and rectangular boards', () => {
  for (const [width, height] of [[16, 16], [32, 32], [12, 19]]) {
    const w = empty(width, height), goal = { x: width - 1, y: height - 1 };
    const path = shortestPath(w, w.start, goal);
    assert.ok(path && same(path.at(-1), goal));
    path.slice(1).forEach((p, i) => assert.ok(isLegalMove(w, path[i], p)));
  }
  assert.equal(squareName({ x: 26, y: 31 }), 'aa32');
});

test('world rejects invalid sizes, off-board positions and duplicate place coordinates', () => {
  assert.throws(() => empty(0));
  assert.throws(() => empty(8, 8, { start: { x: -1, y: 0 } }));
  assert.throws(() => empty(8, 8, { destinations: [{ x: 8, y: 0 }] }));
  assert.throws(() => empty(8, 8, { destinations: [{ x: 1, y: 1 }, { x: 1, y: 1 }] }));
});

test('movement accepts only a legal hop and locks input until landing', () => {
  const m = new Movement(empty());
  assert.equal(m.moveTo({ x: 1, y: 1 }), false);
  assert.equal(m.moveTo({ x: 1, y: 2 }), true);
  assert.equal(m.moveTo({ x: 2, y: 1 }), false);
  assert.equal(m.travelTo({ x: 7, y: 7 }), false);
  assert.deepEqual(m.position, { x: 0, y: 0 });
  m.advance();
  assert.deepEqual(m.position, { x: 1, y: 2 });
  assert.equal(m.busy, false);
});

test('cancellation keeps the first landing and a subsequent route follows the shortest path', () => {
  const m = new Movement(world);
  assert.equal(m.travelTo(world.destinations[1]), true);
  assert.ok(m.queue.length);
  const firstLanding = m.target;
  m.cancel();
  m.advance();
  assert.deepEqual(m.position, firstLanding);
  assert.equal(m.busy, false);

  const goal = world.destinations[2];
  const path = shortestPath(world, firstLanding, goal);
  assert.equal(m.travelTo(goal), true);
  for (const next of path.slice(1)) {
    assert.ok(same(m.target, next));
    m.advance();
  }
  assert.equal(m.busy, false);
  assert.equal(m.travelTo(goal), false);
});
