# MPayne3-nx-installer

The web installer page of MPayne3-nx (Max Payne 3, Xbox 360, on the Nintendo Switch), made from
renut_nx_ultimate_installer (below). It builds the Switch package from the player's own two discs, in their browser:
**https://maafeu.github.io/MPayne3-nx-installer/**

You need your own Xbox 360 copy of the game (both discs, as `.iso` files or extracted folders), a Switch with custom
firmware and Sphaira, about 17 GB free on the PC and the SD card, and a Chromium browser (Edge, Chrome). Nothing is uploaded:
the page reads the discs on your PC. The port's source is [MPayne3-nx](https://github.com/maafeu/MPayne3-nx).

Not affiliated with Rockstar Games, Take-Two, Microsoft or Nintendo. This repository holds no disc files of the game; the
program in `release/` is the port, which holds the game's own code in recompiled form and does not run without the discs.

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
- **The DLC step is off** (`"dlc": false` in game.json, since 2026-12-24): the game's DLC is for its
  multiplayer, which nobody has tested in this port, and there are no packages here to test the step with. `true` shows it again.

## State

Version 0.2.3, 2027-01-02: the frame rate no longer falls while painkillers work, in some scenes with ghost trails and in the main menu. Only the NRO is new since 0.1.0: the shader tools, the variant list and the pipeline list are the same, so an
update needs only `MPayne3.nro` out of the zip.

- **The shader tools are the port's.** wasm/renut_hlsl and wasm/uam were rebuilt from MPayne3-nx with Emscripten 6.0.11, and
  py/, release/shader_common.h, lib/py.js's list and the cache tag (`uam110-sw8-bnx7`) follow the port. Checked over all 3,829
  shaders of the game:
  - the translator writes the port's HLSL for every one, and the shader table's numbers are the port's
    (test/translate_node.mjs, test/check_translate.py);
  - the whole chain (translator, DXC, SPIRV-Cross, the Python passes) makes every one: 3,007 are the port's GLSL byte for
    byte; 822 differ, because the page's DXC is newer (v2025.1, the port's is 1.8.2407): 821 of them only in the numbers of
    temporary names, and all 822 compile to the same machine code;
  - uam gives the port's machine code byte for byte for 3,828 (test/uam_node.mjs); the native uam does not compile the last
    one (`ps_208582F3ADE529F1`), the page's does.
