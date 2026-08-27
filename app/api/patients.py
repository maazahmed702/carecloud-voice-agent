from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.patient import PatientCreate, PatientRead, PatientUpdate
from app.services import patient_service

router = APIRouter(prefix="/patients", tags=["patients"])


def _envelope(data=None, error=None):
    return {"data": data, "error": error}


@router.get("")
def list_patients(
    last_name: str | None = Query(None),
    date_of_birth: date | None = Query(None),
    phone_number: str | None = Query(None),
    db: Session = Depends(get_db),
):
    patients = patient_service.list_patients(
        db,
        last_name=last_name,
        date_of_birth=date_of_birth,
        phone_number=phone_number,
    )
    return _envelope(data=[PatientRead.model_validate(p) for p in patients])


@router.get("/{patient_id}")
def get_patient(patient_id: UUID, db: Session = Depends(get_db)):
    patient = patient_service.get_patient(db, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return _envelope(data=PatientRead.model_validate(patient))


@router.post("", status_code=201)
def create_patient(patient_in: PatientCreate, db: Session = Depends(get_db)):
    patient = patient_service.create_patient(db, patient_in)
    return _envelope(data=PatientRead.model_validate(patient))


@router.put("/{patient_id}")
def update_patient(
    patient_id: UUID, patient_in: PatientUpdate, db: Session = Depends(get_db)
):
    patient = patient_service.get_patient(db, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    patient = patient_service.update_patient(db, patient, patient_in)
    return _envelope(data=PatientRead.model_validate(patient))


@router.delete("/{patient_id}")
def delete_patient(patient_id: UUID, db: Session = Depends(get_db)):
    patient = patient_service.get_patient(db, patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    patient_service.soft_delete_patient(db, patient)
    return _envelope(data={"patient_id": str(patient_id), "deleted": True})
