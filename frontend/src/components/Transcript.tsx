import { useEffect, useRef } from 'react'
import type { Item, Line } from '../api/client'
import { findQuote, mergeRanges } from '../lib/quote'
import { Empty, Panel } from './ui'

function LineText({ text, ranges }: { text: string; ranges: [number, number][] }) {
  const parts = []
  let at = 0
  for (const [start, end] of mergeRanges(ranges)) {
    if (start > at) parts.push(<span key={`t${at}`}>{text.slice(at, start)}</span>)
    parts.push(
      <mark key={`m${start}`} className="rounded bg-accent-soft px-0.5 text-slate-900 ring-1 ring-accent/40">
        {text.slice(start, end)}
      </mark>,
    )
    at = end
  }
  if (at < text.length) parts.push(<span key={`t${at}`}>{text.slice(at)}</span>)
  return <>{parts}</>
}

export function Transcript({ lines, selected }: { lines: Line[]; selected: Item | null }) {
  const firstMarked = useRef<HTMLLIElement | null>(null)
  const marks = new Map<number, [number, number][]>()
  for (const ev of selected?.evidence ?? []) {
    const line = lines.find((l) => l.line_no === ev.line)
    const range = line && findQuote(ev.quote, line.text)
    if (range) marks.set(ev.line, [...(marks.get(ev.line) ?? []), range])
  }
  const firstLine = Math.min(...marks.keys())

  useEffect(() => {
    firstMarked.current?.scrollIntoView({ block: 'center', behavior: 'smooth' })
  }, [selected])

  return (
    <Panel title="Transcript">
      {lines.length === 0 ? (
        <Empty>No transcript.</Empty>
      ) : (
        <ol className="max-h-[70vh] space-y-1.5 overflow-y-auto pr-2 text-sm leading-relaxed">
          {lines.map((line) => (
            <li
              key={line.line_no}
              ref={line.line_no === firstLine ? firstMarked : undefined}
              className={`grid grid-cols-[2.5rem_4.5rem_1fr] gap-2 rounded px-1 py-0.5 ${
                marks.has(line.line_no) ? 'bg-slate-50' : ''
              }`}
            >
              <span className="text-xs tabular-nums text-slate-400">L{line.line_no}</span>
              <span className={`text-xs font-medium ${line.speaker === 'doctor' ? 'text-accent' : 'text-slate-600'}`}>
                {line.speaker === 'doctor' ? 'Doctor' : 'Patient'}
              </span>
              <span>
                <LineText text={line.text} ranges={marks.get(line.line_no) ?? []} />
              </span>
            </li>
          ))}
        </ol>
      )}
    </Panel>
  )
}
