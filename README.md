# MPayne3-nx-installer

The web installer page of MPayne3-nx (Max Payne 3, Xbox 360, on the Nintendo Switch), made from
renut_nx_ultimate_installer (below). It builds the Switch package from the player's own two discs, in their browser.
**Not released yet** (2026-12-16): see "State" below.

What differs from the template:

- **Two discs** (`game.json` `"disc2"`): a second step takes disc 2 (an `.iso` or its folder, told from disc 1 by
  `common/disc2.txt`), and its files go to `switch/MPayne3/disc2/` as they are (lib/install.js, app.js, index.html).
  serve.py `--test-disc2 <folder>` and test/browser.html pass it in tests; `test/check_zip.py --disc2 <folder>` checks
  it.
- **The shaders' records**: 3,795 of the port's 3,829 shaders are in the effect files (.fxc) of disc 1's `common.rpf`,
  each a raw deflate stream. MPayne3-nx's `tools/mpayne3_shader_files.py` writes the records (224 of them, 2.41 MB to
  read); the page decodes them with the new `"deflate"` coding (`DecompressionStream('deflate-raw')`, lib/sources.js).
  The archive's encrypted table of contents is read only by that tool, on the PC: the records hold offsets and
  hashes, so the page needs no key.
- **default.xex scanned at every offset**: 23 of the 34 shaders there do not start at a multiple of 4
  (lib/sources.js `imageContainers`, tools/make_release.py).
- Nothing is packed with LZ4 (`"lz4": []`): the archives are compressed inside already, packing saves about 8 %, and
  every read would pay a decode on the console's CPU (MPayne3-nx docs/MPayne3-notes.md, "Media").
- py/ and release/shader_common.h are the port's (`python tools/sync_from_base.py --base <MPayne3-nx>`).
- The icon is the port's cover art.

## State

- **The WebAssembly translator and uam must be rebuilt from MPayne3-nx** before a release: wasm/renut_hlsl and wasm/uam
  are the template's, built from an older base. The port's translator (the base's of 2026-12-01: ports 416 and 417,
  asura-nx's vertex inputs) emits code the template's does not, and release/shader_common.h is already the port's.
  That needs Emscripten 6.0.11 (`wasm/src/*/build_wasm_*.sh`), and test/full_node.mjs needs Node: neither is on the PC
  this was prepared on, and downloading them is the owner's decision. Measured (2026-12-05, test/translate.html and
  test/check_translate.py over all 3,829 shaders): the template's translator writes HLSL that differs from the port's
  in 2,611 of them (the port's translator samples with `tfetch2DLevel` / `tfetch2DBias` where the template's writes
  `tfetch2D` / `tfetch2DLevel`); the shader table's numbers are the same for all 3,823 the port keeps. After the
  rebuild, the same check must say "OK".
