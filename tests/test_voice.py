import json
from tests.test_patients import VALID_PATIENT

AUTH = {"Authorization": "Bearer test-webhook-secret"}

def invoke(client, name, args, call_id="test-call", headers=AUTH):
    response = client.post("/voice/webhook", headers=headers, auth=None, json={"message": {
        "type": "tool-calls", "call": {"id": call_id}, "toolCallList": [{
            "id": "tool-1", "type": "function", "function": {"name": name, "arguments": args}
        }]
    }})
    assert response.status_code == 200
    result = response.json()["results"][0]
    assert result["toolCallId"] == "tool-1"
    return json.loads(result["result"]) if "result" in result else {"error": result["error"]}

def count(client):
    return len(client.get("/patients").json()["data"])

def confirm(client, draft, **kw):
    return invoke(client, "register_patient", {"confirmed": True, "confirmation_token": draft["confirmation_token"], "patient": draft["patient"]}, **kw)

def test_registration_and_retry(client):
    draft = invoke(client, "prepare_registration", json.dumps(VALID_PATIENT))
    assert draft["status"] == "awaiting_confirmation"
    assert count(client) == 0
    result = confirm(client, draft)
    assert result["status"] == "registered"
    assert confirm(client, draft) == result
    assert count(client) == 1
    assert client.get("/patients/" + result["patient_id"]).json()["data"]["first_name"] == "Jane"

def test_correction_invalidates_token(client):
    old = invoke(client, "prepare_registration", VALID_PATIENT)
    new = invoke(client, "prepare_registration", {**VALID_PATIENT, "last_name": "Smith"})
    assert "error" in confirm(client, old)
    assert count(client) == 0
    assert confirm(client, new)["status"] == "registered"

def test_unconfirmed_cross_call_changed_data_and_reset(client):
    draft = invoke(client, "prepare_registration", VALID_PATIENT)
    assert "error" in confirm(client, draft, call_id="other")
    args = {"confirmed": False, "confirmation_token": draft["confirmation_token"], "patient": draft["patient"]}
    assert "error" in invoke(client, "register_patient", args)
    args["confirmed"] = True
    args["patient"]["last_name"] = "Changed"
    assert "error" in invoke(client, "register_patient", args)
    assert invoke(client, "reset_registration", {})["status"] == "reset"
    assert "error" in confirm(client, draft)
    assert count(client) == 0

def test_invalid_fields_and_unknown_tool(client):
    assert "date_of_birth" in invoke(client, "prepare_registration", {**VALID_PATIENT, "date_of_birth": "2999-01-01"})["error"]
    assert "error" in invoke(client, "lookup_patient_by_phone", {"phone_number": "5125550100"})
    assert count(client) == 0

def test_webhook_and_reviewer_auth(client):
    assert client.post("/voice/webhook", json={}).status_code == 401
    assert client.get("/patients", auth=("wrong", "wrong")).status_code == 401
    assert client.get("/dashboard", auth=("wrong", "wrong")).status_code == 401

def test_database_failure(client, monkeypatch):
    from app.services import voice_service
    from sqlalchemy.exc import OperationalError
    draft = invoke(client, "prepare_registration", VALID_PATIENT)
    def fail(*args, **kwargs):
        raise OperationalError("test", {}, Exception("test"))
    monkeypatch.setattr(voice_service, "create_patient", fail)
    assert "Database operation failed" in confirm(client, draft)["error"]
    assert count(client) == 0

def test_expired_draft(client, monkeypatch):
    from app.services import voice_service
    draft = invoke(client, "prepare_registration", VALID_PATIENT)
    now = voice_service.time.time()
    monkeypatch.setattr(voice_service.time, "time", lambda: now + 1000)
    assert "expired" in confirm(client, draft)["error"]
    assert count(client) == 0

def test_partial_null_and_invalid_optional(client):
    patient_id = client.post("/patients", json=VALID_PATIENT).json()["data"]["patient_id"]
    assert client.put("/patients/" + patient_id, json={"first_name": None}).status_code == 422
    for fields in ({"address_line_1": " "}, {"insurance_member_id": "bad!"}, {"phone_number": "abc5125550100"}):
        assert client.post("/patients", json={**VALID_PATIENT, **fields}).status_code == 422

def test_invalid_correction_invalidates_earlier_draft(client):
    draft = invoke(client, "prepare_registration", VALID_PATIENT)
    assert "error" in invoke(client, "prepare_registration", {**VALID_PATIENT, "state": "XX"})
    assert "error" in confirm(client, draft)
    assert count(client) == 0

def test_multi_tool_batch_cannot_register(client):
    draft = invoke(client, "prepare_registration", VALID_PATIENT)
    res = client.post("/voice/webhook", headers=AUTH, auth=None, json={"message": {
        "type": "tool-calls", "call": {"id": "test-call"}, "toolCallList": [
            {"id": "1", "function": {"name": "register_patient", "arguments": {"confirmed": True, "confirmation_token": draft["confirmation_token"], "patient": draft["patient"]}}},
            {"id": "2", "function": {"name": "reset_registration", "arguments": {}}}
        ]}})
    assert "error" in res.json()["results"][0]
    assert count(client) == 0