- **After a rebuild of the translator**, its script stops when a folder of the PC is in the output (assert and fmt put file
  names in it; a user's folder has their name).
- **Pyodide's `python_stdlib.zip`** (0.27.7, 2,360,737 bytes) is in vendor/pyodide/: its SHA-256 is the one jsDelivr publishes.
- **The release files** are of MPayne3-nx's version 0.2.3: release NRO md5 3b55ba30, 112,434,104 bytes, over GitHub's 100 MB, so
  it is release/MPayne3.nro.gz (52.6 MB, `"nro_packed"`), which the page unpacks and checks. Made with:

  ```bash
  python tools/make_release.py --port <MPayne3-nx> --nro <its release NRO> --game <disc 1> --records <MPayne3-nx>/out/mpayne3_shader_files.json --pipeline-list <the console's pipeline_list.bin> --variants <the variant list> --version 0.2.3
  python tools/make_licenses.py --port <MPayne3-nx> --source-url https://github.com/maafeu/MPayne3-nx
  ```

  - No game data and no personal details in them: none of the 3,829 shaders is in the NRO; its text has no folder or address of
    a person but the author's GitHub name in the title data and a font designer's address in a font's licence.
  - 22,069 shader variants: the ones the installed package's shader cache has (tools/variants_in_cache.py), and the 146 the
    console compiled itself in the first run of a package of this page, whose list had 20,933. The console adds them to its
    cache by their keys alone; tools/name_cache_keys.py finds each one's shader and constants again. The pipeline list is the
    installed package's.
- **0.2.3 tested on 2027-01-02**: the whole build in Node from both `.iso` images (453 s): 1,497 entries, every game file as on the
  discs, both shader files the same as 0.1.0's. The release NRO with that zip's shader files in Ryujinx: painkillers used in a fight, the 3D at
  504 lines all through, picture right, no crash. The same source in the console's own build form ran in handheld on a console: 30.0 frames a
  second while painkillers work and in the main menu, 20 to 27 and 24 with the fix switched off. Not run: this NRO on a console, and the fix docked.
- **0.2.2 tested on 2026-12-30**: the whole build in Node from both `.iso` images (463 s, with the emulator running beside it): 1,497
  entries, every game file as on the discs, both shader files the same as 0.1.0's. The release NRO with that zip's shader files in Ryujinx at 504 lines (level 19): picture right, no crash. The same source in the
  console's own build form ran docked on a console in five heavy places: no crash, 29.6 frames a second on average. Not run: this NRO on a
  console, and handheld on a console.
- **0.2.1 tested on 2026-12-28**: the whole build in Node from both `.iso` images (479 s): 1,497 entries, every game file as on the
  discs, both shader files the same as 0.1.0's. That package's NRO with its shader files ran in the Ryujinx emulator at 504 lines, in a place
  where 0.2.0 shows the squares: they are gone. The same source in the console's own build form ran docked on a console at 540 to 720 lines:
  no squares and no lines. Not run: this NRO on a console, and the picture fixes on a console in handheld.
- **0.2.0 tested on 2026-12-26**: the whole build in Node from both `.iso` images (334 s): 1,497 entries, every game file as on the
  discs, both shader files the same as 0.1.0's. That package's NRO with its shader files ran in the Ryujinx emulator to the
  menu and into chapter 7, with cutscene skipping on: picture normal, the movie and the scene skipped. Not run: this NRO on a
  console (the same source in the console's own build form was, docked), and gyro aiming with a real controller.
- **0.1.0 tested on 2026-12-23** with both discs, as extracted folders and as `.iso` images (without DLC):
  - In Node (test/full_node.mjs, 227 s) and in the built-in Chromium browser (test/browser.html, 430 s on 8 and 16 threads,
    284 s of it the shaders): a zip of 16.1 GB. test/check_zip.py: 1,497 entries, every CRC right, the 926 files of disc 1 and
    the 567 of disc 2 byte for byte, and both runs made the same shader files, which the manifest now names as the reference.
  - On the console, docked, the package's four files beside the game already there: a first start without a settings file
    reaches the main menu and writes its own; then five heavy places, 100 s each. With the first list (20,933 variants) 32 of
    44 windows of 10 s were at 29.5 fps or more, mean 29.24, and the console compiled 146 variants. With the completed list 34
    of 43 (79 %), mean 29.51, and 2 compiled. The installed everyday build: 37 of 44 (84 %), mean 29.55. No crash, and the
    pictures look like the everyday build's.
  - serve.py keeps its connections now (HTTP/1.1): with one a request, about 1 in 100 timed out and test/browser.html stopped
    with "Failed to fetch". Only the test reads the game over HTTP; the page reads the player's files.
  - **From the two disc images** (8,738,846,720 bytes each): lib/xiso.js lists 956 and 598 files, every one the extracted
    folder's byte for byte. In Node (test/full_node.mjs, 306 s) and with the real page in Edge 159 (test/page_node.mjs: the
    images in the page's file fields, its button, the browser's own download; 288 s, Edge's processes 3.6 GB at most):
    MPayne3.zip of 16,124,287,428 bytes, 1,496 entries, test/check_zip.py right, the shader files the reference's. One file
    fewer than from the folder: achievements/names.toml, which the PC build had written there and the game does not read.
    Wrong choices (no image, the discs in each other's places) are refused with the button off.
- **Not tested**: browsers that are not Chromium, a PC with less memory (each shader worker takes about 0.5 GB),
  and handheld with this package.
- **Published** with GitHub Pages from the main branch, the repository's root (`.nojekyll`: the files are served as they are).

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
| `release/` | the NRO, `shader_common.h`, `variants.txt`, `pipeline_list.bin`, `manifest.json`, `LICENSES.txt` (`tools/make_licenses.py`, run after `tools/make_release.py`) |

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

The real page from two disc images, in a browser without a window and with a profile of its own (Node 22):

```bash
node test/page_node.mjs <msedge.exe or chrome.exe> <disc 1 .iso> <disc 2 .iso> <empty work folder>
python test/check_zip.py <work folder>/download/MPayne3.zip <disc 1's folder> --disc2 <disc 2's folder>
```

test/full_node.mjs takes `.iso` images too. `check_zip.py --absent <path>` names a file the folder has and the image does not.

Outputs of the tests (zips, shader files) are game data: never commit or share them.

## License

GPL-3.0 (see [LICENSE](LICENSE)). Third-party components are listed in [NOTICES.md](NOTICES.md).
