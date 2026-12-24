"""MPayne3-nx-installer: names the shader variants of a console's grown deko3d_shaders.bin that release/variants.txt lacks.

A console compiles the variants its package does not have and adds them to the cache by their keys alone; its log names only the
first 64 background ones. The key is a hash of the shader's GLSL with the variant's constants after the first line, so shader
and constants are found from both ends (name_cache_keys.c): every known set of constants, the sets with one constant changed,
left out or added, and those where the constants of one value change together. Every match is checked by making the key again.

  python tools/name_cache_keys.py --port <MPayne3-nx> --glsl <the page's GLSL, a file a shader> --cache <the console's cache>
         --without <the package's cache> --known release/variants.txt [--known <list or .log>]... --out <new.txt>

2026-12-23: 146 of 146 named after the first console run of the page's package. Needs clang; about 5 seconds."""
import argparse, array, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def read_sets(paths):
    sets = {}
    for path in paths:
        for line in open(path, encoding='utf-8', errors='replace'):
            if path.endswith('.log'):
                m = re.search(r'run-time variant \(stage \d+, \d+ bytes, base \d+ bytes [0-9a-f]{16}\): (.*)$', line)
                if m:
                    sets[tuple(tuple(x.rstrip('u') for x in p.split()) for p in m[1].strip().split(';') if p.strip())] = 1
            else:
                rest = line.strip().partition(' ')[2]
                sets[tuple(tuple(p.split('=')) for p in rest.split(',')) if rest else ()] = 1
    return sets


def neighbours(sets):
    values = {}
    for s in sets:
        for i, x in s:
            values.setdefault(i, {})[x] = values.setdefault(i, {}).get(x, 0) + 1
    for s in list(sets):
        same = {}
        for n, (i, x) in enumerate(s):
            same.setdefault(x, []).append(i)
            sets.setdefault(s[:n] + s[n + 1:], 0)
            for y in values[i]:
                sets.setdefault(s[:n] + ((i, y),) + s[n + 1:], 0)
        for x, ids in same.items():
            if len(ids) > 1 and x != '1':
                for y in set().union(*(values[i] for i in ids)):
                    sets.setdefault(tuple((i, y) if i in ids else (i, z) for i, z in s), 0)
        have = {i for i, _ in s}
        for i in values:
            if i not in have:
                for y in sorted(values[i], key=lambda v: -values[i][v])[:4]:
                    sets.setdefault(tuple(sorted(s + ((i, y),), key=lambda p: int(p[0]))), 0)
    return list(sets)


def defines(s):
    return ''.join(f'#define SPIRV_CROSS_CONSTANT_ID_{i} {x}u\n' for i, x in s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', required=True)
    ap.add_argument('--glsl', required=True)
    ap.add_argument('--cache', required=True)
    ap.add_argument('--without')
    ap.add_argument('--known', action='append', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--clang', default='C:/Program Files/LLVM/bin/clang.exe')
    a = ap.parse_args()
    sys.path[:0] = [HERE, os.path.join(a.port, 'tools')]
    import deko3d_variant_cache as dvc
    import variants_in_cache
    keys = variants_in_cache.cache_keys(a.cache)
    if a.without:
        keys -= variants_in_cache.cache_keys(a.without)
    keys = array.array('Q', sorted(keys))
    known = read_sets(a.known)
    count = len(known)
    sets = neighbours(known)
    files = sorted(n for n in os.listdir(a.glsl) if n.endswith('.glsl'))
    first = open(os.path.join(a.glsl, files[0]), 'rb').readline()
    with tempfile.TemporaryDirectory() as tmp:
        path = lambda n: os.path.join(tmp, n)
        subprocess.run([a.clang, '-O3', '-march=native', '-D_CRT_SECURE_NO_WARNINGS', os.path.join(HERE, 'name_cache_keys.c'),
                        '-o', path('search.exe')], check=True)
        open(path('keys'), 'wb').write(keys.tobytes())
        open(path('files'), 'w').write('\n'.join(os.path.join(a.glsl, n) for n in files) + '\n')
        with open(path('sets'), 'wb') as f:
            for s in sets:
                f.write(first + defines(s).encode() + b'\0')
        r = subprocess.run([path('search.exe'), path('files'), path('keys'), path('sets')], capture_output=True, text=True, check=True)
    named = {}
    for line in r.stdout.splitlines():
        fi, k, si = map(int, line.split())
        text = open(os.path.join(a.glsl, files[fi]), 'rb').read().decode('utf-8')
        if dvc.fnv1a64(dvc.variant_text(text, defines(sets[si])).encode('utf-8')) != keys[k]:
            sys.exit(f'{files[fi]}: the match does not make its key')
        named.setdefault(k, files[fi][:-5] + ' ' + ','.join(f'{i}={x}' for i, x in sets[si]))
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(''.join(l + '\n' for l in sorted(named.values())))
    print(f'{len(keys)} keys to name, {count} known sets of constants, {len(sets)} tried: {len(named)} named, {len(keys) - len(named)} not')


if __name__ == '__main__':
    main()
