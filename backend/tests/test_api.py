from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import api, db
from app.fhir.client import FhirRefused, FhirUnreachable
from app.fhir.mapper import Approval
from app.main import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        c.post("/api/login", json={"password": "demo-pass"})
        yield c


def make_review() -> int:
    with Session(db.engine()) as s:
        c = db.Consultation(patient_fhir_id="demo-patient-1", status="in_review", audio_path="x")
        c.lines = [
            db.TranscriptLine(
                line_no=1, speaker="doctor", start_ms=0, text="Take paracetamol 500 milligrams."
            )
        ]
        c.items = [
            db.Item(
                seq=1,
                kind="medication",
                status="verified",
                data={
                    "name": "Paracetamol",
                    "status": "prescribed",
                    "dose": "500 milligrams",
                    "route": None,
                    "frequency": None,
                    "duration": None,
                },
                evidence=[{"line": 1, "quote": "paracetamol 500 milligrams"}],
                rejection_reason=None,
            ),
            db.Item(
                seq=2,
                kind="symptom",
                status="rejected",
                data={
                    "name": "Earache",
                    "assertion": "present",
                    "duration": None,
                    "severity": None,
                },
                evidence=[{"line": 1, "quote": "my ear"}],
                rejection_reason='The quote "my ear" is not in line 1.',
            ),
        ]
        s.add(c)
        s.flush()
        c.note_sentences = [
            db.NoteSentence(
                section="plan", position=0, text="Paracetamol 500 mg.", item_ids=[c.items[0].id]
            )
        ]
        s.commit()
        return c.id


def items_of(client: TestClient, cid: int) -> dict[int, dict]:
    return {i["seq"]: i for i in client.get(f"/api/consultations/{cid}").json()["items"]}


def test_detail_has_lines_items_and_note(client: TestClient) -> None:
    body = client.get(f"/api/consultations/{make_review()}").json()
    assert body["status"] == "in_review"
    assert [i["status"] for i in body["items"]] == ["verified", "rejected"]
    assert body["note"][0]["text"] == "Paracetamol 500 mg."


def test_missing_consultation_uses_error_shape(client: TestClient) -> None:
    r = client.get("/api/consultations/99999")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_upload_must_be_mock(client: TestClient) -> None:
    r = client.post(
        "/api/consultations",
        data={"patient": "demo-patient-1", "is_mock": "false"},
        files={"audio": ("a.m4a", b"123")},
    )
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "not_mock"


def test_upload_needs_demo_patient(client: TestClient) -> None:
    r = client.post(
        "/api/consultations",
        data={"patient": "someone", "is_mock": "true"},
        files={"audio": ("a.m4a", b"123")},
    )
    assert r.json()["error"]["code"] == "unknown_patient"


def test_remove_item_drops_citing_sentences(client: TestClient) -> None:
    cid = make_review()
    med_id = items_of(client, cid)[1]["id"]
    body = client.delete(f"/api/consultations/{cid}/items/{med_id}").json()
    assert body["items"][0]["status"] == "removed"
    assert body["note"] == []


def test_rejected_item_cannot_be_removed(client: TestClient) -> None:
    cid = make_review()
    rejected_id = items_of(client, cid)[2]["id"]
    assert client.delete(f"/api/consultations/{cid}/items/{rejected_id}").status_code == 404


def test_note_save_rejects_unverified_citations(client: TestClient) -> None:
    cid = make_review()
    rejected_id = items_of(client, cid)[2]["id"]
    r = client.put(
        f"/api/consultations/{cid}/note",
        json={
            "sentences": [{"section": "subjective", "text": "Earache.", "item_ids": [rejected_id]}]
        },
    )
    assert r.json()["error"]["code"] == "bad_item"


def test_note_save_replaces_sentences(client: TestClient) -> None:
    cid = make_review()
    r = client.put(
        f"/api/consultations/{cid}/note",
        json={
            "sentences": [
                {"section": "plan", "text": "Rest and fluids.", "item_ids": []},
                {"section": "plan", "text": "  ", "item_ids": []},
            ]
        },
    )
    assert [(n["text"], n["position"]) for n in r.json()["note"]] == [("Rest and fluids.", 0)]


def test_approve_writes_only_verified_items(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    sent: list[Approval] = []
    monkeypatch.setattr(api, "write_approval", lambda a: sent.append(a) or "77")
    cid = make_review()
    body = client.post(f"/api/consultations/{cid}/approve").json()
    assert (body["status"], body["fhir_encounter_id"]) == ("approved", "77")
    assert [i.seq for i in sent[0].items] == [1]
    assert sent[0].note_text == "Plan: Paracetamol 500 mg."


def test_edits_refused_after_approval(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, "write_approval", lambda a: "77")
    cid = make_review()
    client.post(f"/api/consultations/{cid}/approve")
    r = client.put(f"/api/consultations/{cid}/note", json={"sentences": []})
    assert r.json()["error"]["code"] == "not_editable"
    assert client.post(f"/api/consultations/{cid}/approve").status_code == 409


def test_refused_bundle_returns_to_review(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(_: Approval) -> str:
        raise FhirRefused("HTTP 400: bad Condition")

    monkeypatch.setattr(api, "write_approval", refuse)
    cid = make_review()
    r = client.post(f"/api/consultations/{cid}/approve")
    assert r.status_code == 502
    assert "bad Condition" in r.json()["error"]["message"]
    assert client.get(f"/api/consultations/{cid}").json()["status"] == "in_review"


def test_unreachable_fhir_stays_approving_then_retry_works(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def down(_: Approval) -> str:
        raise FhirUnreachable("The FHIR server could not be reached.")

    monkeypatch.setattr(api, "write_approval", down)
    cid = make_review()
    r = client.post(f"/api/consultations/{cid}/approve")
    assert (r.status_code, r.json()["error"]["code"]) == (503, "fhir_unreachable")
    assert client.get(f"/api/consultations/{cid}").json()["status"] == "approving"
    monkeypatch.setattr(api, "write_approval", lambda a: "78")
    assert client.post(f"/api/consultations/{cid}/approve").json()["status"] == "approved"


def test_fhir_records_only_after_approval(client: TestClient) -> None:
    r = client.get(f"/api/consultations/{make_review()}/fhir")
    assert r.json()["error"]["code"] == "not_approved"


def test_startup_fails_interrupted_processing() -> None:
    with Session(db.engine()) as s:
        db.init_db()
        c = db.Consultation(patient_fhir_id="demo-patient-1", status="processing", audio_path="x")
        s.add(c)
        s.commit()
        cid = c.id
    with TestClient(app) as client:
        client.post("/api/login", json={"password": "demo-pass"})
        body = client.get(f"/api/consultations/{cid}").json()
    assert body["status"] == "failed"
    assert "restarted" in body["error"]


def test_times_are_utc(client: TestClient) -> None:
    created = client.get(f"/api/consultations/{make_review()}").json()["created_at"]
    assert created.endswith(("Z", "+00:00"))
