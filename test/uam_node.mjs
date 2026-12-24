// MPayne3-nx-installer (2026-12-23): the page's shader compiler (wasm/uam) over a folder of GLSL, for a comparison with
// the port's native uam (built from the same app/thirdparty/uam): each shader's DKSH as one file.
//   node test/uam_node.mjs <glsl folder> <out folder> [--threads=N]
// Input and output are game data: never commit or share them.
import fs from 'node:fs';
import path from 'node:path';
import { availableParallelism } from 'node:os';
import { Worker } from 'node:worker_threads';
import { fileURLToPath } from 'node:url';
import { uamCompile, workerPool } from '../lib/pool.js';

const here = path.dirname(fileURLToPath(import.meta.url));
const [src, out] = process.argv.slice(2).filter((a) => !a.startsWith('--'));
if (!out) { console.error('usage: node test/uam_node.mjs <glsl folder> <out folder> [--threads=N]'); process.exit(2); }
const threads = Number((process.argv.find((a) => a.startsWith('--threads=')) || `--threads=${Math.max(1, availableParallelism() - 2)}`).slice(10));
fs.mkdirSync(out, { recursive: true });
const workers = await Promise.all(Array.from({ length: threads }, async () => {
  const w = new Worker(path.join(here, 'uam_worker_node.mjs'));
  await new Promise((resolve, reject) => { w.once('message', resolve); w.once('error', reject); });
  return { post: (m, t) => w.postMessage(m, t), onMessage: (cb) => w.on('message', cb) };
}));
const compile = uamCompile(workerPool(workers));
const names = fs.readdirSync(src).filter((n) => /^(vs|ps)_[0-9A-F]{16}\.glsl$/.test(n)).sort();
const t0 = performance.now();
let ok = 0;
const failed = [];
await Promise.all(names.map(async (n) => {
  const r = await compile(n.startsWith('ps_') ? 4 : 0, fs.readFileSync(path.join(src, n), 'utf8'));
  if (r.dksh) { fs.writeFileSync(path.join(out, n.replace(/\.glsl$/, '.dksh')), r.dksh); ok++; } else failed.push(`${n}: ${r.error.trim().slice(0, 120)}`);
}));
console.log(`${names.length} shaders in ${((performance.now() - t0) / 1000).toFixed(0)} s on ${threads} threads: ${ok} compiled, ${failed.length} failed`);
failed.slice(0, 10).forEach((f) => console.log('  ' + f));
process.exit(0);
