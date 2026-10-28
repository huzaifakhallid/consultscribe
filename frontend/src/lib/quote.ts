// Mirrors backend/app/pipeline/evidence.py: same tokens, so a highlighted span
// is exactly what the server verified.
const TOKEN = /\d+(?:[./]\d+)*|[\p{L}\p{M}]+(?:['\u2019][\p{L}\p{M}]+)*/gu

type Token = { norm: string; start: number; end: number }

function tokens(text: string): Token[] {
  return [...text.matchAll(TOKEN)].map((m) => ({
    norm: m[0].normalize('NFKC').replace(/\u2019/g, "'").toLowerCase(),
    start: m.index,
    end: m.index + m[0].length,
  }))
}

/** Character range of `quote` inside `line`, or null if it is not there. */
export function findQuote(quote: string, line: string): [number, number] | null {
  const q = tokens(quote).map((t) => t.norm)
  const l = tokens(line)
  if (q.length === 0) return null
  for (let i = 0; i + q.length <= l.length; i++) {
    if (q.every((word, j) => l[i + j].norm === word)) return [l[i].start, l[i + q.length - 1].end]
  }
  return null
}

/** Merge overlapping ranges so a line can be split into plain and marked parts. */
export function mergeRanges(ranges: [number, number][]): [number, number][] {
  const sorted = [...ranges].sort((a, b) => a[0] - b[0])
  const out: [number, number][] = []
  for (const r of sorted) {
    const last = out[out.length - 1]
    if (last && r[0] <= last[1]) last[1] = Math.max(last[1], r[1])
    else out.push([r[0], r[1]])
  }
  return out
}
