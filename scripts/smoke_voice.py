"""Local synthetic webhook smoke test. Creates one test patient then soft-deletes it."""
import json
import os
import uuid
import httpx
from dotenv import load_dotenv

load_dotenv()
base = os.getenv("SMOKE_BASE_URL", "http://127.0.0.1:8000")
secret = os.environ["VAPI_WEBHOOK_SECRET"]
auth = (os.environ["REVIEWER_USERNAME"], os.environ["REVIEWER_PASSWORD"])
call_id = str(uuid.uuid4())
patient = {"first_name":"Jane","last_name":"Demo","date_of_birth":"1990-01-15","sex":"Decline to Answer","phone_number":"5125550100","address_line_1":"123 Example St","city":"Austin","state":"TX","zip_code":"78701"}
with httpx.Client(base_url=base, timeout=20, trust_env=False) as client:
    def tool(name, arguments):
        response = client.post("/voice/webhook", headers={"Authorization": "Bearer "+secret}, json={"message":{"type":"tool-calls","call":{"id":call_id},"toolCallList":[{"id":str(uuid.uuid4()),"function":{"name":name,"arguments":arguments}}]}})
        response.raise_for_status()
        result = response.json()["results"][0]
        if "error" in result:
            raise RuntimeError(result["error"])
        return json.loads(result["result"])
    draft = tool("prepare_registration", patient)
    assert draft["status"] == "awaiting_confirmation"
    args = {"confirmed":True,"confirmation_token":draft["confirmation_token"],"patient":draft["patient"]}
    saved = tool("register_patient",args)
    assert saved["status"] == "registered"
    patient_id = saved["patient_id"]
    try:
        assert tool("register_patient",args) == saved
        response = client.get("/patients/"+patient_id,auth=auth)
        response.raise_for_status()
        assert response.json()["data"]["last_name"] == "Demo"
        print("PASS: prepare, confirm, persisted patient, idempotent retry")
    finally:
        response = client.delete("/patients/"+patient_id,auth=auth)
        response.raise_for_status()
        print("Synthetic test record soft-deleted.")
