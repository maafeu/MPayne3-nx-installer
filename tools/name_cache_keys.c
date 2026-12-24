// tools/name_cache_keys.py's search: name_cache_keys <files.txt> <keys.bin> <sets.bin> prints "file key set" for every match.
// files.txt: a GLSL file a line. keys.bin: 64-bit cache keys. sets.bin: the first line and the defines of a variant, each
// text ended by a zero byte. A key is the FNV-1a 64 of first line + defines + the rest of the shader: the hash is run
// backwards over the rest (its multiplier is odd, so it has an inverse) and looked up among the hashes of the sets.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <windows.h>
typedef struct { uint64_t h; uint32_t i; } Entry;
static char *names[16384];
static int files;
static uint64_t *keys;
static size_t nkeys, nsets;
static Entry *sets;
static volatile LONG next = -1;
static const uint64_t P = 0x100000001b3ull;
static uint64_t inverse;
static CRITICAL_SECTION out;

static char *slurp(const char *path, size_t *n) {
  FILE *f = fopen(path, "rb");
  if (!f) { fprintf(stderr, "cannot open %s\n", path); exit(4); }
  fseek(f, 0, SEEK_END); *n = ftell(f); rewind(f);
  char *d = malloc(*n + 1);
  if (!d || fread(d, 1, *n, f) != *n) { fprintf(stderr, "cannot read %s\n", path); exit(4); }
  fclose(f); d[*n] = 0;
  return d;
}
static int order(const void *a, const void *b) {
  const uint64_t x = ((const Entry *)a)->h, y = ((const Entry *)b)->h;
  return x < y ? -1 : x > y;
}
static DWORD WINAPI work(void *unused) {
  uint64_t *h = malloc(nkeys * 8);
  for (;;) {
    const int i = InterlockedIncrement(&next);
    if (i >= files) return 0;
    size_t n, line = 0;
    unsigned char *d = (unsigned char *)slurp(names[i], &n);
    while (line < n && d[line] != '\n') line++;
    line++;
    memcpy(h, keys, nkeys * 8);
    for (size_t p = n; p-- > line;) { const uint64_t b = d[p]; for (size_t k = 0; k < nkeys; ++k) h[k] = (h[k] * inverse) ^ b; }
    free(d);
    for (size_t k = 0; k < nkeys; ++k) {
      size_t lo = 0, hi = nsets;
      while (lo < hi) { const size_t m = (lo + hi) / 2; if (sets[m].h < h[k]) lo = m + 1; else hi = m; }
      if (lo < nsets && sets[lo].h == h[k]) { EnterCriticalSection(&out); printf("%d %zu %u\n", i, k, sets[lo].i); LeaveCriticalSection(&out); }
    }
  }
}
int main(int argc, char **argv) {
  if (argc != 4) return 2;
  inverse = 1;
  for (int i = 0; i < 6; ++i) inverse *= 2 - P * inverse;
  if (inverse * P != 1) return 3;
  InitializeCriticalSection(&out);
  size_t n, count = 0;
  char *t = slurp(argv[1], &n);
  for (char *q = strtok(t, "\r\n"); q && files < 16384; q = strtok(0, "\r\n")) names[files++] = q;
  keys = (uint64_t *)slurp(argv[2], &n); nkeys = n / 8;
  char *s = slurp(argv[3], &n);
  for (size_t i = 0; i < n; ++i) count += !s[i];
  sets = malloc((count + 1) * sizeof(Entry));
  for (char *q = s; q < s + n; q += strlen(q) + 1) {
    uint64_t h = 0xcbf29ce484222325ull;
    for (const unsigned char *b = (const unsigned char *)q; *b; ++b) h = (h ^ *b) * P;
    sets[nsets].h = h; sets[nsets].i = (uint32_t)nsets; nsets++;
  }
  qsort(sets, nsets, sizeof(Entry), order);
  HANDLE th[16];
  for (int i = 0; i < 16; ++i) th[i] = CreateThread(0, 0, work, 0, 0, 0);
  WaitForMultipleObjects(16, th, TRUE, INFINITE);
  return 0;
}
