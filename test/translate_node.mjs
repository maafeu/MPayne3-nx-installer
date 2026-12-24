// MPayne3-nx-installer (2026-12-23): the page's translator (wasm/renut_hlsl) over a port's dumped containers, in Node:
// the same file test/translate.html makes in a browser, for test/check_translate.py.
//   node test/translate_node.mjs <port's out/renut_shader_dump> <out file>
// Its output is game data: never commit or share it.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const [dump, out] = process.argv.slice(2);
if (!out) { console.error('usage: node test/translate_node.mjs <shader dump> <out file>'); process.exit(2); }
const tr = await (await import(pathToFileURL(path.join(root, 'wasm', 'renut_hlsl.mjs')).href)).default({ print: () => {}, printErr: () => {} });
tr.FS.writeFile('/shader_common.h', fs.readFileSync(path.join(root, 'release', 'shader_common.h')));
const names = fs.readdirSync(dump).filter((n) => n.endsWith('.bin')).sort();
const fd = fs.openSync(out, 'w');
let made = 0;
for (let b = 0; b * 400 < names.length; ++b) {  // lib/build.js's batches
  const inDir = `/in${b}`, outDir = `/out${b}`;
  tr.FS.mkdir(inDir);
  names.slice(b * 400, (b + 1) * 400).forEach((n, i) => tr.FS.writeFile(`${inDir}/${i}.bin`, fs.readFileSync(path.join(dump, n))));
  tr.callMain([inDir, outDir, '/shader_common.h']);
  for (const n of tr.FS.readdir(outDir).filter((f) => f !== '.' && f !== '..')) {
    const name = Buffer.from(n), data = tr.FS.readFile(`${outDir}/${n}`);
    const head = Buffer.alloc(2 + name.length + 4);  // u16 name length, the name, u32 size, the bytes
    head.writeUInt16LE(name.length, 0); name.copy(head, 2); head.writeUInt32LE(data.length, 2 + name.length);
    fs.writeSync(fd, head); fs.writeSync(fd, data);
    if (n.endsWith('.hlsl')) made++;
    tr.FS.unlink(`${outDir}/${n}`);
  }
  tr.FS.readdir(inDir).filter((f) => f !== '.' && f !== '..').forEach((f) => tr.FS.unlink(`${inDir}/${f}`));
}
fs.closeSync(fd);
console.log(`${names.length} containers, ${made} translated -> ${out}`);
process.exit(0);
