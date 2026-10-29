import { STAGES, stageLabel } from '../lib/labels'
import { Panel } from './ui'

export function Progress({ stage }: { stage: string | null }) {
  const current = stage ? STAGES.indexOf(stage) : 0
  return (
    <Panel title="Processing">
      <ol className="space-y-2 text-sm">
        {STAGES.map((s, i) => {
          const state = i < current ? 'Done' : i === current ? 'Running' : 'Waiting'
          return (
            <li key={s} className="flex items-center gap-3">
              <span
                className={`w-16 text-xs font-medium ${
                  state === 'Done' ? 'text-slate-500' : state === 'Running' ? 'text-accent' : 'text-slate-400'
                }`}
              >
                {state}
              </span>
              <span className={state === 'Waiting' ? 'text-slate-400' : 'text-slate-800'}>{stageLabel(s)}</span>
            </li>
          )
        })}
      </ol>
      <p className="mt-4 text-xs text-slate-500">This page updates by itself. Long recordings can take a minute or two.</p>
    </Panel>
  )
}
