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
    <div className="mt-2 rounded border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-xs text-amber-950">
      <p className="font-semibold">Flag: {FLAG_LABEL[flag.code] ?? flag.code}</p>
      <p>{flag.message}</p>
      {flag.fhir_reference && <p className="mt-0.5 text-amber-800">Record: {flag.fhir_reference}</p>}
    </div>
  )
}

export function Items({ items, flags, selectedId, onSelect, onRemove, removing }: Props) {
  const verified = items.filter((i) => i.status === 'verified')
  return (
    <Panel title="Extracted items" aside={<span className="text-xs text-slate-500">Click an item to see its quote</span>}>
      {verified.length === 0 ? (
        <Empty>No verified items. Nothing will be written to FHIR except the encounter and the note.</Empty>
      ) : (
        <div className="space-y-4">
          {KIND_ORDER.map((kind) => {
            const group = verified.filter((i) => i.kind === kind)
            if (group.length === 0) return null
            return (
              <div key={kind}>
                <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">{KIND_LABEL[kind]}</h3>
                <ul className="space-y-2">
                  {group.map((item) => {
                    const { title, detail } = itemTitle(item)
                    const selected = item.id === selectedId
                    return (
                      <li
                        key={item.id}
                        className={`rounded-md border px-3 py-2 text-sm ${
                          selected ? 'border-accent bg-accent-soft/40' : 'border-slate-200'
                        }`}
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
                              className={`${quietButtonClass} shrink-0 px-2 py-0.5 text-xs`}
                            >
                              Remove
                            </button>
                          )}
                        </div>
                        <ul className="mt-1 space-y-0.5">
                          {item.evidence.map((ev, i) => (
                            <li key={i} className="text-xs text-slate-500">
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
                className={`rounded-md border px-3 py-2 ${item.id === selectedId ? 'border-accent' : 'border-slate-200'}`}
              >
                <button type="button" onClick={() => onSelect(item)} className="text-left">
                  <span className="text-slate-500 line-through">{title}</span>
                  {detail && <span className="text-slate-400"> · {detail}</span>}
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
    <p className="text-xs text-slate-500">
      Removed by you: {removed.map((i) => itemTitle(i).title).join(', ')}
    </p>
  )
}
