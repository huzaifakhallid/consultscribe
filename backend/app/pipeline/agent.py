"""Stage 6: an agent that looks things up and raises flags. It cannot change items.

The patient id comes from the run context, never from the model. Every tool
checks its own arguments.
"""

import json
from dataclasses import dataclass, field
from typing import Literal, get_args

import httpx
from langchain.agents import create_agent
from langchain.agents.middleware import ToolCallLimitMiddleware
from langchain.tools import ToolRuntime, tool
from langchain_core.messages import HumanMessage

from app.fhir.client import Json
from app.fhir.reader import read_patient_history
from app.pipeline import groq_client, prompts
from app.pipeline.note import item_id, item_row
from app.pipeline.verify import CheckedItem
from app.settings import get_settings

MAX_TOOL_CALLS = 8
MAX_OUTPUT_TOKENS = 1_500

FlagCode = Literal[
    "allergy_conflict",
    "duplicate_medication",
    "history_conflict",
    "medication_not_recognised",
    "missing_dose",
]
FLAG_CODES: tuple[str, ...] = get_args(FlagCode)
NEEDS_REFERENCE = {"allergy_conflict", "duplicate_medication", "history_conflict"}


@dataclass(frozen=True)
class Flag:
    item_seq: int
    code: str
    message: str
    fhir_reference: str | None


@dataclass(frozen=True)
class ToolCall:
    position: int
    tool: str
    arguments: str
    result: str


@dataclass
class AgentContext:
    patient_id: str
    item_seqs: set[int]
    history_refs: set[str] = field(default_factory=set)
    flags: list[Flag] = field(default_factory=list)
    tool_calls: list[ToolCall] = field(default_factory=list)

    def record(self, name: str, arguments: dict[str, str | None], result: str) -> str:
        self.tool_calls.append(ToolCall(len(self.tool_calls), name, json.dumps(arguments), result))
        return result


@dataclass(frozen=True)
class AgentResult:
    flags: list[Flag]
    tool_calls: list[ToolCall]


def concept_text(resource: Json, key: str) -> str:
    concept = resource.get(key)
    return str(concept.get("text", "")) if isinstance(concept, dict) else ""


def summarise_history(history: Json) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for kind, resources in history.items():
        assert isinstance(resources, list)
        for r in resources:
            text = concept_text(r, "code") or concept_text(r, "medicationCodeableConcept")
            dosage = r.get("dosage") or r.get("dosageInstruction") or []
            dose = dosage[0].get("text", "") if dosage else ""
            row = {"reference": f"{r['resourceType']}/{r['id']}", "kind": kind, "text": text}
            if dose:
                row["dose"] = dose
            rows.append(row)
    return rows


@tool
def get_patient_history(runtime: ToolRuntime[AgentContext]) -> str:
    """Get the patient's recorded conditions, medications and allergies, with references."""
    ctx = runtime.context
    rows = summarise_history(read_patient_history(ctx.patient_id))
    ctx.history_refs.update(r["reference"] for r in rows)
    result = json.dumps(rows) if rows else "The patient has no recorded history."
    return ctx.record("get_patient_history", {}, result)


def rxnorm_name(client: httpx.Client, rxcui: str) -> str:
    props = client.get(f"/rxcui/{rxcui}/properties.json").raise_for_status().json()
    return str((props.get("properties") or {}).get("name", ""))


@tool
def search_medication(name: str, runtime: ToolRuntime[AgentContext]) -> str:
    """Look up a medication name in RxNorm. Returns the closest matches, or no match."""
    ctx = runtime.context
    name = name.strip()
    if not name or len(name) > 100:
        return ctx.record("search_medication", {"name": name}, "Refused: give one drug name.")
    with httpx.Client(base_url=get_settings().rxnorm_base_url, timeout=20) as client:
        data = (
            client.get("/approximateTerm.json", params={"term": name, "maxEntries": 5})
            .raise_for_status()
            .json()
        )
        candidates = (data.get("approximateGroup") or {}).get("candidate") or []
        matches: dict[str, str] = {}
        for c in candidates:
            rxcui = c.get("rxcui")
            if rxcui and rxcui not in matches and len(matches) < 3:
                matches[rxcui] = c.get("name") or rxnorm_name(client, rxcui)
    if not matches:
        result = f"No match found in RxNorm for {name!r}."
    else:
        result = json.dumps([{"rxcui": k, "name": v} for k, v in matches.items()])
    return ctx.record("search_medication", {"name": name}, result)


@tool
def raise_flag(
    item_id: str,
    code: str,
    message: str,
    fhir_reference: str | None,
    runtime: ToolRuntime[AgentContext],
) -> str:
    """Raise a flag on one item for the doctor. code is one of allergy_conflict,
    duplicate_medication, history_conflict, medication_not_recognised, missing_dose.
    fhir_reference must come from get_patient_history for the first three codes."""
    ctx = runtime.context
    args = {"item_id": item_id, "code": code, "message": message, "fhir_reference": fhir_reference}

    def refuse(reason: str) -> str:
        return ctx.record("raise_flag", args, f"Refused: {reason}")

    seq = int(item_id[1:]) if item_id[:1] == "i" and item_id[1:].isdigit() else None
    if seq is None or seq not in ctx.item_seqs:
        return refuse(f"{item_id} is not one of the item ids.")
    if code not in FLAG_CODES:
        return refuse(f"code must be one of {', '.join(FLAG_CODES)}.")
    message = message.strip()
    if not message or len(message) > 300:
        return refuse("message must be one or two short sentences.")
    if code in NEEDS_REFERENCE:
        if fhir_reference not in ctx.history_refs:
            return refuse(f"{code} needs a reference returned by get_patient_history.")
    else:
        fhir_reference = None
    if any(f.item_seq == seq and f.code == code for f in ctx.flags):
        return refuse("this flag was already raised.")
    ctx.flags.append(Flag(seq, code, message, fhir_reference))
    return ctx.record("raise_flag", args, "Flag raised.")


def run_agent(patient_id: str, items: list[CheckedItem]) -> AgentResult:
    verified = [c for c in items if c.verified]
    ctx = AgentContext(patient_id=patient_id, item_seqs={c.seq for c in verified})
    if not verified:
        return AgentResult([], [])
    agent = create_agent(
        model=groq_client.chat_model(MAX_OUTPUT_TOKENS),
        tools=[get_patient_history, search_medication, raise_flag],
        system_prompt=prompts.AGENT_SYSTEM,
        middleware=[
            groq_client.rate_limit_middleware(prompts.AGENT_SYSTEM, MAX_OUTPUT_TOKENS),
            ToolCallLimitMiddleware(run_limit=MAX_TOOL_CALLS, exit_behavior="error"),
        ],
        context_schema=AgentContext,
    )
    rows = [item_row(c) for c in verified]
    agent.invoke({"messages": [HumanMessage(prompts.items_block(rows))]}, context=ctx)
    return AgentResult(ctx.flags, ctx.tool_calls)


__all__ = ["AgentResult", "Flag", "ToolCall", "item_id", "run_agent"]
