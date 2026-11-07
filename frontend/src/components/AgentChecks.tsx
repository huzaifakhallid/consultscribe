import type { Schemas } from '../api/client'
import { Empty, Panel } from './ui'

const TOOL_LABEL: Record<string, string> = {
  get_patient_history: 'Read patient history',
  search_medication: 'Looked up medication',
  raise_flag: 'Raised flag',
}

function argsText(raw: string): string {
  const args = JSON.parse(raw) as Record<string, string | null>
  return Object.values(args).filter(Boolean).join(' · ')
}

export function AgentChecks({ calls }: { calls: Schemas['ToolCallOut'][] }) {
  return (
    <Panel title="What the agent checked">
      {calls.length === 0 ? (
        <Empty>The agent made no checks.</Empty>
      ) : (
        <ol className="space-y-2 text-sm">
          {calls.map((c) => (
            <li key={c.position}>
              <p className="font-medium text-slate-700">
                {TOOL_LABEL[c.tool] ?? c.tool}
                {argsText(c.arguments) && <span className="font-normal text-slate-600"> · {argsText(c.arguments)}</span>}
              </p>
              <p className="line-clamp-3 break-words text-xs text-slate-600">{c.result}</p>
            </li>
          ))}
        </ol>
      )}
      <p className="mt-3 text-xs text-slate-600">
        Flags are advice for the doctor. ConsultScribe does not check drug interactions.
      </p>
    </Panel>
  )
}
