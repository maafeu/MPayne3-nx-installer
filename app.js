// renut_nx_ultimate_installer: the page. The player chooses their disc image (lib/xiso.js) or the folder the game was
// extracted to, and the DLC packages if the port takes them; worker.js makes the Switch package from them (the shaders,
// the LZ4-packed files: lib/install.js) and sw.js serves it as a download. Everything game-specific comes from
// game.json and release/manifest.json.
// MPayne3-nx-installer (2026-12-05): a second disc for a two-disc game (game.json "disc2"), and the steps numbered as
// shown.
// From rr6-nx-installer's and kameo-nx-installer's app.js (bejeweled3-nx-installer's, ChanseyIsTheBest;
// nfsmw-nx-installer's download flow, StevensND; GPL-3.0).
import { listXiso } from './lib/xiso.js';

const $ = (id) => document.getElementById(id);
const folderInput = $('folder'), isoInput = $('iso'), chosen = $('chosen'), detected = $('detected');
const folder2Input = $('folder2'), iso2Input = $('iso2'), chosen2 = $('chosen2'), detected2 = $('detected2');
const dlcInput = $('dlc'), dlcFolderInput = $('dlc-folder'), dlcChosen = $('dlc-chosen'), dlcDetected = $('dlc-detected');
const create = $('create'), compileBox = $('compile'), bar = $('bar'), logBox = $('log');
const manifest = fetch('./release/manifest.json').then((r) => r.json());
const game = fetch('./game.json').then((r) => r.json());
let entries = null;
let entries2 = null;  // disc 2's, when game.json has "disc2"
let gameConfig = null;
let dlc = [];  // [{ path (under dlc/), size, file }]
let busy = false;
let downloadFrame = null;

// the texts of game.json (trusted: the port's own file, as the page's HTML is)
game.then((g) => {
  document.title = `${g.package} web installer`;
  for (const el of document.querySelectorAll('[data-game]')) el.textContent = g[el.dataset.game];
  for (const el of document.querySelectorAll('[data-text]')) el.innerHTML = g.texts?.[el.dataset.text] || '';
  gameConfig = g;
  $('dlc-step').hidden = !g.dlc;
  $('disc2-step').hidden = !g.disc2;
  $('compile-row').hidden = !g.shaders;
  $('lz4-note').hidden = !(g.lz4 || []).length;
  $('lz4-older').hidden = !(g.lz4 || []).length;
  let step = 0;
  for (const h of document.querySelectorAll('h2[data-step]')) {
    if (!h.closest('section').hidden) h.textContent = `${++step}. ${h.textContent}`;
  }
  create.textContent = `Create ${g.package}.zip`;
  manifest.then((m) => { $('version').textContent = `version ${m.version}`; });
});

function log(text, error = false) {
  const line = document.createElement('div');
  line.textContent = text;
  if (error) line.className = 'error';
  logBox.appendChild(line);
  logBox.scrollTop = logBox.scrollHeight;
}

function formatSize(bytes) {
  return bytes >= 1 << 30 ? `${(bytes / (1 << 30)).toFixed(2)} GB` : `${(bytes / (1 << 20)).toFixed(0)} MB`;
}

async function sha256(blob) {
  const d = new Uint8Array(await crypto.subtle.digest('SHA-256', await blob.arrayBuffer()));
  return Array.from(d, (b) => b.toString(16).padStart(2, '0')).join('');
}

function show(state, text, box = detected) {
  box.hidden = false;
  box.className = `detected ${state}`;
  box.textContent = text;
}

function updateCreate() {
  create.disabled = busy || !entries || (!!gameConfig?.disc2 && !entries2);
}

// the files of `needs` (game.json: regular expressions) that the list does not have
function missingOf(needs, list) {
  return (needs || []).filter((p) => !list.some((e) => new RegExp(`^(?:${p})$`, 'i').test(e.path)));
}

