import type { Item, Kind, Section } from '../api/client'

export const KIND_LABEL: Record<Kind, string> = {
  symptom: 'Symptoms',
  finding: 'Findings',
  diagnosis: 'Diagnoses',
  medication: 'Medications',
  follow_up: 'Follow-ups',
}

export const KIND_ORDER: Kind[] = ['symptom', 'finding', 'diagnosis', 'medication', 'follow_up']

export const SECTION_LABEL: Record<Section, string> = {
  subjective: 'Subjective',
  objective: 'Objective',
  assessment: 'Assessment',
  plan: 'Plan',
}

export const SECTIONS: Section[] = ['subjective', 'objective', 'assessment', 'plan']

export const FLAG_LABEL: Record<string, string> = {
  allergy_conflict: 'Allergy conflict',
  duplicate_medication: 'Duplicate medication',
  history_conflict: 'History conflict',
  medication_not_recognised: 'Medication not recognised',
  missing_dose: 'Missing dose',
}

export const STAGES = ['transcribe', 'label speakers', 'extract', 'verify', 'note', 'agent']

const STAGE_LABEL: Record<string, string> = {
  transcribe: 'Transcribing the audio',
  'label speakers': 'Labelling doctor and patient',
  extract: 'Extracting clinical items',
  verify: 'Checking every quote',
  note: 'Writing the SOAP note',
  agent: 'Checking patient history',
}

export const stageLabel = (stage: string) => STAGE_LABEL[stage] ?? stage

function join(parts: (string | null | undefined)[]): string {
  return parts.filter(Boolean).join(', ')
}

/** One-line description of an item, built only from its own fields. */
export function itemTitle(item: Item): { title: string; detail: string } {
  const d = item.data
  switch (item.kind) {
    case 'symptom':
      return {
        title: (d.assertion === 'absent' ? 'No ' : '') + (d.name ?? ''),
        detail: join([d.assertion === 'absent' ? 'denied' : null, d.duration, d.severity]),
      }
    case 'finding':
      return { title: d.name ?? '', detail: join([[d.value, d.unit].filter(Boolean).join(' ')]) }
    case 'diagnosis':
      return { title: d.name ?? '', detail: d.certainty ?? '' }
    case 'medication':
      return { title: d.name ?? '', detail: join([d.status, d.dose, d.route, d.frequency, d.duration]) }
    case 'follow_up':
      return { title: d.instruction ?? '', detail: d.timeframe ?? '' }
  }
}
