import { useState } from 'react'
import type { Sentence, SentenceIn } from '../api/client'
import { useSaveNote } from '../api/hooks'
import { SECTIONS, SECTION_LABEL } from '../lib/labels'
import { ErrorBox, Panel, buttonClass, quietButtonClass } from './ui'

type Draft = SentenceIn & { key: string }

const toDraft = (note: Sentence[]): Draft[] =>
  [...note]
    .sort((a, b) => SECTIONS.indexOf(a.section) - SECTIONS.indexOf(b.section) || a.position - b.position)
    .map((s) => ({ key: `s${s.id}`, section: s.section, text: s.text, item_ids: s.item_ids }))

const same = (a: Draft[], b: Draft[]) =>
  a.length === b.length && a.every((d, i) => d.text === b[i].text && d.section === b[i].section)

type Props = {
  consultationId: number
  note: Sentence[]
  editable: boolean
  onDirtyChange: (dirty: boolean) => void
}

export function NoteEditor({ consultationId, note, editable, onDirtyChange }: Props) {
  const save = useSaveNote(consultationId)
  const [saved, setSaved] = useState(() => toDraft(note))
  const [draft, setDraft] = useState(saved)
  const [counter, setCounter] = useState(0)

  if (!same(saved, toDraft(note))) {
    const fresh = toDraft(note)
    setSaved(fresh)
    setDraft(fresh)
  }
  const dirty = !same(draft, saved)

  const update = (next: Draft[]) => {
    setDraft(next)
    onDirtyChange(!same(next, saved))
  }

  const add = (section: Draft['section']) => {
    setCounter(counter + 1)
    update([...draft, { key: `new${counter}`, section, text: '', item_ids: [] }])
  }

  const submit = () =>
    save.mutate(
      draft.map(({ section, text, item_ids }) => ({ section, text, item_ids })),
      { onSuccess: () => onDirtyChange(false) },
    )

  return (
    <Panel
      title="SOAP note"
      aside={
        editable && (
          <button type="button" className={buttonClass} disabled={!dirty || save.isPending} onClick={submit}>
            {save.isPending ? 'Saving…' : dirty ? 'Save note' : 'Saved'}
          </button>
        )
      }
    >
      <div className="space-y-4 text-sm">
        {SECTIONS.map((section) => {
          const rows = draft.filter((d) => d.section === section)
          return (
            <div key={section}>
              <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
                {SECTION_LABEL[section]}
              </h3>
              {rows.length === 0 && !editable && <p className="text-slate-400">Nothing recorded.</p>}
              <ul className="space-y-1.5">
                {rows.map((row) => (
                  <li key={row.key} className="flex items-start gap-2">
                    {editable ? (
                      <>
                        <textarea
                          rows={1}
                          value={row.text}
                          onChange={(e) =>
                            update(draft.map((d) => (d.key === row.key ? { ...d, text: e.target.value } : d)))
                          }
                          className="min-h-9 flex-1 resize-y rounded-md border border-slate-300 px-2.5 py-1.5"
                        />
                        <button
                          type="button"
                          className={`${quietButtonClass} px-2 text-xs`}
                          onClick={() => update(draft.filter((d) => d.key !== row.key))}
                        >
                          Delete
                        </button>
                      </>
                    ) : (
                      <p>{row.text}</p>
                    )}
                  </li>
                ))}
              </ul>
              {editable && (
                <button type="button" className="mt-1.5 text-xs text-accent hover:underline" onClick={() => add(section)}>
                  Add sentence
                </button>
              )}
            </div>
          )
        })}
        {save.isError && <ErrorBox title="Note not saved" message={save.error.message} />}
      </div>
    </Panel>
  )
}
