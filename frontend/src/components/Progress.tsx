import { STAGES, stageLabel } from '../lib/labels'
import { Panel } from './ui'

const DOT = { Done: 'bg-accent', Running: 'scale-125 bg-accent', Waiting: 'bg-slate-300' }

export function Progress({ stage }: { stage: string | null }) {
  const current = stage ? STAGES.indexOf(stage) : 0
  return (
    <Panel title="Processing">
      <ol className="relative text-sm">
        <span aria-hidden="true" className="absolute bottom-4.5 left-[5px] top-4.5 w-0.5 rounded bg-slate-300" />
        <span
          aria-hidden="true"
          className="rail absolute bottom-4.5 left-[5px] top-4.5 w-0.5 rounded bg-accent"
          style={{ transform: `scaleY(${current / (STAGES.length - 1)})` }}
        />
        {STAGES.map((s, i) => {
          const state = i < current ? 'Done' : i === current ? 'Running' : 'Waiting'
          return (
            <li key={s} className="flex h-9 items-center gap-4">
              <span data-state={state} className={`stage-dot relative size-3 shrink-0 rounded-full ${DOT[state]}`} />
              <span
                className={`flex-1 transition-colors duration-500 ${
                  state === 'Running' ? 'font-medium text-slate-900' : 'text-slate-600'
                }`}
              >
                {stageLabel(s)}
              </span>
              <span className={`text-xs font-medium ${state === 'Running' ? 'text-accent' : 'text-slate-600'}`}>
                {state}
              </span>
            </li>
          )
        })}
      </ol>
      <p className="mt-4 text-xs text-slate-600">This page updates by itself. It usually takes a few minutes.</p>
    </Panel>
  )
}
