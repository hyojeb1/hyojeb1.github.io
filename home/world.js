// Chess coordinates: x increases from a to h; y increases from 1 to 8.
export const key = ({ x, y }) => x + ',' + y;
export const same = (a, b) => a.x === b.x && a.y === b.y;
export function squareName({ x, y }) {
  let file = '';
  for (let n = x + 1; n > 0; n = Math.floor((n - 1) / 26)) file = String.fromCharCode(97 + (n - 1) % 26) + file;
  return file + (y + 1);
}

export const inBounds = (world, p) => Number.isInteger(p.x) && Number.isInteger(p.y)
  && p.x >= 0 && p.y >= 0 && p.x < world.width && p.y < world.height;

export function createWorld(data) {
  const { width, height, start, destinations = [] } = data;
  if (!Number.isInteger(width) || !Number.isInteger(height) || width < 1 || height < 1) throw Error('Invalid board size');
  if (!inBounds(data, start)) throw Error('Invalid knight start');
  if (destinations.some(place => !inBounds(data, place))) throw Error('Destination outside board');
  if (new Set(destinations.map(key)).size !== destinations.length) throw Error('Duplicate destination square');
  return { width, height, start, destinations };
}

// mulberry32: 시드 하나로 재현 가능한 0 이상 1 미만의 수열.
export function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), a | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// 나이트 시작 칸과 장소 칸을 겹치지 않게 고른다. 같은 시드는 같은 배치를 낸다.
// 장소의 제목·설명·URL은 호출하는 쪽이 넘긴다(원본은 index.html의 목적지 카드).
export function placeWorld(seed, places, width = 8, height = 8) {
  const random = mulberry32(seed), used = new Set();
  const pick = () => {
    let n;
    do n = Math.floor(random() * width * height); while (used.has(n));
    used.add(n);
    return { x: n % width, y: Math.floor(n / width) };
  };
  const start = pick();
  return createWorld({ width, height, start, destinations: places.map(place => ({ ...place, ...pick() })) });
}
