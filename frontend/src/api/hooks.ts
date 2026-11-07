import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { withTransition } from '../lib/motion'
import { api, call, type Detail, type SentenceIn } from './client'

export const usePatients = () =>
  useQuery({ queryKey: ['patients'], queryFn: () => call(api.GET('/api/patients')) })

export const useConsultations = () =>
  useQuery({ queryKey: ['consultations'], queryFn: () => call(api.GET('/api/consultations')) })

export const useConsultation = (id: number) =>
  useQuery({
    queryKey: ['consultation', id],
    queryFn: () =>
      call(api.GET('/api/consultations/{consultation_id}', { params: { path: { consultation_id: id } } })),
    refetchInterval: (query) => (query.state.data?.status === 'processing' ? 2000 : false),
  })

export const useFhirRecords = (id: number, enabled: boolean) =>
  useQuery({
    queryKey: ['fhir', id],
    enabled,
    queryFn: () =>
      call(api.GET('/api/consultations/{consultation_id}/fhir', { params: { path: { consultation_id: id } } })),
  })

export function useCreateConsultation() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (input: { patient: string; audio: File }) => {
      const form = new FormData()
      form.append('patient', input.patient)
      form.append('audio', input.audio)
      form.append('is_mock', 'true')
      return call(
        api.POST('/api/consultations', {
          body: { patient: input.patient, audio: '', is_mock: true },
          bodySerializer: () => form,
        }),
      )
    },
    onSuccess: () => client.invalidateQueries({ queryKey: ['consultations'] }),
  })
}

function useDetailMutation<V>(id: number, fn: (vars: V) => Promise<Detail>) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: fn,
    onSuccess: (detail) => withTransition(() => client.setQueryData(['consultation', id], detail)),
    onError: () => client.invalidateQueries({ queryKey: ['consultation', id] }),
  })
}

export const useRemoveItem = (id: number) =>
  useDetailMutation(id, (itemId: number) =>
    call(
      api.DELETE('/api/consultations/{consultation_id}/items/{item_id}', {
        params: { path: { consultation_id: id, item_id: itemId } },
      }),
    ),
  )

export const useSaveNote = (id: number) =>
  useDetailMutation(id, (sentences: SentenceIn[]) =>
    call(
      api.PUT('/api/consultations/{consultation_id}/note', {
        params: { path: { consultation_id: id } },
        body: { sentences },
      }),
    ),
  )

export const useApprove = (id: number) =>
  useDetailMutation(id, () =>
    call(api.POST('/api/consultations/{consultation_id}/approve', { params: { path: { consultation_id: id } } })),
  )

export const useSession = () =>
  useQuery({ queryKey: ['session'], queryFn: () => call(api.GET('/api/session')) })

export function useLogin() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (password: string) => call(api.POST('/api/login', { body: { password } })),
    onSuccess: (session) => {
      client.setQueryData(['session'], session)
      client.invalidateQueries({ predicate: (q) => q.queryKey[0] !== 'session' })
    },
  })
}
