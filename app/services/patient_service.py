import logging
from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.patient import Patient
from app.schemas.patient import PatientCreate, PatientUpdate

logger = logging.getLogger("carecloud.patients")


def get_patient(db: Session, patient_id: UUID) -> Patient | None:
    stmt = select(Patient).where(
        Patient.patient_id == patient_id, Patient.deleted_at.is_(None)
    )
    return db.execute(stmt).scalar_one_or_none()


def get_patient_by_phone(db: Session, phone_number: str) -> Patient | None:
    stmt = select(Patient).where(
        Patient.phone_number == phone_number, Patient.deleted_at.is_(None)
    )
    return db.execute(stmt).scalar_one_or_none()


def list_patients(
    db: Session,
    *,
    last_name: str | None = None,
    date_of_birth: date | None = None,
    phone_number: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Patient]:
    stmt = select(Patient).where(Patient.deleted_at.is_(None))
    if last_name:
        stmt = stmt.where(Patient.last_name.ilike(last_name))
    if date_of_birth:
        stmt = stmt.where(Patient.date_of_birth == date_of_birth)
    if phone_number:
        stmt = stmt.where(Patient.phone_number == phone_number)
    stmt = stmt.offset(skip).limit(limit)
    return list(db.execute(stmt).scalars().all())


def create_patient(db: Session, patient_in: PatientCreate) -> Patient:
    patient = Patient(**patient_in.model_dump())
    db.add(patient)
    db.commit()
    db.refresh(patient)
    logger.info(
        "patient registered: patient_id=%s payload=%s",
        patient.patient_id,
        patient_in.model_dump(mode="json"),
    )
    return patient


def update_patient(db: Session, patient: Patient, patient_in: PatientUpdate) -> Patient:
    for field, value in patient_in.model_dump(exclude_unset=True).items():
        setattr(patient, field, value)
    db.commit()
    db.refresh(patient)
    logger.info(
        "patient updated: patient_id=%s payload=%s",
        patient.patient_id,
        patient_in.model_dump(exclude_unset=True, mode="json"),
    )
    return patient


def soft_delete_patient(db: Session, patient: Patient) -> None:
    patient.deleted_at = datetime.now(timezone.utc)
    db.commit()
    logger.info("patient soft-deleted: patient_id=%s", patient.patient_id)
