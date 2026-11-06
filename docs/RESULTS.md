# Results

**Draft counts, not yet confirmed.** Claude compared the output with the human transcripts. They still
need checking by hand.

Four PriMock57 consultations, never used for tuning, run once each. The doctor and
patient tracks were mixed into one file. The prompts did not change after the run.

Prompt versions used: speakers-v1, extract-v1, note-v2, agent-v2

| Consultation | Minutes | Items shown | Unsupported | Wrongly rejected | Important facts missed |
|---|---|---|---|---|---|
| day3_consultation06 | 3:49 | 6 | 0 | 2 of 2 | 6 |
| day5_consultation12 | 5:26 | 7 | 0 | 2 of 2 | 6 |
| day2_consultation01 | 5:29 | 11 | 1 | 0 of 0 | 4 |
| **Total, completed runs** | 14:44 | **24** | **1** | **4 of 4** | **16** |
| day3_consultation08 (failed) | 5:44 | 0 | - | - | - |

day3_consultation08 failed in the agent stage, so the doctor saw an error and no items. Before it
failed, it had 15 verified items (0 unsupported), 2 rejected items (both wrongly) and 5 missed facts.

Definitions:
- **Items shown**: verified items on the review screen.
- **Unsupported**: shown items that the human transcript does not support.
- **Wrongly rejected**: rejected items that the human transcript does support.
- **Important facts missed**: facts a clinician would need in the note that no item captured. A
  wrongly rejected item is not counted again here.

## What was counted

**Unsupported (1)**
- day2_consultation01: "left ear hearing loss" as a suspected diagnosis. The doctor never made it. The
  doctor-quote rule passed because the patient's answer was merged into a line labelled doctor.

**Wrongly rejected (4, plus 2 in the failed run)**
- day3_consultation06: suspected anaphylaxis; call the ambulance and go to hospital.
- day5_consultation12: no blurred vision; call back if it gets worse.
- day3_consultation08: no wheeze; get in touch if symptoms last over three weeks.

**Important facts missed (16, plus 5 in the failed run)**
- day3_consultation06: wasp sting; started 15 minutes ago; blotchy rash; eczema; penicillin allergy;
  possible urticaria.
- day5_consultation12: left side, at the back; throbbing with a gradual start; no light sensitivity or
  numbness; ibuprofen did not help; stronger painkiller to replace ibuprofen; mother has migraines.
- day2_consultation01: nausea; on and off, set off by TV or music; a similar episode a year ago;
  possible wax blockage to rule out.
- day3_consultation08: diabetes; high blood pressure; lasted five days; headache; no enlarged tonsils
  or neck glands.

## Notes on failures

1. **All 6 rejections were wrong.** The facts were real, but the model shortened, joined or changed
   the quote, or gave the wrong line, so the exact match failed. Two were urgent: the suspected
   anaphylaxis and the ambulance advice. They appear under "Rejected items" but not in the note.
2. **There is no item kind for allergies, past conditions or family history.** A penicillin allergy
   spoken aloud was missed, and the agent only sees allergies already in the FHIR record.
3. **Speakers get merged.** Whisper sometimes leaves out the punctuation, so a long exchange becomes one line
   with one speaker. This weakens the rule that a diagnosis must quote the doctor.
4. **The agent can use up its 8 tool calls.** With five medicines it also looked up the ones the
   patient already takes, and one of them twice. The whole consultation then failed.
5. **The note can misread an item.** In day3_consultation08 it said the patient "would like
   paracetamol". They had already taken it.

Borderline cases counted as supported: "lip swelling absent" and "throat swelling absent"
(day3_consultation06), where the quote is the doctor's question and not the patient's answer.
