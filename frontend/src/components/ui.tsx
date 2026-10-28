import type { ReactNode } from 'react'

export function Panel({ title, children, aside }: { title: string; children: ReactNode; aside?: ReactNode }) {
  return (
    <section className="rounded-lg border border-slate-200 bg-white">
      <header className="flex items-center justify-between border-b border-slate-200 px-4 py-2.5">
        <h2 className="text-sm font-semibold text-slate-700">{title}</h2>
        {aside}
      </header>
      <div className="p-4">{children}</div>
    </section>
  )
}

export function ErrorBox({ title, message, children }: { title: string; message: string; children?: ReactNode }) {
  return (
    <div role="alert" className="rounded-md border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-900">
      <p className="font-semibold">Error: {title}</p>
      <p className="mt-1">{message}</p>
      {children}
    </div>
  )
}

export function Loading({ what }: { what: string }) {
  return <p className="text-sm text-slate-500">Loading {what}…</p>
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="text-sm text-slate-500">{children}</p>
}

const STATUS_STYLE: Record<string, string> = {
  processing: 'bg-accent-soft text-accent',
  in_review: 'bg-accent-soft text-accent',
  approving: 'bg-amber-100 text-amber-900',
  approved: 'bg-slate-100 text-slate-700',
  failed: 'bg-red-100 text-red-800',
}

const STATUS_LABEL: Record<string, string> = {
  processing: 'Processing',
  in_review: 'In review',
  approving: 'Approving',
  approved: 'Approved',
  failed: 'Failed',
}

export function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`rounded px-2 py-0.5 text-xs font-medium ${STATUS_STYLE[status] ?? ''}`}>
      {STATUS_LABEL[status] ?? status}
    </span>
  )
}

export const buttonClass =
  'rounded-md bg-accent px-3.5 py-2 text-sm font-medium text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-300'

export const quietButtonClass =
  'rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:text-slate-400'
