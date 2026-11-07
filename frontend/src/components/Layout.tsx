import type { ReactNode } from 'react'

export function Layout({ children }: { children: ReactNode }) {
  return (
    <div className="mx-auto min-h-screen max-w-7xl px-4 pb-10 pt-3 sm:px-6">
      <div className="backdrop" aria-hidden="true">
        <span />
        <span />
        <span />
      </div>
      <svg className="absolute size-0" aria-hidden="true">
        <filter id="liquid">
          <feTurbulence type="fractalNoise" baseFrequency="0.012 0.03" numOctaves="1" seed="4" />
          <feDisplacementMap in="SourceGraphic" scale="34" xChannelSelector="R" yChannelSelector="G" />
        </filter>
      </svg>
      <header className="glass-bar flex flex-wrap items-center justify-between gap-x-4 px-6 py-3">
        <a href="#/" className="text-base font-semibold text-slate-900">
          ConsultScribe
        </a>
        <p className="text-xs text-slate-700">Demo. Mock consultations only. Not a medical device.</p>
      </header>
      <main className="pt-7">{children}</main>
    </div>
  )
}