// list: [{ path (in the game), size, file, offset (in a disc image) }]
async function choose(list, what) {
  entries = null;
  updateCreate();
  const g = await game;
  const total = list.reduce((n, e) => n + e.size, 0);
  chosen.textContent = `${what}: ${list.length} files, ${formatSize(total)}`;
  const xex = list.find((e) => e.path.toLowerCase() === 'default.xex');
  if (!xex) {
    show('bad', 'No default.xex: choose the folder the game disc was extracted to, or the disc image.');
    return;
  }
  // MPayne3-nx-installer (2026-12-23): disc 2 chosen as disc 1 has a default.xex no release lists: say what it is
  if (g.disc2?.needs?.length && !missingOf(g.disc2.needs, list).length && missingOf(g.needs, list).length) {
    show('bad', 'This is disc 2. Choose disc 1 here, and disc 2 in the next step.');
    return;
  }
  show('', 'Checking default.xex...');
  const blob = xex.offset === undefined ? xex.file : xex.file.slice(xex.offset, xex.offset + xex.size);
  const hash = await sha256(blob);
  const build = (await manifest).builds.find((b) => b.xex_sha256 === hash);
  if (!build) {
    show('bad', `This default.xex is not one this release supports. Its SHA-256: ${hash}`);
    return;
  }
  const missing = missingOf(g.needs, list);
  if (missing.length) {
    show('bad', `Files are missing (${missing.map((p) => p.replace(/\\/g, '')).join(', ')}): choose the whole extracted game.`);
    return;
  }
  show('good', `${g.title} (${build.edition}), supported.`);
  entries = list;
  updateCreate();
}

// Disc 2 (game.json "disc2"): its files go to switch/<package>/<disc2.folder>/ as they are. It is checked by the files
// it needs (disc2.needs: a marker file only disc 2 has), not by its default.xex (which differs from disc 1's).
async function chooseDisc2(list, what) {
  entries2 = null;
  updateCreate();
  const g = await game;
  const total = list.reduce((n, e) => n + e.size, 0);
  chosen2.textContent = `${what}: ${list.length} files, ${formatSize(total)}`;
  const missing = missingOf(g.disc2.needs, list);
  if (missing.length) {
    show('bad', `This is not the whole of disc 2 (missing: ${missing.map((p) => p.replace(/\\/g, '')).join(', ')}).`, detected2);
    return;
  }
  show('good', `Disc 2 of ${g.title}: it will go to switch/${g.package}/${g.disc2.folder}/.`, detected2);
  entries2 = list;
  updateCreate();
}

// The DLC: Xbox 360 packages ("LIVE", "PIRS" or "CON "), copied whole to switch/<package>/dlc/; the game installs them.
async function chooseDlc(list) {
  dlc = [];
  const g = await game;
  if (!list.length) {
    dlcChosen.textContent = 'None.';
    dlcDetected.hidden = true;
    return;
  }
  const kept = [];
  let skipped = 0;
  for (const e of list) {
    const magic = String.fromCharCode(...new Uint8Array(await e.file.slice(0, 4).arrayBuffer()));
    if (e.size >= 0x1000 && (magic === 'LIVE' || magic === 'PIRS' || magic === 'CON ')) kept.push(e);
    else skipped++;
  }
  const total = kept.reduce((n, e) => n + e.size, 0);
  dlcChosen.textContent = `${kept.length} package${kept.length === 1 ? '' : 's'}, ${formatSize(total)}` +
    (skipped ? ` (${skipped} other file${skipped === 1 ? '' : 's'} left out)` : '');
  if (!kept.length) {
    show('bad', 'None of these is an Xbox 360 package.', dlcDetected);
    return;
  }
  show('good', `${kept.length} DLC package${kept.length === 1 ? '' : 's'} will go to switch/${g.package}/dlc/.`, dlcDetected);
  dlc = kept;
}

dlcInput.addEventListener('change', async (event) => {
  const files = [...event.target.files];
  event.target.value = '';
  await chooseDlc(files.map((file) => ({ path: file.name, size: file.size, file })));
});

dlcFolderInput.addEventListener('change', async (event) => {
  const files = [...event.target.files];
  event.target.value = '';
  // the paths inside the chosen folder (its own name dropped): the game walks into subfolders of dlc/
  await chooseDlc(files.map((file) => ({ path: file.webkitRelativePath.split('/').slice(1).join('/'), size: file.size, file })));
});

folderInput.addEventListener('change', async (event) => {
  const files = [...event.target.files];
  event.target.value = '';
  if (!files.length) return;
  // the paths inside the chosen folder (its own name dropped)
  await choose(files.map((file) => ({ path: file.webkitRelativePath.split('/').slice(1).join('/'), size: file.size, file })),
               files[0].webkitRelativePath.split('/')[0]);
});

