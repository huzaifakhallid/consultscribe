import { useConsultations } from '../api/hooks'
import { Empty, ErrorBox, Loading, Panel, StatusBadge } from './ui'

export function ConsultationList() {
  const list = useConsultations()
  return (
    <Panel title="Consultations">
      {list.isPending && <Loading what="consultations" />}
      {list.isError && <ErrorBox title="Could not load consultations" message={list.error.message} />}
      {list.data?.length === 0 && <Empty>No consultations yet. Upload a mock recording to start.</Empty>}
      {list.data && list.data.length > 0 && (
        <table className="w-full text-left text-sm">
          <thead className="text-xs text-slate-600">
            <tr>
              <th className="pb-2 font-medium">#</th>
              <th className="pb-2 font-medium">Patient</th>
              <th className="pb-2 font-medium">Status</th>
              <th className="pb-2 font-medium">Uploaded</th>
            </tr>
          </thead>
          <tbody>
            {list.data.map((c) => (
              <tr key={c.id} className="border-t border-slate-400/25 transition-colors hover:bg-white/60">
                <td className="py-2">
                  <a className="text-accent hover:underline" href={`#/consultations/${c.id}`}>
                    {c.id}
                  </a>
                </td>
                <td className="py-2">{c.patient_fhir_id}</td>
                <td className="py-2">
                  <StatusBadge status={c.status} />
                </td>
                <td className="py-2 text-slate-600">{new Date(c.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </Panel>
  )
}
