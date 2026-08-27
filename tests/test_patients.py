VALID_PATIENT = {
    "first_name": "Jane",
    "last_name": "Doe",
    "date_of_birth": "1990-01-15",
    "sex": "Female",
    "phone_number": "555-010-0100",
    "email": "jane.doe@example.com",
    "address_line_1": "123 Main St",
    "city": "Springfield",
    "state": "il",
    "zip_code": "62704",
}


def test_create_and_get_patient(client):
    create_resp = client.post("/patients", json=VALID_PATIENT)
    assert create_resp.status_code == 201
    body = create_resp.json()
    assert body["error"] is None
    assert body["data"]["first_name"] == "Jane"
    assert body["data"]["state"] == "IL"
    assert body["data"]["phone_number"] == "5550100100"
    assert body["data"]["preferred_language"] == "English"
    patient_id = body["data"]["patient_id"]

    get_resp = client.get(f"/patients/{patient_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["data"]["first_name"] == "Jane"


def test_get_missing_patient_returns_404_envelope(client):
    resp = client.get("/patients/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404
    body = resp.json()
    assert body["data"] is None
    assert body["error"]["message"] == "Patient not found"


def test_create_rejects_future_date_of_birth(client):
    payload = {**VALID_PATIENT, "date_of_birth": "2999-01-01"}
    resp = client.post("/patients", json=payload)
    assert resp.status_code == 422
    body = resp.json()
    assert body["data"] is None
    assert body["error"]["message"] == "validation error"


def test_create_rejects_invalid_phone_number(client):
    payload = {**VALID_PATIENT, "phone_number": "123"}
    resp = client.post("/patients", json=payload)
    assert resp.status_code == 422


def test_create_rejects_invalid_state(client):
    payload = {**VALID_PATIENT, "state": "ZZ"}
    resp = client.post("/patients", json=payload)
    assert resp.status_code == 422


def test_update_patient_partial(client):
    create_resp = client.post("/patients", json=VALID_PATIENT)
    patient_id = create_resp.json()["data"]["patient_id"]

    update_resp = client.put(f"/patients/{patient_id}", json={"last_name": "Smith"})
    assert update_resp.status_code == 200
    body = update_resp.json()
    assert body["data"]["last_name"] == "Smith"
    assert body["data"]["first_name"] == "Jane"


def test_soft_delete_hides_patient_from_get_and_list(client):
    create_resp = client.post("/patients", json=VALID_PATIENT)
    patient_id = create_resp.json()["data"]["patient_id"]

    delete_resp = client.delete(f"/patients/{patient_id}")
    assert delete_resp.status_code == 200
    assert delete_resp.json()["data"]["deleted"] is True

    get_resp = client.get(f"/patients/{patient_id}")
    assert get_resp.status_code == 404

    list_resp = client.get("/patients", params={"phone_number": "5550100100"})
    assert list_resp.json()["data"] == []


def test_list_filters_by_last_name_and_phone_number(client):
    client.post("/patients", json=VALID_PATIENT)
    other = {**VALID_PATIENT, "first_name": "Bob", "phone_number": "555-020-0200"}
    client.post("/patients", json=other)

    resp = client.get("/patients", params={"last_name": "doe"})
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data) == 2
    assert all(p["last_name"] == "Doe" for p in data)

    resp = client.get("/patients", params={"phone_number": "5550200200"})
    data = resp.json()["data"]
    assert len(data) == 1
    assert data[0]["first_name"] == "Bob"
