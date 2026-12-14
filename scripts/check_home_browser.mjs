// Dependency-free Chrome DevTools test runner. Only an isolated localhost tab is used.
// Uses the existing localhost server.
import { spawn } from 'node:child_process';
import { mkdtemp, readFile, writeFile, mkdir, access } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import assert from 'node:assert/strict';
import { world, squareName } from '../home/world.js';
import { shortestPath } from '../home/rules.js';

const base = process.env.HYOJE_TEST_URL || 'http://127.0.0.1:8765/';
assert.ok(['127.0.0.1', 'localhost', '[::1]'].includes(new URL(base).hostname), 'Tests are local-only');
const chrome = process.env.HYOJE_CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
await access(chrome);
const profile = await mkdtemp(join(tmpdir(), 'hyoje-chrome-'));
const output = resolve('Playground/verification'); await mkdir(output, { recursive: true });
const child = spawn(chrome, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost, EXCLUDE [::1]', '--disable-sync', '--password-store=basic', `--user-data-dir=${profile}`, '--remote-debugging-port=0', 'about:blank'], { windowsHide: true, stdio: ['ignore', 'ignore', 'pipe'] });
let launchErrors = ''; child.stderr.on('data', chunk => { launchErrors += String(chunk).slice(0, 1000); });
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function until(check, timeout = 10000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const value = await check(); if (value) return value; await sleep(50); }
  throw Error('Timed out waiting for local browser state');
}
let socket;
const reports = [];
try {
  const active = await until(async () => { try { return await readFile(join(profile, 'DevToolsActivePort'), 'utf8'); } catch { return null; } }, 15000);
  const port = Number(active.split('\n')[0]);
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const target = targets.find(t => t.type === 'page'); assert.ok(target);
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.addEventListener('open', resolve, { once: true }); socket.addEventListener('error', reject, { once: true }); });
  let sequence = 0;
  const pending = new Map(), exceptions = [], failedResponses = [];
  socket.addEventListener('message', e => {
    const message = JSON.parse(String(e.data));
    if (message.id && pending.has(message.id)) {
      const { resolve, reject, timer } = pending.get(message.id); clearTimeout(timer); pending.delete(message.id);
      if (message.error) reject(Error(JSON.stringify(message.error))); else resolve(message.result);
    }
    if (message.method === 'Runtime.exceptionThrown') {
      const error = message.params.exceptionDetails;
      exceptions.push(error.exception?.description || error.text);
    }
    if (message.method === 'Network.responseReceived' && message.params.response.status >= 400) failedResponses.push(message.params.response.url);
  });
  function call(method, params = {}) {
    const id = ++sequence;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => { pending.delete(id); reject(Error(`CDP timeout: ${method}`)); }, 15000);
      pending.set(id, { resolve, reject, timer }); socket.send(JSON.stringify({ id, method, params }));
    });
  }
  async function evaluate(expression) {
    const r = await call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  }
  async function capture(name) {
    const r = await call('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
    await writeFile(join(output, `${name}.png`), Buffer.from(r.data, 'base64'));
  }
  async function click(selector) {
    const r = await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)}); e.scrollIntoView({block:'center',behavior:'instant'}); const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`);
    await call('Input.dispatchMouseEvent', { type: 'mousePressed', ...r, button: 'left', clickCount: 1 });
    await call('Input.dispatchMouseEvent', { type: 'mouseReleased', ...r, button: 'left', clickCount: 1 });
  }

  const square = name => '[data-square="' + name + '"]';
  const position = () => evaluate("document.getElementById('position-label').textContent");
  const dots = () => evaluate("document.querySelectorAll('.square.is-legal').length");
  const lastMove = () => evaluate("[...document.querySelectorAll('.is-last')].map(square => square.dataset.square).sort()");
  const report = name => { reports.push(name); console.log('PASS: ' + name); };
  let visits = 0;

  async function boardPoints(from, to) {
    return evaluate(`(() => {
      document.getElementById('board').scrollIntoView({ block: 'center', behavior: 'instant' });
      return ${JSON.stringify([square(from), square(to)])}.map(selector => {
        const r = document.querySelector(selector).getBoundingClientRect();
        return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
      });
    })()`);
  }

  async function mouseGesture(from, to, button = 'left') {
    const [start, end] = await boardPoints(from, to);
    const buttons = button === 'left' ? 1 : 2;
    await call('Input.dispatchMouseEvent', { ...start, type: 'mousePressed', button, buttons, clickCount: 1 });
    if (from !== to) await call('Input.dispatchMouseEvent', { ...end, type: 'mouseMoved', button, buttons });
    const state = await evaluate(`(() => {
      const piece = document.getElementById('knight');
      const r = piece.getBoundingClientRect();
      return {
        over: document.querySelector('.is-drop')?.dataset.square ?? null,
        follows: piece.classList.contains('is-dragged') && Math.hypot(r.x + r.width / 2 - ${end.x}, r.y + r.height / 2 - ${end.y}) < 2
      };
    })()`);
    await call('Input.dispatchMouseEvent', { ...end, type: 'mouseReleased', button, clickCount: 1 });
    return state;
  }

  async function touchGesture(from, to) {
    const [start, end] = await boardPoints(from, to);
    await call('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [start] });
    if (from !== to) await call('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [end] });
    const dragging = await evaluate("document.getElementById('knight').classList.contains('is-dragged')");
    await call('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    return dragging;
  }

  async function navigate(path) {
    const url = new URL(path, base).href;
    const result = await call('Page.navigate', { url });
    assert.equal(result.errorText, undefined, url);
  }

  async function load(width, height, mobile = false) {
    await call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile });
    await call('Emulation.setTouchEmulationEnabled', { enabled: mobile });
    const query = '?visit=' + ++visits;
    await navigate('/' + query);
    await until(() => {
      assert.deepEqual(exceptions, [], 'Browser errors before board setup');
      return evaluate(`location.search === ${JSON.stringify(query)} && document.querySelectorAll('#board button').length === 64`);
    });
    assert.equal(await position(), 'b1');
    assert.ok(await evaluate('document.documentElement.scrollWidth <= innerWidth'));
  }

  async function press(key, code, virtualKey) {
    const params = { key, code, windowsVirtualKeyCode: virtualKey };
    const text = key === 'Enter' ? '\r' : key === ' ' ? ' ' : '';
    await call('Input.dispatchKeyEvent', { ...params, type: 'keyDown', text });
    await call('Input.dispatchKeyEvent', { ...params, type: 'keyUp' });
  }

  await call('Page.enable');
  await call('Runtime.enable');
  await call('Network.enable');
  await call('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'no-preference' }] });
  await load(1280, 950);
  assert.equal(await evaluate("document.querySelectorAll('.rank,.file').length"), 16);
  assert.equal(await dots(), 0);
  assert.match(await evaluate("document.querySelector('[data-square=b1]').getAttribute('aria-label')"), /b1.*나이트 현재 위치/);
  assert.equal(await evaluate("document.querySelectorAll('#board button[tabindex=\"0\"]').length"), 1);
  assert.ok(await evaluate("document.querySelector('.board-details').getBoundingClientRect().left >= document.querySelector('.board-frame').getBoundingClientRect().right"));
  const destinations = world.destinations.map(place => [place.title, place.url]);
  assert.deepEqual(await evaluate("[...document.querySelectorAll('.site-header nav a')].map(a => [a.textContent, a.getAttribute('href')])"), destinations);
  assert.deepEqual(await evaluate("[...document.querySelectorAll('.destination-card')].map(card => [card.querySelector('h3').textContent, card.getAttribute('href')])"), destinations);
  for (const place of world.destinations) {
    assert.equal(await evaluate(`document.querySelector(${JSON.stringify(square(squareName(place)) + ' .square-place')}).textContent`), place.title);
  }
  await evaluate('document.fonts.ready.then(() => true)');
  await capture('home-board-desktop');
  report('desktop board, coordinate labels, initial selection state and side panel');

  for (let i = 0; i < 7; i++) await press('Tab', 'Tab', 9);
  assert.equal(await evaluate('document.activeElement.dataset.square'), 'b1');
  await press('Enter', 'Enter', 13);
  assert.equal(await dots(), 3);
  await press('ArrowRight', 'ArrowRight', 39);
  await press('Enter', 'Enter', 13);
  assert.equal(await position(), 'b1', 'c1 is not a legal landing');
  assert.equal(await dots(), 0);
  await press('ArrowLeft', 'ArrowLeft', 37);
  await press('Enter', 'Enter', 13);
  await press('ArrowRight', 'ArrowRight', 39);
  await press('ArrowUp', 'ArrowUp', 38);
  await press('ArrowUp', 'ArrowUp', 38);
  await press(' ', 'Space', 32);
  await until(async () => await position() === 'c3');
  assert.equal(await evaluate('document.activeElement.dataset.square'), 'c3');
  report('Tab and arrows, Enter on an invalid square, Space on a legal square');

  await press('ArrowRight', 'ArrowRight', 39);
  await press('ArrowRight', 'ArrowRight', 39);
  assert.equal(await evaluate('document.activeElement.dataset.square'), 'e3');
  await press('Enter', 'Enter', 13);
  assert.equal(await evaluate("document.getElementById('place-title').textContent"), '포트폴리오');
  assert.equal(await evaluate("document.getElementById('page-open').getAttribute('href')"), '/portfolio/');
  assert.equal(await position(), 'c3');
  assert.equal(await evaluate('location.pathname'), '/');
  report('Enter previews a destination outside the current legal moves');

  await click(square('c6'));
  const firstLanding = squareName(shortestPath(world, { x: 2, y: 2 }, world.destinations[1])[1]);
  // Keep these activations in one event turn so the first hop is still in flight.
  const inFlight = await evaluate(`(() => {
    const button = document.getElementById('travel-to');
    button.click();
    const running = document.getElementById('knight').getAnimations().some(animation => animation.playState === 'running');
    const label = button.textContent;
    document.querySelector('[data-square=e3]').click();
    const title = document.getElementById('place-title').textContent;
    const href = document.getElementById('page-open').getAttribute('href');
    button.click();
    return { label, running, title, href };
  })()`);
  assert.deepEqual(inFlight, { label: '이동 중단', running: true, title: '여행', href: '/travel/' });
  report('clicking another destination during automatic travel preserves the current panel');
  await until(async () => await position() === firstLanding);
  await sleep(340);
  assert.equal(await position(), firstLanding);
  await click('#travel-to');
  await until(async () => await position() === 'c6');
  assert.equal(await evaluate("document.getElementById('travel-to').getAttribute('aria-disabled')"), 'true');
  assert.equal(await evaluate('location.pathname'), '/');
  report('automatic route cancels after the current landing and can be restarted');

  await click(square('c6'));
  await click(square('e5'));
  await until(async () => await position() === 'e5');
  await click(square('e5'));
  assert.ok(await evaluate("document.querySelector('[data-square=g6]').classList.contains('is-legal')"));
  await click(square('g6'));
  assert.equal(await evaluate("document.getElementById('place-title').textContent"), '체스');
  assert.equal(await evaluate("document.getElementById('page-open').getAttribute('href')"), '/chess/');
  await until(async () => await position() === 'g6');
  assert.equal(await evaluate('location.pathname'), '/');
  report('clicking a legal destination moves the knight and opens its panel');

  await load(1280, 950);
  assert.ok(await evaluate("matchMedia('(pointer: fine)').matches"));
  await click(square('b1'));
  assert.equal(await dots(), 3);
  await click(square('h8'));
  assert.equal(await dots(), 0);
  await click(square('b1'));
  await click(square('c3'));
  await until(async () => await position() === 'c3');
  assert.equal(await dots(), 0);
  assert.deepEqual(await lastMove(), ['b1', 'c3']);
  report('desktop click selects, deselects and moves with last-move highlights');

  assert.deepEqual(await mouseGesture('c3', 'e4'), { over: 'e4', follows: true });
  await until(async () => await position() === 'e4');
  assert.deepEqual(await lastMove(), ['c3', 'e4']);
  assert.deepEqual(await mouseGesture('e4', 'e3'), { over: 'e3', follows: true });
  assert.equal(await position(), 'e4');
  assert.equal(await evaluate("document.getElementById('knight').style.transform"), 'translate(400%, 400%)');
  await until(() => evaluate("document.getElementById('knight').getAnimations().length === 0"));
  assert.ok(await evaluate("document.getElementById('place-panel').hidden"));
  assert.deepEqual(await lastMove(), ['c3', 'e4']);
  report('desktop dragging follows the pointer and accepts only legal drops');

  await mouseGesture('b1', 'c3', 'right');
  assert.match(await evaluate("document.querySelector('[data-arrow=b1-c3]').getAttribute('d')"), / V .* H /);
  await mouseGesture('a1', 'a4', 'right');
  assert.match(await evaluate("document.querySelector('[data-arrow=a1-a4]').getAttribute('d')"), / L /);
  await capture('home-board-annotations');
  await mouseGesture('b1', 'c3', 'right');
  assert.equal(await evaluate("document.querySelectorAll('#board-arrows path').length"), 1);
  await mouseGesture('h8', 'h8', 'right');
  assert.ok(await evaluate("document.querySelector('[data-square=h8]').classList.contains('is-marked')"));
  await mouseGesture('h8', 'h8', 'right');
  assert.equal(await evaluate("document.querySelectorAll('.is-marked').length"), 0);
  await mouseGesture('h8', 'h8', 'right');
  await click(square('e4'));
  assert.equal(await evaluate("document.querySelectorAll('#board-arrows path, .is-marked').length"), 0);
  assert.equal(await evaluate("document.getElementById('board').dispatchEvent(new MouseEvent('contextmenu', { cancelable: true }))"), false);
  report('right mouse toggles both arrow shapes and square highlights; left click clears them');

  await load(1280, 950);
  await click(square('d2'));
  assert.equal(await position(), 'b1');
  assert.equal(await evaluate("document.getElementById('place-title').textContent"), 'Tool');
  assert.equal(await evaluate("document.getElementById('page-open').getAttribute('href')"), '/tool/');
  await click('#page-open');
  await until(() => evaluate("location.pathname === '/tool/' && document.readyState === 'complete'"));
  assert.equal(await evaluate("document.querySelector('.site-header nav a[aria-current=page]').textContent"), 'Tool');
  const rsvpCard = '.destination-card[href="/tool/rsvp/"]';
  const [title, description] = await evaluate(`(() => {
    const card = document.querySelector(${JSON.stringify(rsvpCard)});
    return [card.querySelector('h2').textContent, card.querySelector('p').textContent];
  })()`);
  await capture('tool-landing');
  await click(rsvpCard);
  await until(() => evaluate("location.pathname === '/tool/rsvp/' && document.readyState === 'complete'"));
  assert.equal(await evaluate('document.title'), title);
  assert.equal(await evaluate("document.querySelector('meta[name=description]').content"), description);
  report('home Tool square opens the Tool landing and the RSVP card opens its source page');

  for (const width of [320, 360, 390]) {
    await load(width, 760, true);
    await click(square('e3'));
    assert.ok(await evaluate('document.documentElement.scrollWidth <= innerWidth'));
    assert.ok(await evaluate("document.querySelector('.board-details').getBoundingClientRect().top >= document.querySelector('.board-frame').getBoundingClientRect().bottom"));
    if (width === 360) {
      await evaluate("document.getElementById('board-title').scrollIntoView({block:'start',behavior:'instant'})");
      await capture('home-board-mobile-360');
    }
  }
  report('320, 360 and 390 px widths fit the board and place panel');

  await load(360, 760, true);
  assert.ok(await evaluate("matchMedia('(pointer: coarse)').matches"));
  assert.equal(await touchGesture('b1', 'c3'), false);
  assert.equal(await position(), 'b1');
  // A swipe may scroll the page. Start the tap scenario on a fresh document.
  await load(360, 760, true);
  await touchGesture('b1', 'b1');
  await until(async () => await dots() === 3);
  await touchGesture('c3', 'c3');
  await until(async () => await position() === 'c3');
  report('mobile dragging stays inactive and two taps move the knight');

  await load(390, 760, true);
  await click(square('e3'));
  await call('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
  assert.equal(await evaluate("getComputedStyle(document.getElementById('knight')).transitionDuration"), '0s');
  await click('#travel-to');
  await until(async () => await position() === 'e3');
  await click('#page-open');
  await until(() => evaluate("location.pathname === '/portfolio/'"));
  report('reduced motion completes a route and only the page link navigates');

  await call('Network.setBlockedURLs', { urls: ['*://*/home/app.js'] });
  await navigate('/?module=blocked');
  await until(() => evaluate("location.search === '?module=blocked' && document.readyState === 'complete'"));
  assert.ok(await evaluate("document.getElementById('board-section').hidden"));
  assert.deepEqual(await evaluate("[...document.querySelectorAll('.destination-card')].map(a => a.getAttribute('href'))"), destinations.map(([, url]) => url));
  report('all static destination links remain available with the home module blocked');

  assert.deepEqual(exceptions, [], 'Uncaught browser errors');
  assert.deepEqual(failedResponses, [], 'Failed local resources');
  await writeFile(join(output, 'browser-results.json'), JSON.stringify({ passed: reports }, null, 2));
  await call('Browser.close').catch(() => {});
} catch (error) {
  await writeFile(join(output, 'browser-results.json'), JSON.stringify({ passed: reports, error: error.stack, launchErrors: launchErrors.slice(-3000) }, null, 2));
  throw error;
} finally {
  socket?.close();
  child.kill();
}
