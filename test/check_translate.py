#!/usr/bin/env python3
"""MPayne3-nx-installer (2026-12-05): compares the page's translator (wasm/renut_hlsl, its outputs from
test/translate.html) with the port's native one, shader by shader, before a release: is the page's translator the
port's, or must it be rebuilt from the port (wasm/src/translator/build_wasm_translator.sh)?

  python test/check_translate.py <translate.html's file> <native HLSL dump> <native shader table .cpp>

The native HLSL dump: the port's PC XenosRecomp run over its shader dump with a dump folder as its 4th argument
(BANJO_DEKO3D_SPIRV_DIR set and BANJO_DEKO3D_ONLY=1 make it compile only the deko3d SPIR-V, about 30 s):
  XenosRecomp.exe <port>/out/renut_shader_dump <scratch>/unused.cpp <shader_common.h> <scratch>/hlsl
Its files start with a "// vertex|pixel shader  hash=..." line; the page's vertex shaders do not (lib/build.js hands
them to DXC as they are), so that line is left out of the vertex shaders' comparison.
The native shader table: the port's app/out/renut_switch/shader_cache_switch.cpp (tools/renut_switch_shader_cache.py):
each .txt's numbers (masks, constants, flags, vertex inputs, literals) against the shader's entry there.
The outputs are game data: never commit or share them.
"""
import os
import re
import struct
import sys


def read_records(path):
    out = {}
    data = open(path, 'rb').read()
    at = 0
    while at < len(data):
        (n,) = struct.unpack_from('<H', data, at)
        name = data[at + 2:at + 2 + n].decode()
        (size,) = struct.unpack_from('<I', data, at + 2 + n)
        start = at + 2 + n + 4
        out[name] = data[start:start + size]
        at = start + size
    return out


def table(cpp):
    """hash -> the numbers of its entry, as the .txt writes them."""
    text = open(cpp, encoding='utf-8').read()
    inputs = [tuple(int(x) for x in m.groups()) for m in re.finditer(
        r'^\t\{ (\d+), (\d+), (\d+), (\d+), (\d+), (\d+), (\d+) \},$',
        text.split('g_shaderVertexInputs[]')[1].split('};')[0], re.M)]
    literals = [(int(m.group(1)), tuple(int(v, 16) for v in m.group(2).split(', '))) for m in re.finditer(
        r'^\t\{ (\d+), \{ (0x[0-9A-F]+(?:, 0x[0-9A-F]+){3}) \} \},$',
        text.split('g_shaderLiterals[]')[1].split('};')[0], re.M)]
    entries = {}
    body = text.split('g_shaderCacheEntries[]')[1].split('};')[0]
    for m in re.finditer(r'^\t\{ (0x[0-9A-F]+), \d+, \d+, \d+, \d+, (\d+), (0x[0-9A-F]+), (0x[0-9A-F]+), '
                         r'\{ ([^}]*) \}, \{ ([^}]*) \}, (\d+), (\d+), (\d+), (\d+), (0x[0-9A-F]+) \},$', body, re.M):
        h = int(m.group(1), 16)
        vi_off, vi_n, lit_off, lit_n = (int(m.group(i)) for i in (7, 8, 9, 10))
        entries[h] = {
            'specConstantsMask': int(m.group(2)), 'vertexFetchMemoryMask': int(m.group(3), 16),
            'textureFetchMask': int(m.group(4), 16), 'shaderFlags': int(m.group(11), 16),
            'memExportConstants': [int(v, 16) for v in m.group(5).split(', ')],
            'floatConstants': [int(v, 16) for v in m.group(6).split(', ')],
            'vertexInputs': inputs[vi_off:vi_off + vi_n], 'literals': literals[lit_off:lit_off + lit_n]}
    return entries


def numbers(txt):
    n = {'vertexInputs': [], 'literals': []}
    for line in txt.decode().splitlines():
        key, _, rest = line.partition(' ')
        if key == 'hash':
            n['hash'] = int(rest, 16)
        elif key in ('specConstantsMask', 'vertexFetchMemoryMask', 'textureFetchMask', 'shaderFlags'):
            n[key] = int(rest, 16)
        elif key in ('memExportConstants', 'floatConstants'):
            n[key] = [int(v, 16) for v in rest.split()]
        elif key == 'vertexInput':
            n['vertexInputs'].append(tuple(int(v) for v in rest.split()))
        elif key == 'literal':
            v = rest.split()
            n['literals'].append((int(v[0]), tuple(int(x, 16) for x in v[1:])))
    return n


def main():
    page = read_records(sys.argv[1])
    native_dir, cpp = sys.argv[2], sys.argv[3]
    native = {f[:-5].upper().replace('VS_', 'vs_').replace('PS_', 'ps_'): os.path.join(native_dir, f)
              for f in os.listdir(native_dir) if f.endswith('.hlsl')}
    stems = sorted(n[:-5] for n in page if n.endswith('.hlsl'))
    print(f'page: {len(stems)} shaders translated; native dump: {len(native)}')
    missing = sorted(set(native) - set(stems))
    if missing:
        print(f'  in the native dump, not translated by the page: {len(missing)}: {missing[:5]}')
    same = differ = 0
    first = []
    for s in stems:
        if s not in native:
            print(f'  {s}: not in the native dump')
            differ += 1
            continue
        mine = page[s + '.hlsl']
        ref = open(native[s], 'rb').read()
        if s.startswith('vs_'):
            ref = ref.split(b'\n', 1)[1]
        if mine == ref:
            same += 1
        else:
            differ += 1
            if len(first) < 5:
                a, b = mine.decode(errors='replace').splitlines(), ref.decode(errors='replace').splitlines()
                at = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                first.append(f'{s}: line {at + 1}: page {a[at] if at < len(a) else "<end>"!r} / native '
                             f'{b[at] if at < len(b) else "<end>"!r}')
    print(f'HLSL: {same} the same, {differ} differ')
    for f in first:
        print('  ' + f)
    entries = table(cpp)
    print(f'native shader table: {len(entries)} entries')
    n_same = n_differ = n_missing = 0
    shown = 0
    for s in stems:
        n = numbers(page[s + '.txt'])
        e = entries.get(n['hash'])
        if e is None:
            n_missing += 1
            continue
        bad = [k for k in e if e[k] != n.get(k)]
        if bad:
            n_differ += 1
            if shown < 5:
                shown += 1
                print(f'  {s}: {", ".join(bad)} differ (page {[n.get(k) for k in bad][:2]} / native '
                      f'{[e[k] for k in bad][:2]})')
        else:
            n_same += 1
    print(f'numbers: {n_same} the same, {n_differ} differ, {n_missing} not in the native table')
    print('OK: the page translates as the port does' if not differ and not n_differ and not missing and not n_missing
          else 'DIFFERENT: rebuild wasm/renut_hlsl from the port')


if __name__ == '__main__':
    main()
