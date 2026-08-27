import uuid
from datetime import date, datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.patient import Patient, Sex


def _make_session(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path}/test.db")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def test_create_patient_assigns_uuid_and_timestamps(tmp_path):
    session = _make_session(tmp_path)

    patient = Patient(
        first_name="Jane",
        last_name="Doe",
        date_of_birth=date(1990, 1, 15),
        sex=Sex.FEMALE,
        phone_number="555-0100",
        email="jane.doe@example.com",
        address_line_1="123 Main St",
        city="Springfield",
        state="IL",
        zip_code="62704",
    )
    session.add(patient)
    session.commit()

    assert isinstance(patient.patient_id, uuid.UUID)
    assert patient.created_at is not None
    assert patient.updated_at is not None
    assert patient.deleted_at is None

    fetched = session.get(Patient, patient.patient_id)
    assert fetched.first_name == "Jane"
    assert fetched.address_line_1 == "123 Main St"

    session.close()


def test_optional_fields_default_and_preferred_language(tmp_path):
    session = _make_session(tmp_path)

    patient = Patient(
        first_name="John",
        last_name="Smith",
        date_of_birth=date(1985, 6, 20),
        sex=Sex.MALE,
        phone_number="555-0200",
        address_line_1="456 Oak Ave",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    session.add(patient)
    session.commit()

    assert patient.email is None
    assert patient.insurance_provider is None
    assert patient.insurance_member_id is None
    assert patient.preferred_language == "English"
    assert patient.emergency_contact_name is None
    assert patient.emergency_contact_phone is None

    session.close()


def test_soft_delete_sets_deleted_at_without_removing_row(tmp_path):
    session = _make_session(tmp_path)

    patient = Patient(
        first_name="Alex",
        last_name="Ray",
        date_of_birth=date(2000, 3, 10),
        sex=Sex.OTHER,
        phone_number="555-0300",
        address_line_1="789 Pine Rd",
        city="Austin",
        state="TX",
        zip_code="73301",
    )
    session.add(patient)
    session.commit()
    patient_id = patient.patient_id

    patient.deleted_at = datetime.now(timezone.utc)
    session.commit()

    fetched = session.get(Patient, patient_id)
    assert fetched is not None
    assert fetched.deleted_at is not None

    session.close()
