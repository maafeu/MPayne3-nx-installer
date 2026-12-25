// MPayne3-nx-installer (2026-12-23): the real page (index.html, app.js, worker.js, sw.js) in a browser of this PC, used as a
// player uses it: the disc images in its file fields, the Create button, the browser's own download. test/browser.html
// tests the worker only, with the game read over HTTP.
//   node test/page_node.mjs <browser.exe> <disc 1 .iso> <disc 2 .iso> <empty work folder> [--check-only] [--no-compile] [--port=8194] [--url=<page>]
// --url tests a page that is served already (the published one) in place of this folder's own.
// The browser (Edge or Chrome) runs without a window, with a new profile in the work folder, and is driven over its DevTools
// port on 127.0.0.1; nothing of the user's own browser is touched. The zip goes to <work folder>/download, for
// test/check_zip.py. First the wrong choices: a file that is no image, the discs in each other's places (the page must say so
// and keep the button off). --check-only stops after them and the right ones.
// The zip is game data: never commit or share it.
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const [exe, iso1, iso2, work] = process.argv.slice(2).filter((a) => !a.startsWith('--')).map((p) => path.resolve(p));
const flag = (k) => process.argv.includes(`--${k}`);
const port = Number((process.argv.find((a) => a.startsWith('--port=')) || '--port=8194').slice(7));
if (!work) {
  console.error('usage: node test/page_node.mjs <browser.exe> <disc 1 .iso> <disc 2 .iso> <empty work folder> [--check-only] [--no-compile] [--port=8194]');
  process.exit(2);
}
const T0 = performance.now();
const say = (t) => console.log(`[${((performance.now() - T0) / 1000).toFixed(0).padStart(4)} s] ${t}`);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const profile = path.join(work, 'profile'), download = path.join(work, 'download');
fs.mkdirSync(profile, { recursive: true });
fs.mkdirSync(download, { recursive: true });

const url = (process.argv.find((a) => a.startsWith('--url=')) || `--url=http://127.0.0.1:${port}/`).slice(6);
const server = process.argv.some((a) => a.startsWith('--url=')) ? null
  : spawn('python', [path.join(root, 'serve.py'), String(port), root], { stdio: 'ignore' });
const browser = spawn(exe, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--no-first-run',
                            '--no-default-browser-check', '--disable-extensions', '--disable-sync', 'about:blank'], { stdio: 'ignore' });
let socket = null;
async function stop(code) {
  try { await send('Browser.close'); } catch { browser.kill(); }
  server?.kill();
  await sleep(500);
  process.exit(code);
}

let nextId = 1;
const waiting = new Map(), listeners = [];
function send(method, params = {}, sessionId = undefined) {
  if (!socket) return Promise.reject(new Error('not connected'));
  return new Promise((resolve, reject) => {
    const id = nextId++;
    waiting.set(id, { resolve, reject, method });
    socket.send(JSON.stringify({ id, method, params, sessionId }));
  });
}

