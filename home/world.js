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

const PLACES = [
  { title: '포트폴리오', url: '/portfolio/', description: '게임과 엔진, 그리고 만드는 도구들. 직접 만든 작업물을 모아 두었습니다.' },
  { title: '여행', url: '/travel/', description: '다녀온 곳에서 가져온 사진과 메모. 잠깐 다른 풍경으로 떠나 보세요.' },
  { id: 'tool', title: 'Tool', url: '/tool/', description: '한글을 지원하는 RSVP 속독 리더' },
];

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
export function placeWorld(seed, width = 8, height = 8) {
  const random = mulberry32(seed), used = new Set();
  const pick = () => {
    let n;
    do n = Math.floor(random() * width * height); while (used.has(n));
    used.add(n);
    return { x: n % width, y: Math.floor(n / width) };
  };
  const start = pick();
  return createWorld({ width, height, start, destinations: PLACES.map(place => ({ ...place, ...pick() })) });
}
