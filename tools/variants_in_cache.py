#!/usr/bin/env python3
"""MPayne3-nx-installer (2026-12-23): of a variant list (the port's tools/deko3d_variant_cache.py --export-variants), the
variants a shader cache of the port has: what the console asked for, without the guesses it never did (each is compile
time in a player's browser). For make_release.py --variants.

  python tools/variants_in_cache.py --port <port> --variants <all.txt> --cache <deko3d_shaders.bin> --out <variants.txt>

A variant's key is the FNV-1a 64 of its text from the port's native GLSL (out/deko3d_shaders/glsl_opt), as the console's.
"""
import argparse
import concurrent.futures
import os
import struct
import sys


def cache_keys(path):
    data = open(path, 'rb').read()
    if data[:4] != b'BDKC' or struct.unpack_from('<I', data, 4)[0] != 1:
        sys.exit(f'{path}: not a version 1 shader cache')
    keys, at = set(), 24
    while at + 12 <= len(data):
        key, size = struct.unpack_from('<QI', data, at)
        keys.add(key)
        at += 12 + size
    return keys


def keys_of(job):
    """The keys of one shader's variant lines (a process of its own: the hash is slow in Python)."""
    port, stem, lines = job
    sys.path.insert(0, os.path.join(port, 'tools'))
    import deko3d_variant_cache as dvc
    with open(os.path.join(port, 'out', 'deko3d_shaders', 'glsl_opt', stem + '.glsl'), 'rb') as f:
        text = f.read().decode('utf-8')
    out = []
    for line in lines:
        rest = line.partition(' ')[2]
        pairs = [p.split('=') for p in rest.split(',')] if rest else []
        defines = ''.join(f'#define SPIRV_CROSS_CONSTANT_ID_{i} {v}u\n' for i, v in pairs)
        out.append(dvc.fnv1a64(dvc.variant_text(text, defines).encode('utf-8')))
    return out


def main():
    ap = argparse.ArgumentParser()
    for name in ('port', 'variants', 'cache', 'out'):
        ap.add_argument('--' + name, required=True)
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 4) // 2))
    a = ap.parse_args()
    keys, kept, used, by_stem = cache_keys(a.cache), [], set(), {}
    lines = [l for l in open(a.variants, encoding='utf-8').read().splitlines() if l.strip()]
    for at, line in enumerate(lines):
        by_stem.setdefault(line.partition(' ')[0], []).append(at)
    key_at = [0] * len(lines)
    with concurrent.futures.ProcessPoolExecutor(a.jobs) as ex:
        jobs = [(os.path.abspath(a.port), stem, [lines[i] for i in ats]) for stem, ats in by_stem.items()]
        for ats, found in zip(by_stem.values(), ex.map(keys_of, jobs, chunksize=16)):
            for i, key in zip(ats, found):
                key_at[i] = key
    for line, key in zip(lines, key_at):
        if key in keys:
            kept.append(line)
            used.add(key)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(kept) + '\n')
    print(f'{len(lines)} variants, {len(kept)} of them in the cache -> {a.out}; the cache has {len(keys)}, '
          f'{len(keys - used)} of them no variant of the list')


if __name__ == '__main__':
    main()
