"""The only code that writes clinical records to FHIR: one transaction per approval."""

from app.fhir.client import Json, request
from app.fhir.mapper import Approval, build_bundle


def write_approval(approval: Approval) -> str:
    """Post the bundle and return the Encounter id. Safe to repeat: entries use ifNoneExist."""
    response = request("POST", "", json=build_bundle(approval))
    entries = response["entry"]
    assert isinstance(entries, list)
    first: Json = entries[0]["response"]
    location = str(first["location"])  # "Encounter/123/_history/1"
    return location.split("/")[1]
