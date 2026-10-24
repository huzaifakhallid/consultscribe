"""HTTP access to the FHIR server, with errors that say what went wrong."""

import httpx

from app.settings import get_settings

ID_SYSTEM = "https://consultscribe.local/fhir/id"
PRACTITIONER_ID = "demo-doctor-1"

type Json = dict[str, object]


class FhirUnreachable(Exception):
    pass


class FhirRefused(Exception):
    pass


def outcome_message(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return f"HTTP {response.status_code}: {response.text[:300]}"
    issues = body.get("issue", []) if isinstance(body, dict) else []
    texts = [i.get("diagnostics") or i.get("details", {}).get("text", "") for i in issues]
    return f"HTTP {response.status_code}: " + ("; ".join(t for t in texts if t) or "no details")


def request(method: str, path: str, json: Json | None = None, params: Json | None = None) -> Json:
    url = get_settings().fhir_base_url.rstrip("/") + "/" + path.lstrip("/")
    try:
        response = httpx.request(
            method,
            url,
            json=json,
            params=params,  # type: ignore[arg-type]
            headers={"Accept": "application/fhir+json"},
            timeout=30,
        )
    except httpx.TransportError as exc:
        raise FhirUnreachable(f"The FHIR server at {url} could not be reached: {exc}") from exc
    if response.is_error:
        raise FhirRefused(outcome_message(response))
    return response.json()


def search(resource: str, params: Json) -> list[Json]:
    bundle = request("GET", resource, params={**params, "_count": 200})
    entries = bundle.get("entry", [])
    assert isinstance(entries, list)
    return [e["resource"] for e in entries]
