import { useState, type FormEvent } from 'react'
import { useCreateConsultation, usePatients } from '../api/hooks'
import { goTo } from '../lib/route'
import { ErrorBox, Loading, Panel, buttonClass } from './ui'

export function NewConsultation() {
  const patients = usePatients()
  const create = useCreateConsultation()
  const [patient, setPatient] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [isMock, setIsMock] = useState(false)

  const submit = (e: FormEvent) => {
    e.preventDefault()
    if (!file) return
    create.mutate({ patient, audio: file }, { onSuccess: (c) => goTo(`/consultations/${c.id}`) })
  }

  return (
    <Panel title="New consultation">
      {patients.isPending && <Loading what="demo patients" />}
      {patients.isError && <ErrorBox title="Demo patients unavailable" message={patients.error.message} />}
      {patients.data && (
        <form onSubmit={submit} className="space-y-4 text-sm">
          <label className="block">
            <span className="mb-1 block font-medium text-slate-700">Demo patient</span>
            <select
              required
              value={patient}
              onChange={(e) => setPatient(e.target.value)}
              className="w-full rounded-md border border-slate-300 bg-white px-3 py-2"
            >
              <option value="">Choose a patient</option>
              {patients.data.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.id})
                </option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="mb-1 block font-medium text-slate-700">Recording (up to 6 minutes)</span>
            <input
              required
              type="file"
              accept="audio/*,.m4a"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="block w-full text-slate-700 file:mr-3 file:rounded-md file:border-0 file:bg-accent-soft file:px-3 file:py-1.5 file:text-accent"
            />
          </label>
          <label className="flex items-start gap-2">
            <input
              required
              type="checkbox"
              checked={isMock}
              onChange={(e) => setIsMock(e.target.checked)}
              className="mt-0.5"
            />
            <span className="text-slate-700">
              This is a mock consultation with invented details. No real patient data.
            </span>
          </label>
          {create.isError && <ErrorBox title="Upload failed" message={create.error.message} />}
          <button type="submit" disabled={create.isPending || !isMock} className={buttonClass}>
            {create.isPending ? 'Uploading…' : 'Upload and process'}
          </button>
        </form>
      )}
    </Panel>
  )
}
