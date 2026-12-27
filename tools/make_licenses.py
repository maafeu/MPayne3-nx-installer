#!/usr/bin/env python3
"""MPayne3-nx-installer (2026-12-25): release/LICENSES.txt, the licenses of the software in the port's NRO, and its entry in
release/manifest.json (the page then puts it beside the NRO in the zip).

  python tools/make_licenses.py --port <MPayne3-nx> --source-url <the port's public repository>

What is listed is what the Switch build compiles or links (ninja -t deps and the link line of its build folder), not every
library in the port's sdk/thirdparty. The texts are the port's own copies; the ones it does not carry (libnx, zlib, the
SIL Open Font License, MPayne2-nx's) are in tools/licenses/. The layout follows the ultimate base's installers.
"""
import argparse
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL = os.path.join(HERE, 'release')
OWN = os.path.join(HERE, 'tools', 'licenses')
RULE = '=' * 116


def read(path):
    text = open(path, encoding='utf-8', errors='strict').read().replace('\r\n', '\n').replace('\ufeff', '')
    return text.strip('\n')


def comment(path, first, last):
    """The license comment of a source file: from the line with `first` to the line with `last`, its comment marks off."""
    lines = open(path, encoding='utf-8', errors='replace').read().replace('\r\n', '\n').split('\n')
    a = next(i for i, l in enumerate(lines) if first in l)
    b = next(i for i, l in enumerate(lines) if i >= a and last in l)
    return '\n'.join(re.sub(r'^\s*(//|/?\*+/?) ?', '', l).rstrip() for l in lines[a:b + 1])


# (name in the overview, author, license)
OVERVIEW = [
    ('MPayne3-nx, the port', 'GPL-3.0'),
    ('renut_nx_ultimate_base, by ChanseyIsTheBest (the base it is made from), with code from the ports its '
     'THIRD_PARTY_NOTICES.md names', 'GPL-3.0'),
    ('banjo-nx, katamari-nx, sa2-nx, futari-nx, rr6-nx, sasrt-nx and culdcept-nx, by ChanseyIsTheBest', 'GPL-3.0'),
    ('masseffect-nx, by NebadasSwifty', 'GPL-3.0'),
    ('nfsmw-nx, by StevensND (the Horizon layer of the SDK)', 'GPL-3.0, BSD-3-Clause (SDK parts)'),
    ('NFSMW Recompiled, by madelrandel-blip', 'GPL-3.0'),
    ('reNut, by reNut and masterspike52 (the Direct3D-level renderer)', "used with its author's permission"),
    ('MPayne2-nx, by sp00nz and maafeu (the sensor code of gyro aiming)', 'MIT'),
    ('lsfg-deko3d, by PalindromicBreadLoaf (frame generation, off)', 'GPL-3.0-or-later'),
    ('MAKO Scaler, by Eugenio Segala and contributors (one upscale filter)', 'GPL-3.0-or-later'),
    ('ReXGlue SDK, by Tom Clay, with portions from Xenia (Ben Vanik and the Xenia project contributors)', 'BSD-3-Clause'),
    ('plume, by renderbag and contributors', 'MIT'),
    ('XenosRecomp, by hedge-dev and contributors', 'MIT'),
    ('deko3d, by fincs (devkitPro)', 'zlib License'),
    ("uam, by fincs, with SwitchWakerHD's patches", 'zlib License, MPL-2.0 (the patches)'),
    ('Mesa (the GLSL compiler parts uam imports)', 'MIT'),
    ('FFmpeg (libavcodec, libavutil)', 'LGPL-2.1-or-later'),
    ('libmspack, by Stuart Caie', 'LGPL-2.1'),
    ('glslang', 'BSD-3-Clause and others'),
    ('Vulkan-Headers', 'Apache-2.0 or MIT (MIT used here)'),
    ('volk, by Arseny Kapoulkine', 'MIT'),
    ('Vulkan Memory Allocator', 'MIT'),
    ('fmt, spdlog', 'MIT'),
    ('Dear ImGui', 'MIT'),
    ('SIMDe', 'MIT'),
    ('toml++', 'MIT'),
    ('o1heap', 'MIT'),
    ('CLI11', 'BSD-3-Clause'),
    ('smol-v, by Aras Pranckevicius', 'MIT'),
    ('SMAA', 'MIT'),
    ('AMD FidelityFX (the upscale and sharpening shaders)', 'MIT'),
    ('LZ4, by Yann Collet; xxHash', 'BSD-2-Clause'),
    ('ZXC, by Bertrand Lebonnois, with rapidhash by Nicolas De Carli', 'BSD-3-Clause; MIT'),
    ('Zstandard', 'BSD-3-Clause'),
    ('AES-128, by LuoPeng; DES, by Faraz Fallahi; stb_image, by Sean Barrett', 'MIT'),
    ('TinySHA1, by Saurav Mohapatra', 'ISC'),
    ('SHA-256, by Stephan Brumme', 'zlib License'),
    ('Rijndael, by Vincent Rijmen, Antoon Bosselaers and Paulo Barreto', 'public domain'),
    ('zlib, by Jean-loup Gailly and Mark Adler', 'zlib License'),
    ('libnx', 'ISC'),
    ('The PowerPC disassembler of GNU binutils, by Ian Lance Taylor (Free Software Foundation)', 'GPL-2.0-or-later (GPL-3.0 used here)'),
    ("SPIRV-Tools (one header)", 'Apache-2.0'),
    ("devkitA64's C and C++ runtime: newlib; libstdc++ and libgcc", "newlib's licenses; GPL-3.0 with the GCC Runtime Library Exception"),
    ("The menu's fonts: ProggyTiny, by Tristan Grimmer; Roboto, by Christian Robertson; Karla, by Jonathan Pinhorn; "
     'Cousine, by Steve Matteson', 'MIT; Apache-2.0; SIL OFL 1.1 (two)'),
]


