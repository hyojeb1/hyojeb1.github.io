const svg = 'http://www.w3.org/2000/svg';
const center = ({ dataset: { square } }) => [square.charCodeAt(0) - 96.5, 8.5 - Number(square.slice(1))];

export function attachPointer(board, knight, arrows, { canDrag, startDrag, drop }) {
  const fine = matchMedia('(pointer: fine)');
  let gesture;
  let hover;
  let suppressClick = false;

  function toggleArrow(from, to) {
    const id = from.dataset.square + '-' + to.dataset.square;
    const existing = arrows.querySelector('[data-arrow="' + id + '"]');
    if (existing) {
      existing.remove();
      return;
    }
    const [x, y] = center(from), [endX, endY] = center(to);
    const dx = Math.abs(endX - x), dy = Math.abs(endY - y);
    let path = 'L ' + endX + ' ' + endY;
    if (dx === 2 && dy === 1) path = 'H ' + endX + ' V ' + endY;
    if (dx === 1 && dy === 2) path = 'V ' + endY + ' H ' + endX;
    const arrow = document.createElementNS(svg, 'path');
    arrow.setAttribute('data-arrow', id);
    arrow.setAttribute('d', 'M ' + x + ' ' + y + ' ' + path);
    arrows.append(arrow);
  }

  function hit(event) {
    const square = document.elementFromPoint(event.clientX, event.clientY)?.closest('.square');
    return board.contains(square) ? square : null;
  }

  board.addEventListener('contextmenu', event => event.preventDefault());
  board.addEventListener('pointerdown', event => {
    suppressClick = false;
    if (event.button === 0) {
      arrows.replaceChildren();
      for (const square of board.querySelectorAll('.is-marked')) square.classList.remove('is-marked');
    }
    const from = event.target.closest('.square');
    if (!from || !fine.matches || event.pointerType !== 'mouse') return;
    const annotate = event.button === 2;
    if (!annotate && (event.button !== 0 || !canDrag(from))) return;
    gesture = { id: event.pointerId, from, annotate, x: event.clientX, y: event.clientY };
    if (annotate) event.preventDefault();
  });

  window.addEventListener('pointermove', event => {
    if (gesture?.id !== event.pointerId || gesture.annotate) return;
    if (!gesture.dragging) {
      if (Math.hypot(event.clientX - gesture.x, event.clientY - gesture.y) < 4) return;
      if (!canDrag(gesture.from)) {
        gesture = null;
        return;
      }
      gesture.dragging = true;
      board.setPointerCapture(event.pointerId);
      knight.classList.add('is-dragged');
      startDrag();
    }
    const rect = board.getBoundingClientRect();
    knight.style.transform = 'translate(' + (event.clientX - rect.left - knight.offsetWidth / 2) + 'px, '
      + (event.clientY - rect.top - knight.offsetHeight / 2) + 'px)';
    hover?.classList.remove('is-drop');
    hover = hit(event);
    hover?.classList.add('is-drop');
  });

  function end(event) {
    if (gesture?.id !== event.pointerId) return;
    const { from, annotate, dragging } = gesture;
    gesture = null;
    const to = event.type === 'pointerup' ? hit(event) : null;
    if (annotate && to) {
      if (to === from) from.classList.toggle('is-marked');
      else toggleArrow(from, to);
    }
    if (!dragging) return;
    suppressClick = true;
    hover?.classList.remove('is-drop');
    hover = null;
    knight.classList.remove('is-dragged');
    drop(to);
  }
  window.addEventListener('pointerup', end);
  window.addEventListener('pointercancel', end);
  board.addEventListener('lostpointercapture', end);
  board.addEventListener('click', event => {
    if (suppressClick && event.detail) event.stopImmediatePropagation();
  }, true);
}
