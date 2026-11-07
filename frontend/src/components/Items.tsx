import { useLayoutEffect, useRef, useState } from 'react'
import type { Flag, Item } from '../api/client'
import { FLAG_LABEL, KIND_LABEL, KIND_ORDER, itemTitle } from '../lib/labels'
import { Empty, Panel, quietButtonClass } from './ui'

type Props = {
  items: Item[]
  flags: Flag[]
  selectedId: number | null
  onSelect: (item: Item) => void
  onRemove?: (item: Item) => void
  removing: boolean
}

function FlagNote({ flag }: { flag: Flag }) {
  return (
    <div className="mt-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs text-amber-950">
      <p className="font-semibold">Flag: {FLAG_LABEL[flag.code] ?? flag.code}</p>
      <p>{flag.message}</p>
      {flag.fhir_reference && <p className="mt-0.5 text-amber-800">Record: {flag.fhir_reference}</p>}
    </div>
  )
}

/** The glass lens behind the selected item. It moves instead of jumping. */
function useLens(selectedId: number | null, items: Item[]) {
  const list = useRef<HTMLDivElement>(null)
  const [lens, setLens] = useState<{ top: number; height: number } | null>(null)
  useLayoutEffect(() => {
    const container = list.current
    if (!container) return
    const measure = () => {
      const el = container.querySelector<HTMLElement>(`[data-item="${selectedId}"]`)
      setLens(el && { top: el.offsetTop, height: el.offsetHeight })
    }
    const observer = new ResizeObserver(measure)
    observer.observe(container)
    measure()
    return () => observer.disconnect()
  }, [selectedId, items])
  return { list, lens }
}

export function Items({ items, flags, selectedId, onSelect, onRemove, removing }: Props) {
  const verified = items.filter((i) => i.status === 'verified')
  const { list, lens } = useLens(selectedId, items)
  return (
    <Panel title="Extracted items" aside={<span className="text-xs text-slate-600">Click an item to see its quote</span>}>
      {verified.length === 0 ? (
        <Empty>No verified items. Nothing will be written to FHIR except the encounter and the note.</Empty>
      ) : (
        <div ref={list} className="relative isolate space-y-4">
          {lens && (
            <div
              aria-hidden="true"
              className="lens"
              style={{ transform: `translateY(${lens.top}px)`, height: lens.height }}
            />
          )}
          {KIND_ORDER.map((kind) => {
            const group = verified.filter((i) => i.kind === kind)
            if (group.length === 0) return null
            return (
              <div key={kind}>
                <h3 className="mb-1.5 text-sm font-semibold text-slate-700">{KIND_LABEL[kind]}</h3>
                <ul className="space-y-2">
                  {group.map((item) => {
                    const { title, detail } = itemTitle(item)
                    return (
                      <li
                        key={item.id}
                        data-item={item.id}
                        data-selected={item.id === selectedId}
                        style={{ viewTransitionName: `item-${item.id}` }}
                        className="tile px-3.5 py-2.5 text-sm"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <button type="button" onClick={() => onSelect(item)} className="text-left">
                            <span className="font-medium">{title}</span>
                            {detail && <span className="text-slate-600"> · {detail}</span>}
                          </button>
                          {onRemove && (
                            <button
                              type="button"
                              disabled={removing}
                              onClick={() => onRemove(item)}
                              className={`${quietButtonClass} shrink-0`}
                            >
                              Remove
                            </button>
                          )}
                        </div>
                        <ul className="mt-1 space-y-0.5">
                          {item.evidence.map((ev, i) => (
                            <li key={i} className="text-xs text-slate-600">
                              L{ev.line}: “{ev.quote}”
                            </li>
                          ))}
                        </ul>
                        {flags
                          .filter((f) => f.item_id === item.id)
                          .map((f) => (
                            <FlagNote key={f.id} flag={f} />
                          ))}
                      </li>
                    )
                  })}
                </ul>
              </div>
            )
          })}
        </div>
      )}
    </Panel>
  )
}

export function RejectedItems({ items, selectedId, onSelect }: Pick<Props, 'items' | 'selectedId' | 'onSelect'>) {
  const rejected = items.filter((i) => i.status === 'rejected')
  return (
    <Panel title={`Rejected items (${rejected.length})`}>
      {rejected.length === 0 ? (
        <Empty>Every extracted item passed the evidence checks.</Empty>
      ) : (
        <ul className="space-y-2 text-sm">
          {rejected.map((item) => {
            const { title, detail } = itemTitle(item)
            return (
              <li
                key={item.id}
                className={`tile px-3.5 py-2.5 ${item.id === selectedId ? 'ring-2 ring-accent' : ''}`}
              >
                <button type="button" onClick={() => onSelect(item)} className="text-left">
                  <span className="text-slate-600 line-through">{title}</span>
                  {detail && <span className="text-slate-600"> · {detail}</span>}
                </button>
                <p className="mt-1 text-xs text-red-800">Rejected: {item.rejection_reason}</p>
              </li>
            )
          })}
        </ul>
      )}
    </Panel>
  )
}

export function RemovedItems({ items }: { items: Item[] }) {
  const removed = items.filter((i) => i.status === 'removed')
  if (removed.length === 0) return null
  return (
    <p className="text-xs text-slate-600">
      Removed by you: {removed.map((i) => itemTitle(i).title).join(', ')}
    </p>
  )
}
