import type { ReactNode } from 'react'

export function Panel({ title, children, aside }: { title: string; children: ReactNode; aside?: ReactNode }) {
  return (
    <section className="glass rise">
      <header className="flex items-center justify-between gap-3 px-5 pb-1 pt-4">
        <h2 className="text-base font-semibold text-slate-800">{title}</h2>
        {aside}
      </header>
      <div className="px-5 pb-5 pt-3">{children}</div>
    </section>
  )
}

export function ErrorBox({ title, message, children }: { title: string; message: string; children?: ReactNode }) {
  return (
    <div role="alert" className="rise rounded-2xl border border-red-300 bg-red-50/90 px-4 py-3 text-sm text-red-900">
      <p className="font-semibold">Error: {title}</p>
      <p className="mt-1">{message}</p>
      {children}
    </div>
  )
}

export function Loading({ what }: { what: string }) {
  return <p className="waiting text-sm text-slate-600">Loading {what}…</p>
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="text-sm text-slate-600">{children}</p>
}

const STATUS_STYLE: Record<string, string> = {
  processing: 'bg-accent-soft text-accent',
  in_review: 'bg-accent-soft text-accent',
  approving: 'bg-amber-100 text-amber-900',
  approved: 'bg-slate-300/60 text-slate-800',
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
    <span className={`rounded-full px-2.5 py-0.5 transition-colors duration-500 text-xs font-medium ${STATUS_STYLE[status] ?? ''}`}>
      {STATUS_LABEL[status] ?? status}
    </span>
  )
}

export const buttonClass = 'btn'

export const quietButtonClass = 'btn-quiet'
