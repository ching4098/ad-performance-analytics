import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const [port, out, width, height] = process.argv.slice(2);

async function pageTarget() {
  for (let i = 0; i < 150; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = list.find((t) => t.type === 'page' && !t.url.startsWith('about:'));
      if (page) return page;
    } catch {}
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error('no page target');
}

const page = await pageTarget();
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let nextId = 0;
const pending = new Map();
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  if (message.id && pending.has(message.id)) {
    pending.get(message.id)(message);
    pending.delete(message.id);
  }
};
const send = (method, params = {}) =>
  new Promise((resolve) => {
    const id = ++nextId;
    pending.set(id, resolve);
    ws.send(JSON.stringify({ id, method, params }));
  });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const evaluate = async (expression) => { const r = await send("Runtime.evaluate", { expression, returnByValue: true }); if (r.result.exceptionDetails) console.error(JSON.stringify(r.result.exceptionDetails).slice(0, 400)); return r.result.result.value; };

await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: +width, height: +height, deviceScaleFactor: 1, mobile: false });

await evaluate(`(() => {
  const dot = document.createElement('div');
  dot.id = 'demo-cursor';
  dot.style.cssText = 'position:fixed;left:0;top:0;width:18px;height:18px;margin:-3px 0 0 -3px;border-radius:50%;background:rgba(255,255,255,.9);border:2px solid #111;box-shadow:0 0 6px rgba(0,0,0,.5);pointer-events:none;z-index:2147483647;transition:transform .45s ease';
  dot.style.transform = 'translate(1100px,60px)';
  document.body.appendChild(dot);
})()`);

rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });
const frames = [];
ws.addEventListener('message', (event) => {
  const message = JSON.parse(event.data);
  if (message.method !== 'Page.screencastFrame') return;
  frames.push({ at: message.params.metadata.timestamp * 1000, data: message.params.data });
  send('Page.screencastFrameAck', { sessionId: message.params.sessionId });
});

async function center(text) {
  let box = null;
  for (let i = 0; i < 100 && !box; i++) {
    box = await look(text);
    if (!box) await sleep(300);
  }
  if (!box) throw new Error(`no button ${text}`);
  return box;
}

async function look(text) {
  return evaluate(`(() => {
    const wanted = ${JSON.stringify(text)};
    const hit = [...document.querySelectorAll('button')].find((b) => b.innerText.trim().split(String.fromCharCode(10))[0] === wanted);
    if (!hit) return null;
    const r = hit.getBoundingClientRect();
    return { x: r.x + Math.min(r.width / 2, 120), y: r.y + r.height / 2 };
  })()`);
}

async function moveTo({ x, y }) {
  await evaluate(`document.getElementById('demo-cursor').style.transform = 'translate(${x}px,${y}px)'`);
  await sleep(500);
  await send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y });
}

async function click(text, after = 2000) {
  const spot = await center(text);
  await moveTo(spot);
  await sleep(250);
  await send('Input.dispatchMouseEvent', { type: 'mousePressed', x: spot.x, y: spot.y, button: 'left', clickCount: 1 });
  await send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: spot.x, y: spot.y, button: 'left', clickCount: 1 });
  for (let i = 0; i < 40; i++) {
    await sleep(250);
    if (!(await evaluate("document.body.innerText.includes('Waiting to update the answer')"))) break;
  }
  await sleep(after);
}

await center('Brand 46695883');
await sleep(1500);
await send('Page.startScreencast', { format: 'png', everyNthFrame: 1 });
await sleep(2500);
await click('Brand 09113a73', 3500);
await click('Overview', 1500);
await click('Brief', 4000);
await click('Changes', 3500);
await click('Data', 1500);
for (let i = 0; i < 5; i++) {
  await send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: 700, y: 500, deltaX: 0, deltaY: 90 });
  await sleep(350);
}
await sleep(2500);
await send('Page.stopScreencast');

frames.sort((a, b) => a.at - b.at);
const durations = frames.map((f, i) => Math.max(20, Math.round((frames[i + 1]?.at ?? f.at + 500) - f.at)));
frames.forEach((f, i) => writeFileSync(join(out, `${String(i).padStart(4, '0')}.png`), Buffer.from(f.data, 'base64')));
writeFileSync(join(out, 'durations.json'), JSON.stringify(durations));
ws.close();
