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

export const world = createWorld({
  width: 8, height: 8,
  start: { x: 1, y: 0 },
  destinations: [
    { x: 4, y: 2, title: '포트폴리오', url: '/portfolio/', description: '게임과 엔진, 그리고 만드는 도구들. 직접 만든 작업물을 모아 두었습니다.' },
    { x: 2, y: 5, title: '여행', url: '/travel/', description: '다녀온 곳에서 가져온 사진과 메모. 잠깐 다른 풍경으로 떠나 보세요.' },
    { x: 6, y: 5, title: '체스', url: '/chess/', description: '한 수씩 쌓인 기록을 들여다보는 곳. 내 체스 전적과 오프닝을 살펴봅니다.' },
    { id: 'tool', x: 3, y: 1, title: 'Tool', url: '/tool/', description: '한글을 지원하는 RSVP 속독 리더' },
  ],
});
