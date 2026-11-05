from app.pipeline.note import check_note, note_row
from app.pipeline.schemas import Evidence, Medication, SoapNote, Symptom
from app.pipeline.verify import CheckedItem

ITEMS = [
    CheckedItem(
        1,
        "symptom",
        Symptom(
            name="Fever",
            assertion="present",
            duration="3 days",
            severity=None,
            evidence=[Evidence(line=2, quote="fever for 3 days")],
        ),
        None,
    ),
    CheckedItem(
        2,
        "medication",
        Medication(
            name="Paracetamol",
            status="prescribed",
            dose="500 milligrams",
            route=None,
            frequency="every 6 hours",
            duration=None,
            evidence=[Evidence(line=4, quote="paracetamol 500 milligrams every 6 hours")],
        ),
        None,
    ),
]


def note(*sentences: tuple[str, str, list[str]]) -> SoapNote:
    return SoapNote.model_validate(
        {"sentences": [{"section": a, "text": b, "item_ids": c} for a, b, c in sentences]}
    )


def test_grounded_sentences_kept_with_positions() -> None:
    result = check_note(
        note(
            ("subjective", "Fever for 3 days.", ["i1"]),
            ("plan", "Paracetamol 500 mg every 6 hours.", ["i2"]),
            ("plan", "Paracetamol prescribed.", ["i2"]),
        ),
        ITEMS,
    )
    assert result.dropped == 0
    assert [(s.section, s.position, s.item_seqs) for s in result.sentences] == [
        ("subjective", 0, [1]),
        ("plan", 0, [2]),
        ("plan", 1, [2]),
    ]


def test_unknown_item_id_dropped() -> None:
    result = check_note(note(("plan", "Rest.", ["i9"])), ITEMS)
    assert (result.sentences, result.dropped) == ([], 1)


def test_sentence_citing_nothing_dropped() -> None:
    assert check_note(note(("plan", "Rest.", [])), ITEMS).dropped == 1


def test_number_not_in_cited_items_dropped() -> None:
    assert check_note(note(("plan", "Paracetamol 1000 mg.", ["i2"])), ITEMS).dropped == 1


def test_number_from_another_item_dropped() -> None:
    assert check_note(note(("subjective", "Fever for 500 days.", ["i1"])), ITEMS).dropped == 1


def test_note_writer_sees_the_quotes() -> None:
    assert '"quotes": ["fever for 3 days"]' in note_row(ITEMS[0])