def overview():
    out = []
    for name, lic in OVERVIEW:
        words, lines, cur = name.split(' '), [], ' '
        for w in words:  # at most 76 columns a line, further lines indented
            if len(cur) + 1 + len(w) > 76:
                lines.append(cur)
                cur = '   '
            cur += ' ' + w
        lines.append(cur + ' ' + '.' * max(3, 77 - len(cur)) + ' ' + lic)
        out += lines
    return '\n'.join(out)


def sections(port, url):
    t = lambda *p: os.path.join(port, 'sdk', 'thirdparty', *p)
    a = lambda *p: os.path.join(port, 'app', 'thirdparty', *p)
    own = lambda n: read(os.path.join(OWN, n))
    zlib_rest = own('zlib.txt').split('\n', 2)[2]
    return [
        ('GNU General Public License, version 3 (MPayne3-nx and the ports it comes from, lsfg-deko3d, MAKO Scaler)',
         read(os.path.join(port, 'LICENSE'))),
        ('reNut (the Direct3D-level renderer)',
         'reNut, https://github.com/masterspike52/reNut, by reNut and masterspike52. It has no license file; its author permits\n'
         'these ports to reuse it. Its adaptation is part of the source of MPayne3-nx, under the license above.'),
        ('ReXGlue SDK (BSD-3-Clause)', read(os.path.join(port, 'sdk', 'LICENSE'))),
        ('MPayne2-nx (MIT)', own('MPayne2-nx.txt')),
        ('plume (MIT)', read(a('plume', 'LICENSE'))),
        ('XenosRecomp (MIT)', read(a('reblue-XenosRecomp', 'LICENSE.md'))),
        ('deko3d (zlib License)', comment('C:/devkitPro/libnx/include/deko3d.h', 'Copyright (C)', 'distribution.')),
        ("uam (zlib License for uam's own files, MIT for the Mesa files it imports)", read(a('uam', 'LICENSE'))),
        ("uam: SwitchWakerHD's patches (MPL-2.0)",
         'The changes to uam marked "SwitchWakerHD patch N" are subject to the terms of the Mozilla Public License, v. 2.0.\n'
         f'A copy of the MPL is at https://mozilla.org/MPL/2.0/. Their source code is in app/thirdparty/uam of\n{url}.'),
        ('GNU Lesser General Public License, version 2.1 (FFmpeg, libmspack)', read(t('FFmpeg', 'COPYING.LGPLv2.1'))),
        ('glslang', read(t('glslang', 'LICENSE.txt'))),
        ('Vulkan-Headers', read(t('vulkan-headers', 'LICENSE.md'))),
        ('volk (MIT)', read(a('plume', 'contrib', 'volk', 'LICENSE.md'))),
        ('Vulkan Memory Allocator (MIT)', read(t('vulkan-memory-allocator', 'LICENSE.txt'))),
        ('fmt', read(t('fmt', 'LICENSE'))),
        ('spdlog', read(t('spdlog', 'LICENSE'))),
        ('Dear ImGui (MIT)', read(t('imgui', 'LICENSE.txt'))),
        ('SIMDe', read(t('simde', 'COPYING'))),
        ('toml++ (MIT)', read(t('tomlplusplus', 'LICENSE'))),
        ('o1heap (MIT)', read(t('o1heap', 'LICENSE'))),
        ('CLI11 (BSD-3-Clause)', read(t('cli11', 'LICENSE'))),
        ('smol-v (MIT)', read(a('reblue-XenosRecomp', 'thirdparty', 'smol-v', 'license.txt'))),
        ('SMAA (MIT)', read(a('smaa', 'LICENSE.txt'))),
        ('AMD FidelityFX (MIT)',
         read(os.path.join(port, 'app', 'src', 'renut_engine', 'gpu', 'shaders', 'host', 'ffx', 'LICENSE.txt'))),
        ('LZ4 (BSD-2-Clause)', read(t('lz4', 'LICENSE'))),
        ('xxHash (BSD-2-Clause)', read(t('xxHash', 'LICENSE'))),
        ('ZXC (BSD-3-Clause)', read(t('zxc', 'LICENSE'))),
        ('rapidhash (MIT)', comment(t('zxc', 'src', 'lib', 'vendors', 'rapidhash.h'), 'rapidhash V3', '* SOFTWARE.')),
        ('Zstandard (BSD-3-Clause)', read(a('reblue-XenosRecomp', 'thirdparty', 'zstd', 'LICENSE'))),
        ('AES-128 (MIT)', read(t('aes_128', 'LICENSE'))),
        ('DES (MIT)', read(t('crypto', 'des', 'LICENSE'))),
        ('stb_image (MIT)', comment(t('stb', 'stb_image.h'), 'ALTERNATIVE A - MIT License', 'SOFTWARE.')),
        ('TinySHA1 (ISC)', comment(t('crypto', 'TinySHA1.hpp'), 'Copyright (c)', 'PERFORMANCE OF THIS SOFTWARE.')),
        ('SHA-256 (zlib License)',
         'Copyright (c) 2014,2015 Stephan Brumme. All rights reserved. Altered for use in Xenia.\n\n' + zlib_rest),
        ('Rijndael (public domain)', comment(t('crypto', 'rijndael-alg-fst.c'), '@version', 'POSSIBILITY OF SUCH DAMAGE.')),
        ('zlib (zlib License)', own('zlib.txt')),
        ('libnx (ISC)', own('libnx.txt')),
        ("devkitA64's runtime (newlib, libstdc++, libgcc)",
         'newlib is a collection of software under several permissive licenses; its COPYING.NEWLIB is at\n'
         'https://sourceware.org/newlib/COPYING.NEWLIB. libstdc++ and libgcc are under the GNU General Public License,\n'
         'version 3, with the GCC Runtime Library Exception, version 3.1:\n'
         'https://www.gnu.org/licenses/gcc-exception-3.1.html.'),
        ("The menu's fonts",
         'Roboto-Medium: Copyright 2011 Google Inc. All Rights Reserved. Licensed under the Apache License, Version 2.0 (its text:\n'
         "glslang's section above).\n"
         "ProggyTiny: Copyright (c) 2004, 2005 Tristan Grimmer. MIT License (its text: Dear ImGui's section above).\n"
         'Karla-Regular: Copyright (c) 2011, Jonathan Pinhorn, with Reserved Font Names "Karla" and "Karla Tamil".\n'
         'Cousine-Regular: Digitized data copyright (c) 2010 Google Corporation.\n'
         'The last two are licensed under the SIL Open Font License, Version 1.1:\n\n' + own('OFL-1.1.txt')),
    ]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--port', required=True)
    ap.add_argument('--source-url', required=True)
    args = ap.parse_args()
    url = args.source_url.rstrip('/')
    title = 'MPAYNE3-NX - licenses of the software in this package'
    text = f"""{title}
{'=' * len(title)}

The code of the port in MPayne3.nro is free software under the GNU General Public License, version 3 (full text below).
Source code: {url}

It contains code from these projects and libraries, under their own licenses (full texts below):

{overview()}

FFmpeg and libmspack are covered by the GNU Lesser General Public License, version 2.1. Their source code, including
the files changed for this port, and everything needed to rebuild MPayne3.nro and relink it with modified versions of
those libraries, are available at {url}
(see THIRD_PARTY_NOTICES.md and docs/building.md there). FFmpeg is https://ffmpeg.org; libmspack is
https://www.cabextract.org.uk/libmspack/.

Max Payne 3 belongs to its owners (Rockstar Games, Take-Two Interactive Software). None of these licenses covers the game:
neither its program, which MPayne3.nro runs in recompiled form, nor the folders game_root/ and disc2/ and the files
deko3d_glsl.bin and deko3d_shaders.bin (the game's shaders), which the installer makes from your own discs. Do not share
them.
"""
    for name, body in sections(args.port, url):
        text += f'\n\n{RULE}\n{name}\n{RULE}\n\n{body}\n'
    data = text.encode('utf-8')
    with open(os.path.join(REL, 'LICENSES.txt'), 'wb') as f:
        f.write(data)
    path = os.path.join(REL, 'manifest.json')
    manifest = json.load(open(path, encoding='utf-8'))
    for build in manifest['builds']:
        build['files'] = [x for x in build['files'] if x['path'] != 'LICENSES.txt'] + [
            {'path': 'LICENSES.txt', 'source': 'LICENSES.txt', 'sha256': hashlib.sha256(data).hexdigest()}]
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(manifest, f, indent=2)
        f.write('\n')
    print(f'release/LICENSES.txt: {len(data):,} bytes, {len(sections(args.port, url))} texts, in the manifest')


if __name__ == '__main__':
    main()