isoInput.addEventListener('change', async (event) => {
  const [file] = event.target.files;
  event.target.value = '';
  if (!file) return;
  const read = async (offset, length) => new Uint8Array(await file.slice(offset, offset + length).arrayBuffer());
  try {
    const files = await listXiso(read, file.size);
    if (!files) {
      entries = null;
      updateCreate();
      show('bad', `${file.name} is not an Xbox 360 disc image.`);
      return;
    }
    await choose(files.map((f) => ({ path: f.path, size: f.size, file, offset: f.offset })), file.name);
  } catch (error) {
    show('bad', error.message);
  }
});

folder2Input.addEventListener('change', async (event) => {
  const files = [...event.target.files];
  event.target.value = '';
  if (!files.length) return;
  await chooseDisc2(files.map((file) => ({ path: file.webkitRelativePath.split('/').slice(1).join('/'), size: file.size, file })),
                    files[0].webkitRelativePath.split('/')[0]);
});

iso2Input.addEventListener('change', async (event) => {
  const [file] = event.target.files;
  event.target.value = '';
  if (!file) return;
  const read = async (offset, length) => new Uint8Array(await file.slice(offset, offset + length).arrayBuffer());
  try {
    const files = await listXiso(read, file.size);
    if (!files) {
      entries2 = null;
      updateCreate();
      show('bad', `${file.name} is not an Xbox 360 disc image.`, detected2);
      return;
    }
    await chooseDisc2(files.map((f) => ({ path: f.path, size: f.size, file, offset: f.offset })), file.name);
  } catch (error) {
    show('bad', error.message, detected2);
  }
});

// The zip is served by sw.js as a normal browser download, streamed while it is being made.
async function downloadHelper() {
  if (!('serviceWorker' in navigator)) throw new Error('this browser cannot stream a download (no service workers)');
  await navigator.serviceWorker.register('./sw.js', { updateViaCache: 'none' });
  const registration = await navigator.serviceWorker.ready;
  if (!navigator.serviceWorker.controller) {
    const claimed = new Promise((resolve) => navigator.serviceWorker.addEventListener('controllerchange', resolve, { once: true }));
    registration.active.postMessage({ type: 'claim' });
    await claimed;
  }
  return navigator.serviceWorker.controller;
}
const helper = downloadHelper();
helper.catch(() => {});

create.addEventListener('click', async () => {
  if (!entries || busy || (gameConfig?.disc2 && !entries2)) return;
  let controller;
  try {
    controller = await helper;
  } catch (error) {
    log(`Error: ${error.message}`, true);
    return;
  }
  const zipName = `${(await game).package}.zip`;
  busy = true;
  create.disabled = true;
  bar.hidden = false;
  bar.value = 0;
  logBox.textContent = '';
  const channel = new MessageChannel();
  const keepAlive = setInterval(() => controller.postMessage({ type: 'ping' }), 10000);
  const worker = new Worker('./worker.js', { type: 'module' });
  const finish = () => {
    clearInterval(keepAlive);
    worker.terminate();
    busy = false;
    updateCreate();
  };
  worker.onmessage = async ({ data }) => {
    if (data.type === 'log') {
      log(data.text);
    } else if (data.type === 'progress') {
      bar.value = data.fraction;
    } else if (data.type === 'start') {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
      const ack = new MessageChannel();
      const registered = new Promise((resolve) => (ack.port1.onmessage = resolve));
      controller.postMessage({ type: 'download', id, filename: zipName, size: null }, [channel.port2, ack.port2]);
      await registered;
      // a hidden frame opens the download: its request is a navigation, which always reaches the service worker
      downloadFrame?.remove();
      downloadFrame = document.createElement('iframe');
      downloadFrame.hidden = true;
      downloadFrame.src = `./download/${id}/${zipName}`;
      document.body.appendChild(downloadFrame);
      log(`Download started: ${zipName}, about ${formatSize(data.estimate)}. Keep this page open until it finishes.`);
    } else if (data.type === 'done') {
      bar.value = 1;
      log(`Finished in ${data.seconds} s: ${zipName} is ${formatSize(data.size)}.`);
      finish();
    } else if (data.type === 'error') {
      log(`Error: ${data.message}`, true);
      finish();
    }
  };
  worker.onerror = (event) => {
    log(`Error: ${event.message}`, true);
    finish();
  };
  worker.postMessage({ entries, disc2: entries2 || [], dlc, compile: compileBox.checked, port: channel.port1 }, [channel.port1]);
});