async function main() {
  const portFile = path.join(profile, 'DevToolsActivePort');
  for (let i = 0; i < 100 && !fs.existsSync(portFile); ++i) await sleep(100);
  await sleep(200);
  const [debugPort, debugPath] = fs.readFileSync(portFile, 'utf8').split('\n').map((l) => l.trim());
  socket = new WebSocket(`ws://127.0.0.1:${debugPort}${debugPath}`);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = () => reject(new Error('no DevTools connection')); });
  socket.onmessage = ({ data }) => {
    const m = JSON.parse(data);
    if (m.id) {
      const w = waiting.get(m.id);
      waiting.delete(m.id);
      if (m.error) w.reject(new Error(`${w.method}: ${m.error.message}`)); else w.resolve(m.result);
    } else for (const l of listeners) l(m);
  };
  say(`browser: ${(await send('Browser.getVersion')).product}`);
  await send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: download, eventsEnabled: true });
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const page = (method, params) => send(method, params, sessionId);
  const downloads = new Map();
  listeners.push((m) => {
    if (m.method === 'Browser.downloadWillBegin') { downloads.set(m.params.guid, { name: m.params.suggestedFilename, state: 'inProgress', bytes: 0 }); say(`download begins: ${m.params.suggestedFilename}`); }
    if (m.method === 'Browser.downloadProgress' && downloads.has(m.params.guid)) Object.assign(downloads.get(m.params.guid), { state: m.params.state, bytes: m.params.receivedBytes });
    if (m.method === 'Runtime.exceptionThrown') say(`PAGE EXCEPTION: ${m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text}`);
    if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') say(`console error: ${m.params.args.map((a) => a.value ?? a.description).join(' ')}`);
  });
  await page('Runtime.enable');
  await page('Page.enable');
  await page('DOM.enable');
  const evaluate = async (expression, userGesture = false) => {
    const r = await page('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true, userGesture });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  for (let i = 0; ; ++i) {  // the server may still be starting
    if (await fetch(new URL('game.json', url)).then((r) => r.ok, () => false)) break;
    if (i > 50) throw new Error('serve.py does not answer');
    await sleep(100);
  }
  await page('Page.navigate', { url });
  for (let i = 0; i < 100 && !(await evaluate(`document.readyState === 'complete' && !!document.getElementById('version')?.textContent`)); ++i) await sleep(100);
  say(`page: ${await evaluate('document.title')}, ${await evaluate(`document.getElementById('version').textContent`)}`);

  // the steps the player sees: the DLC's only when game.json has "dlc"
  const steps = await evaluate(`[...document.querySelectorAll('h2[data-step]')].filter((h) => h.offsetHeight).map((h) => h.textContent)`);
  const wantDlc = JSON.parse(fs.readFileSync(path.join(root, 'game.json'), 'utf8')).dlc === true;
  const stepsRight = steps.some((t) => /DLC/.test(t)) === wantDlc && steps.every((t, i) => t.startsWith(`${i + 1}. `));
  say(`${stepsRight ? 'ok  ' : 'FAIL'} steps: ${steps.join(' | ')}`);

  // a file in one of the page's fields, and what the page then says
  const choose = async (field, file, box) => {
    await evaluate(`document.getElementById('${box}').hidden = true`);
    const { result } = await page('Runtime.evaluate', { expression: `document.getElementById('${field}')` });
    await page('DOM.setFileInputFiles', { files: [file], objectId: result.objectId });
    let state;
    for (let i = 0; i < 300; ++i) {
      await sleep(100);
      state = await evaluate(`(() => { const d = document.getElementById('${box}'); return { hidden: d.hidden, kind: d.className, text: d.textContent, off: document.getElementById('create').disabled }; })()`);
      if (!state.hidden && /good|bad/.test(state.kind)) break;
    }
    return state;
  };
  let wrong = stepsRight ? 0 : 1;
  const expect = (what, state, kind, off, text) => {
    const ok = state.kind.includes(kind) && state.off === off && text.test(state.text);
    if (!ok) wrong++;
    say(`${ok ? 'ok  ' : 'FAIL'} ${what}: "${state.text}", button ${state.off ? 'off' : 'on'}`);
  };
  const noImage = path.join(work, 'no_image.iso');
  fs.writeFileSync(noImage, Buffer.alloc(1 << 20));
  expect('no image as disc 1', await choose('iso', noImage, 'detected'), 'bad', true, /not an Xbox 360 disc image/);
  expect('disc 2 as disc 1', await choose('iso', iso2, 'detected'), 'bad', true, /^This is disc 2[.] Choose disc 1 here/);
  expect('disc 1 as disc 2', await choose('iso2', iso1, 'detected2'), 'bad', true, /not the whole of disc 2/);
  expect('disc 1', await choose('iso', iso1, 'detected'), 'good', true, /supported/);
  expect('no image as disc 2', await choose('iso2', noImage, 'detected2'), 'bad', true, /not an Xbox 360 disc image/);
  expect('disc 2', await choose('iso2', iso2, 'detected2'), 'good', false, /Disc 2 of/);
  say(`chosen: ${await evaluate(`document.getElementById('chosen').textContent + ' | ' + document.getElementById('chosen2').textContent`)}`);
  if (wrong || flag('check-only')) return wrong ? 1 : 0;

  if (flag('no-compile')) await evaluate(`document.getElementById('compile').click()`, true);
  await evaluate(`document.getElementById('create').click()`, true);
  let shown = 0, last = 0, end = '';
  for (;;) {
    await sleep(1000);
    const s = await evaluate(`({ lines: [...document.querySelectorAll('#log > div')].map((d) => (d.className === 'error' ? 'ERROR ' : '') + d.textContent), at: document.getElementById('bar').value, off: document.getElementById('create').disabled })`);
    for (; shown < s.lines.length; ++shown) say(`page: ${s.lines[shown]}`);
    const d = [...downloads.values()][0];
    if (performance.now() - last > 30000) { last = performance.now(); say(`${(100 * s.at).toFixed(0)} %${d ? `, ${(d.bytes / 1e9).toFixed(2)} GB downloaded` : ''}`); }
    if (s.lines.some((l) => l.startsWith('ERROR'))) { end = 'the page reports an error'; break; }
    if (d && d.state === 'canceled') { end = 'the download was cancelled'; break; }
    if (d && d.state === 'completed' && !s.off) break;
  }
  const shot = await page('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true });
  fs.writeFileSync(path.join(work, 'page.png'), Buffer.from(shot.data, 'base64'));
  for (const f of fs.readdirSync(download)) say(`${f}: ${fs.statSync(path.join(download, f)).size.toLocaleString('en')} bytes`);
  say(end ? `FAILED: ${end}` : 'DONE');
  return end ? 1 : 0;
}

main().then(stop, (e) => { say(`FAILED: ${e.stack || e.message}`); return stop(1); });
