"""Call-scoped validation, confirmation and atomic patient persistence."""
import hashlib
import hmac
import json
import os
import secrets
import time
from pydantic import ValidationError
from sqlalchemy.orm import Session
from app.models.voice_registration import VoiceRegistration
from app.schemas.patient import PatientCreate
from app.services.patient_service import create_patient

DRAFT_TTL_SECONDS = 900

def draft_digest(draft: dict) -> str:
    encoded = json.dumps(draft, sort_keys=True, separators=(",", ":")).encode()
    return hmac.new(os.environ["VAPI_WEBHOOK_SECRET"].encode(), encoded, hashlib.sha256).hexdigest()

class ToolError(Exception):
    pass

def execute_tool(db: Session, call_id: str, name: str, args: dict) -> dict:
    if name not in {"prepare_registration", "register_patient", "reset_registration"}:
        raise ToolError("Unknown tool")
    row = db.get(VoiceRegistration, call_id, with_for_update=True)
    if name == "prepare_registration":
        if row and row.patient_id:
            raise ToolError("This call already registered a patient; do not create another.")
        try:
            patient = PatientCreate.model_validate(args)
        except ValidationError:
            if row:
                row.token = None
                row.draft_hash = None
                row.expires_at = 0
                db.commit()
            raise
        if row is None:
            row = VoiceRegistration(call_id=call_id, expires_at=0)
            db.add(row)
        draft = patient.model_dump(mode="json")
        # Preserve the token when an identical prepare request is retried.
        digest = draft_digest(draft)
        if row.token is None or row.draft_hash != digest or row.expires_at <= time.time():
            row.token = secrets.token_urlsafe(24)
        row.draft_hash = digest
        row.expires_at = int(time.time()) + DRAFT_TTL_SECONDS
        token = row.token
        db.commit()
        return {"status": "awaiting_confirmation", "confirmation_token": token, "patient": draft}
    if name == "reset_registration":
        if args:
            raise ToolError("Reset accepts no arguments.")
        if row and row.patient_id:
            raise ToolError("Registration already completed; reset cannot undo it.")
        if row:
            row.draft_hash = None
            row.token = None
            row.expires_at = 0
            db.commit()
        return {"status": "reset"}
    token = args.get("confirmation_token")
    if set(args) != {"confirmation_token", "confirmed", "patient"} or args.get("confirmed") is not True or not isinstance(token, str):
        raise ToolError("Explicit caller confirmation and a confirmation token are required.")
    if not row or not row.token or not secrets.compare_digest(token.encode(), row.token.encode()):
        raise ToolError("No matching prepared draft. Prepare the corrected information and confirm again.")
    if not row.draft_hash or (not row.patient_id and row.expires_at <= time.time()):
        raise ToolError("Draft expired. Prepare the information and confirm again.")
    validated = PatientCreate.model_validate(args["patient"])
    if not secrets.compare_digest(draft_digest(validated.model_dump(mode="json")), row.draft_hash):
        raise ToolError("Patient information changed. Prepare the corrected information and confirm again.")
    if row.patient_id:
        return {"status": "registered", "patient_id": row.patient_id}
    patient = create_patient(db, validated, commit=False)
    patient_id = str(patient.patient_id)
    row.patient_id = patient_id
    db.commit()  # Patient and idempotency record are committed together.
    return {"status": "registered", "patient_id": patient_id}