- **vendor/pyodide/python_stdlib.zip is missing** (Pyodide 0.27.7's standard library). The template's `*.zip` ignore
  rule left it out, so the template has none either, and the GLSL workers do not start without it (the page stops at
  "Making the GLSL" with "./glsl_worker.js: undefined"). It must be the 0.27.7 release's file, the same as the rest of
  vendor/pyodide/: another download for the owner to decide. .gitignore now keeps it.
- What the two downloads are (sizes from the servers' headers, 2026-12-16; nothing downloaded):
  `python_stdlib.zip` of Pyodide 0.27.7 (https://cdn.jsdelivr.net/pyodide/v0.27.7/full/python_stdlib.zip, 2.4 MB), and
  Emscripten 6.0.11 for Windows (storage.googleapis.com/webassembly/emscripten-releases-builds, 700 MB, with the Python
  and Node its emsdk brings).
- **The release NRO**: MPayne3-nx built with `-DBANJO_RENUT_RELEASE_SHADERS=ON` (tools/build_switch_release.bat), then
  `python tools/make_release.py --port <MPayne3-nx> --nro <its NRO> --game <disc 1> --records
  <MPayne3-nx>/out/mpayne3_shader_files.json --pipeline-list <the console's pipeline_list.bin> --variants
  <MPayne3-nx>/out/walk/v_final.txt --version 1.0.0`.
  Done on 2026-12-16 with MPayne3-nx's build of that day (release/ holds the files; they are not in git yet, because
  the port is still getting faster and each NRO is 53 MB packed): no game shader in the NRO (none of the port's 3,829
  containers, no container that parses), no path or address of a person in its text but the author's GitHub name in the
  NACP and a font designer's address in a font's licence. 14,666 shader variants (every one the console's tour of
  the chapters asked for, and one general variant a shader, which the game draws with while a missing one is
  compiled) and the 4,609 pipeline records of that tour. The PC's uam compiled 1,131 of them in about 35 s on 8 threads.
- **Made again on 2026-12-17** from MPayne3-nx's commit 8564ab27 (release NRO md5 9bf93756), with the console's pipeline list of that
  day. py/deko3d_glsl_opt.py has the port's new pass `mulchain`: uam lost a factor of 4 in one shader and every glow was
  teal; the pass writes that shader so that this page's uam, built before the fix, compiles it right as well. This
  release NRO ran in Ryujinx with the port's own deko3d_glsl.bin beside it: the airport and the pier look right.
- **The release NRO has run** (2026-12-16): on the console it starts and plays without a fault but draws no game picture,
  as it has no shaders of its own (nothing was put beside it: the card's tools cannot delete a file again); in Ryujinx,
  with the port's own `deko3d_glsl.bin` (version 1) beside it and the console's settings, the opening, the jungle and the
  nightclub look right. Not yet run with a file made by this page.
- **The NRO is over GitHub's 100 MB** (111.9 MB), so make_release.py writes it as `MPayne3.nro.gz` (52.7 MB) with
  `"nro_packed"` in the manifest, and the page unpacks it and checks the NRO's own SHA-256 (lib/install.js
  `releaseNro`). Checked in a browser on 2026-12-16: unpacked and right in 0.4 s; a wrong hash is refused.
- **Tested so far** (PC, a Chromium browser, 2026-12-05): test/sources.html, the page's own shader search over disc 1
  served by `serve.py --test-files`, found 3,829 of the 3,829 shaders in 0.7 s; a two-disc zip from test/browser.html
  (a scratch copy with the shaders off and a dummy NRO, three files of each disc) passed `test/check_zip.py --disc2`.
  The page's console shows "An unknown error occurred when fetching the script" on load; the template's own page shows
  it too. make_release.py takes the records (3,829 shaders: 34 in default.xex, 3,795 in 224 records), and the page's
  translator runs over all of them in 22 s (test/translate.html).
- Not published. Before publishing: no game data in release/ (the NRO of a release build carries no game shader; the
  manifest holds hashes and offsets only) and no personal details.

# renut_nx_ultimate_installer

The web installer for ports made from the ultimate base ([renut_nx_ultimate_base](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base)).
A port forks it, edits `game.json` (and the page's colours and `icon.png`), fills `release/` with its NRO, and publishes it
on GitHub Pages. The page makes the whole Switch package from the player's own copy of the game, in their browser:

- **The shaders**, from the game's own files, so the NRO carries none of them: the containers in `default.xex` and in
  the game's files, Renut's translator, DXC, SPIRV-Cross and the base's own Python passes (run unchanged in Pyodide),
  into `deko3d_glsl.bin`; and optionally every shader variant compiled by uam, the console's compiler, into
  `deko3d_shaders.bin`, so the game starts with no compile stutters.
- **LZ4 packing** of the large archives `game.json` names: LZ4 HC level 9 in 256 KB blocks, as `NAME.lz4b`, which the
  base's SDK reads as `NAME` (port 61). Beautiful Katamari's archives go from 2.1 GB to 0.9 GB.
- **The zip**, streamed to a download as it is written (it can be bigger than the browser's memory).

The example in this repository is Beautiful Katamari, the base's own game: the base's NRO built with
`-DBANJO_RENUT_RELEASE_SHADERS=ON`, its 195 shaders (111 in `default.xex`, 84 in the models of `d02.dat`-`d05.dat`).

## Making a port's installer

1. **`game.json`**: the game's title, the port's folder on the SD card (`package`: `switch/<package>/`), the NRO's name,
   whether the page makes the shaders (`shaders`), which files are packed with LZ4 (`lz4`, case-insensitive regular
   expressions on paths in the game folder), which are left out (`skip`), which must be there (`needs`), whether it takes
   DLC packages (`dlc`, copied whole to `switch/<package>/dlc/`, which the base installs at the first start), and the
   page's texts.
2. **The NRO**: build the port with `-DBANJO_RENUT_RELEASE_SHADERS=ON` (no game shader in it). A shader the game makes
   at runtime (one no game file holds) must stay in the NRO: `tools/make_release.py` stops when the port's shader dump
   has one that is neither in `default.xex` nor in a record.
3. **Shaders in the game's files** (if any): write the records, a list of where each container is (file, offset, stored
   size, coding, and the container's offset, length and SHA-256 in the decoded bytes), with a tool of the port's own
   (katamari-nx's `tools/katamari_shader_files.py` is the example). The codings are in `lib/sources.js` (`raw`, `zlib`,
   `cpdb`); a new one goes there.
4. **The release**:

   ```bash
   python tools/make_release.py --port <port root> --nro <NRO> --game <game folder> --records <records.json> --pipeline-list <pipeline_list.bin> --version 1.0.0
   ```

   `--pipeline-list` (a console's or Ryujinx's `pipeline_list.bin`) gives `variants.txt`, the variants the page compiles,
   and ships the list itself (the console prebuilds those pipelines). `--variants <file>` with it: that list of variants in
   place of the pipeline list's own (the port's `tools/deko3d_variant_cache.py --export-variants` with the runs' logs and
   `--generic` knows more than the pipelines a console happened to make). `--file <src>[:<name>]` adds a release file (a
   settings file, for example). Then make the reference shader files and check the whole package:

   ```bash
   node test/full_node.mjs <game folder> <out.zip> --reference --native-glsl=<port>/out/deko3d_shaders/glsl_opt
   ```

   ```bash
   python test/check_zip.py <out.zip> <game folder>
   ```

5. **The tools**: when the port's shader tools differ from the base's, copy them in with
   `python tools/sync_from_base.py --base <port root>`, and rebuild `wasm/renut_hlsl` and `wasm/uam` from the port
   (`BANJO_NX=<port root> bash wasm/src/translator/build_wasm_translator.sh`, the same for
   `wasm/src/uam/build_wasm_uam.sh`; Emscripten 6.0.11, the emsdk named in the scripts).

The NRO reads a `deko3d_glsl.bin` only with its own tag (`kInstalledTag` in the base's `banjo_renut_deko3d.cpp`,
`INSTALLED_TAG` in `lib/package.js`), and a DKSH cache only with its compiler's tag (`CACHE_TAG` in `lib/variants.js`):
change both sides together.

## How the page works

| Path | What it does |
|---|---|
| `index.html`, `app.js` | the page: the game (a disc image, `lib/xiso.js`, or a folder), the DLC, the options |
| `worker.js` | runs `lib/install.js` off the page's thread and streams the zip to `sw.js` |
| `lib/install.js` | the whole build: the release files, the shaders, the zip (the page and `test/full_node.mjs` both run it) |
| `lib/sources.js` | the shader containers: `default.xex` (`lib/xex.js`, LZX in `wasm/lzx`) and the records' codings |
| `lib/build.js`, `lib/chain.js`, `lib/glsl_job.js`, `glsl_worker.js` | the translator and the GLSL chain on worker threads |
| `lib/package.js` | `deko3d_glsl.bin` (version 2: the GLSL and the shader table's numbers) |
| `lib/variants.js`, `lib/uam.js`, `uam_worker.js` | the variants and the DKSH cache (`deko3d_shaders.bin`) |
| `lib/lz4b.js`, `lz4_worker.js` | the LZ4 block files (`wasm/lz4`: LZ4 1.10.0 HC) |
| `lib/zip.js`, `sw.js` | the zip writer and the download stream |
| `py/` | the base's Python shader tools, unchanged (`tools/sync_from_base.py`) |
| `release/` | the NRO, `shader_common.h`, `variants.txt`, `pipeline_list.bin`, `manifest.json` |

## Testing locally

```bash
python serve.py 8193 .
```

Then open http://127.0.0.1:8193/ in a Chromium browser. The browser test makes a zip from a served game folder with no
file dialogs:

```bash
python serve.py 8193 . --test-files <game folder> --test-out test/out_zip/package.zip
```

and open http://127.0.0.1:8193/test/browser.html (`?compile=0` leaves the DKSH cache out), then
`python test/check_zip.py test/out_zip/package.zip <game folder>`.

Outputs of the tests (zips, shader files) are game data: never commit or share them.

## License

GPL-3.0 (see [LICENSE](LICENSE)). Third-party components are listed in [NOTICES.md](NOTICES.md).
