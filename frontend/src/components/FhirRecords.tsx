import { useEffect, useRef, useState } from 'react'
import { useFhirRecords } from '../api/hooks'
import { scrollBehavior } from '../lib/motion'
import { ErrorBox, Loading, Panel, quietButtonClass } from './ui'

type Resource = Record<string, unknown>

function text(value: unknown, ...path: (string | number)[]): string {
  let at: unknown = value
  for (const key of path) {
    if (at === null || typeof at !== 'object') return ''
    at = (at as Record<string | number, unknown>)[key]
  }
  return typeof at === 'string' || typeof at === 'number' ? String(at) : ''
}

function quantity(r: Resource, ...path: (string | number)[]): string {
  return [text(r, ...path, 'value'), text(r, ...path, 'unit')].filter(Boolean).join(' ')
}

function describe(r: Resource): { title: string; rows: [string, string][] } {
  switch (r.resourceType) {
    case 'Encounter':
      return { title: 'Encounter', rows: [['Status', text(r, 'status')], ['Started', text(r, 'period', 'start')]] }
    case 'Condition':
      return {
        title: text(r, 'category', 0, 'text') === 'Symptom' ? 'Symptom' : 'Diagnosis',
        rows: [
          ['Name', text(r, 'code', 'text')],
          ['Verification', text(r, 'verificationStatus', 'coding', 0, 'code')],
        ],
      }
    case 'Observation': {
      const parts = Array.isArray(r.component)
        ? (r.component as Resource[]).map((_, i) => text(r, 'component', i, 'valueQuantity', 'value')).join('/') + ' mmHg'
        : quantity(r, 'valueQuantity') || text(r, 'valueString')
      return {
        title: 'Observation',
        rows: [
          ['Name', text(r, 'code', 'text')],
          ['Value', parts],
          ['LOINC', text(r, 'code', 'coding', 0, 'code') || 'none'],
        ],
      }
    }
    case 'MedicationRequest':
      return {
        title: 'Medication request',
        rows: [
          ['Medication', text(r, 'medicationCodeableConcept', 'text')],
          ['Dosage', text(r, 'dosageInstruction', 0, 'text') || 'not stated'],
          ['Intent', text(r, 'intent')],
        ],
      }
    case 'DocumentReference':
      return {
        title: 'SOAP note',
        rows: [['Note', decodeNote(text(r, 'content', 0, 'attachment', 'data'))]],
      }
    default:
      return { title: String(r.resourceType), rows: [] }
  }
}

function decodeNote(b64: string): string {
  const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0))
  return new TextDecoder().decode(bytes)
}

function RecordCard({ resource }: { resource: Resource }) {
  const [showJson, setShowJson] = useState(false)
  const { title, rows } = describe(resource)
  return (
    <li className="tile rise p-4 text-sm">
      <div className="flex items-center justify-between">
        <p className="font-semibold">
          {title} <span className="font-normal text-slate-600">{String(resource.resourceType)}/{String(resource.id)}</span>
        </p>
        <button type="button" className={quietButtonClass} onClick={() => setShowJson(!showJson)}>
          {showJson ? 'Hide JSON' : 'View JSON'}
        </button>
      </div>
      <dl className="mt-2 grid grid-cols-[7rem_1fr] gap-x-3 gap-y-1">
        {rows.map(([k, v]) => (
          <div key={k} className="contents">
            <dt className="text-slate-600">{k}</dt>
            <dd className="whitespace-pre-line">{v}</dd>
          </div>
        ))}
      </dl>
      {showJson && (
        <pre className="rise mt-3 max-h-80 overflow-auto rounded-xl bg-white/80 p-3 text-xs">{JSON.stringify(resource, null, 2)}</pre>
      )}
    </li>
  )
}

/** `reveal` scrolls here now and again once the records load, for when the doctor has just approved. */
export function FhirRecords({ consultationId, reveal }: { consultationId: number; reveal: boolean }) {
  const records = useFhirRecords(consultationId, true)
  const top = useRef<HTMLDivElement>(null)
  const loaded = !records.isPending
  useEffect(() => {
    if (reveal) top.current?.scrollIntoView({ block: 'start', behavior: scrollBehavior() })
  }, [reveal, loaded])
  return (
    <div ref={top} className="scroll-mt-24">
      <Panel title="FHIR records (read back from the server)">
        {records.isPending && <Loading what="FHIR records" />}
        {records.isError && <ErrorBox title="Could not read FHIR records" message={records.error.message} />}
        {records.data && (
          <ul className="stagger grid items-start gap-3 md:grid-cols-2">
            {records.data.resources.map((r) => (
              <RecordCard key={`${String(r.resourceType)}/${String(r.id)}`} resource={r} />
            ))}
          </ul>
        )}
      </Panel>
    </div>
  )
}
