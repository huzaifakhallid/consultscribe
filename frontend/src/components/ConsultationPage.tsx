import { useState } from 'react'
import type { Item } from '../api/client'
import { useApprove, useConsultation, useRemoveItem } from '../api/hooks'
import { AgentChecks } from './AgentChecks'
import { FhirRecords } from './FhirRecords'
import { Items, RejectedItems, RemovedItems } from './Items'
import { NoteEditor } from './NoteEditor'
import { Progress } from './Progress'
import { Transcript } from './Transcript'
import { ErrorBox, Loading, StatusBadge, buttonClass } from './ui'

export function ConsultationPage({ id }: { id: number }) {
  const consultation = useConsultation(id)
  const remove = useRemoveItem(id)
  const approve = useApprove(id)
  const [selected, setSelected] = useState<Item | null>(null)
  const [noteDirty, setNoteDirty] = useState(false)

  if (consultation.isPending) return <Loading what="the consultation" />
  if (consultation.isError) return <ErrorBox title="Could not load the consultation" message={consultation.error.message} />
  const c = consultation.data
  const editable = c.status === 'in_review'

  return (
    <div className="space-y-5">
      <div className="rise flex flex-wrap items-center gap-x-3 gap-y-1 px-2">
        <a href="#/" className="text-sm text-accent hover:underline">
          All consultations
        </a>
        <h1 className="text-2xl font-semibold tracking-tight">Consultation {c.id}</h1>
        <StatusBadge status={c.status} />
        <span className="text-sm text-slate-600">Patient {c.patient_fhir_id}</span>
      </div>

      {c.status === 'processing' && <Progress stage={c.stage} />}

      {c.status === 'failed' && (
        <ErrorBox title="Processing failed" message={c.error ?? 'Unknown error.'}>
          <p className="mt-2">
            Fix the problem above, then <a href="#/" className="underline">upload the recording again</a>.
          </p>
        </ErrorBox>
      )}

      {c.status !== 'processing' && c.status !== 'failed' && (
        <>
          <div className="stagger grid gap-5 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
            <div className="lg:sticky lg:top-24 lg:self-start">
              <Transcript lines={c.lines} selected={selected} />
            </div>
            <div className="stagger space-y-5">
              <Items
                items={c.items}
                flags={c.flags}
                selectedId={selected?.id ?? null}
                onSelect={setSelected}
                onRemove={editable ? (item) => remove.mutate(item.id) : undefined}
                removing={remove.isPending}
              />
              {remove.isError && <ErrorBox title="Item not removed" message={remove.error.message} />}
              <RemovedItems items={c.items} />
              <RejectedItems items={c.items} selectedId={selected?.id ?? null} onSelect={setSelected} />
              <AgentChecks calls={c.tool_calls} />
            </div>
          </div>

          <NoteEditor consultationId={id} note={c.note} editable={editable} onDirtyChange={setNoteDirty} />

          {(c.status === 'in_review' || c.status === 'approving') && (
            <div className="flex flex-wrap items-center gap-3 glass rise p-5">
              <button
                type="button"
                className={buttonClass}
                disabled={approve.isPending || noteDirty}
                onClick={() => approve.mutate(undefined)}
              >
                {approve.isPending ? 'Writing to FHIR…' : c.status === 'approving' ? 'Approve again' : 'Approve and write to FHIR'}
              </button>
              <p className="text-sm text-slate-600">
                {noteDirty
                  ? 'Save the note before approving.'
                  : c.status === 'approving'
                    ? 'The last approval did not finish. Approving again will not create duplicates.'
                    : 'Nothing is written to the FHIR server until you approve.'}
              </p>
              {approve.isError && (
                <div className="w-full">
                  <ErrorBox title="Approval failed" message={approve.error.message} />
                </div>
              )}
            </div>
          )}

          {c.status === 'approved' && <FhirRecords consultationId={id} reveal={approve.isSuccess} />}
        </>
      )}
    </div>
  )
}
