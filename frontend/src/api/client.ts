import createClient from 'openapi-fetch'
import type { components, paths } from './schema'

export type Schemas = components['schemas']
export type Patient = Schemas['PatientOut']
export type Summary = Schemas['ConsultationSummary']
export type Detail = Schemas['ConsultationDetail']
export type Item = Schemas['ItemOut']
export type Flag = Schemas['FlagOut']
export type Line = Schemas['LineOut']
export type Sentence = Schemas['SentenceOut']
export type SentenceIn = Schemas['SentenceIn']
export type FhirRecords = Schemas['FhirRecords']
export type Kind = Item['kind']
export type Section = Sentence['section']

export const api = createClient<paths>({ baseUrl: '' })

export class ApiError extends Error {
  readonly code: string
  constructor(code: string, message: string) {
    super(message)
    this.code = code
  }
}

const UNREACHABLE =
  'The backend is not responding. Check that it is running on port 8000, then try again.'

type Result<T> = { data?: T; error?: unknown; response: Response }

function isErrorBody(body: unknown): body is { error: { code: string; message: string } } {
  if (typeof body !== 'object' || body === null || !('error' in body)) return false
  const inner = (body as { error: unknown }).error
  return typeof inner === 'object' && inner !== null && 'message' in inner && 'code' in inner
}

/** Turn an openapi-fetch result into data, or throw an ApiError with a readable message. */
export async function call<T>(request: Promise<Result<T>>): Promise<T> {
  let result: Result<T>
  try {
    result = await request
  } catch {
    throw new ApiError('unreachable', UNREACHABLE)
  }
  if (result.data !== undefined && result.response.ok) return result.data
  if (isErrorBody(result.error)) throw new ApiError(result.error.error.code, result.error.error.message)
  if (result.response.status >= 500) throw new ApiError('unreachable', UNREACHABLE)
  throw new ApiError('http_error', `The request failed with HTTP ${result.response.status}.`)
}
