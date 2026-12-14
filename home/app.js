import { placeWorld, key, same, squareName } from './world.js';
import { isLegalMove, legalMoves } from './rules.js';
import { Movement } from './movement.js';
import { attachPointer } from './pointer.js';

const $ = id => document.getElementById(id);
// 접속할 때마다 배치가 바뀐다. ?seed=는 브라우저 검사가 배치를 고정할 때 쓴다.
// 장소 문구의 원본은 index.html의 목적지 카드다. 보드는 카드에서 읽기만 한다.
const places = [...document.querySelectorAll('.destination-card')].map(card => ({
  title: card.querySelector('h3').textContent,
  description: card.querySelector('p').textContent,
  url: card.getAttribute('href'),
}));
const world = placeWorld(Number(new URLSearchParams(location.search).get('seed')) || Date.now(), places);
const board = $('board');
const knight = $('knight');
const travelButton = $('travel-to');
const movement = new Movement(world);
const squares = new Map();
const destinations = new Map(world.destinations.map(place => [key(place), place]));
let selected;
let autoMoving = false;
let knightSelected = false;
let lastMove = [];

function mark(square, className, text) {
  const label = document.createElement('span');
  label.className = className;
  label.setAttribute('aria-hidden', 'true');
  label.textContent = text;
  square.append(label);
}

function render(message = '') {
  const legal = new Set(knightSelected ? legalMoves(world, movement.position).map(squareName) : []);
  for (const [id, { square, point, place }] of squares) {
    const current = same(point, movement.position);
    square.classList.toggle('is-legal', legal.has(id));
    square.classList.toggle('is-selected', current && knightSelected);
    square.classList.toggle('is-last', lastMove.includes(id));
    square.classList.toggle('is-place-selected', Boolean(place && place === selected));
  }
  $('position-label').textContent = squareName(movement.position);
  $('board-message').textContent = message ? ' · ' + message : '';
  const atPlace = selected && same(selected, movement.position);
  travelButton.textContent = autoMoving ? '이동 중단' : '나이트로 찾아가기';
  travelButton.setAttribute('aria-disabled', String(!autoMoving && (movement.busy || Boolean(atPlace))));
}

function placeKnight({ x, y }) {
  knight.style.transform = 'translate(' + x * 100 + '%, ' + (world.height - 1 - y) * 100 + '%)';
}

async function playMoves() {
  knightSelected = false;
  render('이동 중');
  while (movement.busy) {
    placeKnight(movement.target);
    await Promise.allSettled(knight.getAnimations().map(animation => animation.finished));
    lastMove = [movement.position, movement.target].map(squareName);
    movement.advance();
    if (movement.busy) render('이동 중');
  }
  autoMoving = false;
  render();
}

function selectSquare(point, place) {
  if (movement.busy || knight.classList.contains('is-dragged')) return;
  const wasSelected = knightSelected;
  knightSelected = same(point, movement.position) && !wasSelected;
  if (place) {
    selected = place;
    $('place-title').textContent = place.title;
    $('place-description').textContent = place.description;
    $('page-open').href = place.url;
    $('place-panel').hidden = false;
  }
  if (wasSelected && movement.moveTo(point)) void playMoves();
  else render(place?.title);
}

for (let y = world.height - 1; y >= 0; y--) {
  for (let x = 0; x < world.width; x++) {
    const point = { x, y };
    const name = squareName(point);
    const place = destinations.get(key(point));
    const square = document.createElement('div');
    square.className = (x + y) % 2 ? 'square' : 'square is-dark';
    square.dataset.square = name;
    if (x === 0) mark(square, 'rank', y + 1);
    if (y === 0) mark(square, 'file', name[0]);
    if (place) mark(square, 'square-place', place.title);
    square.addEventListener('click', () => selectSquare(point, place));
    squares.set(name, { square, point, place });
    board.append(square);
  }
}

travelButton.addEventListener('click', () => {
  if (knight.classList.contains('is-dragged')) return;
  if (autoMoving) {
    autoMoving = false;
    movement.cancel();
    render('이번 이동 후 멈춰요');
  } else if (selected && movement.travelTo(selected)) {
    autoMoving = true;
    void playMoves();
  }
});

attachPointer(board, knight, $('board-arrows'), {
  canDrag: square => !movement.busy && square.dataset.square === squareName(movement.position),
  startDrag() {
    knightSelected = true;
    render();
  },
  drop(square) {
    const target = squares.get(square?.dataset.square);
    if (target && isLegalMove(world, movement.position, target.point)) {
      selectSquare(target.point, target.place);
    } else {
      knightSelected = false;
      placeKnight(movement.position);
      render();
    }
  },
});

document.addEventListener('pointerdown', event => {
  if (event.button === 0 && knightSelected && !board.contains(event.target)) {
    knightSelected = false;
    render();
  }
});

placeKnight(world.start);
render();
$('board-section').hidden = false;
