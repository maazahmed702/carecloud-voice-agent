import re
from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator

from app.models.patient import Sex

NAME_RE = re.compile(r"^[A-Za-z'-]{1,50}$")
ZIP_RE = re.compile(r"^\d{5}(-\d{4})?$")
US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL",
    "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT",
    "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI",
    "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "DC",
}


def _validate_name(value: str) -> str:
    if not NAME_RE.match(value):
        raise ValueError("must be 1-50 alphabetic characters, hyphens, or apostrophes")
    return value


def _validate_dob(value: date) -> date:
    if value > date.today():
        raise ValueError("date of birth cannot be in the future")
    return value


def _validate_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        raise ValueError("must be a valid U.S. 10-digit phone number")
    return digits


def _validate_state(value: str) -> str:
    value = value.upper()
    if value not in US_STATES:
        raise ValueError("must be a valid 2-letter U.S. state abbreviation")
    return value


def _validate_zip(value: str) -> str:
    if not ZIP_RE.match(value):
        raise ValueError("must be a 5-digit or ZIP+4 U.S. zip code")
    return value


def _validate_city(value: str) -> str:
    if not (1 <= len(value) <= 100):
        raise ValueError("must be 1-100 characters")
    return value


class PatientBase(BaseModel):
    first_name: str
    last_name: str
    date_of_birth: date
    sex: Sex
    phone_number: str
    email: EmailStr | None = None
    address_line_1: str
    address_line_2: str | None = None
    city: str
    state: str
    zip_code: str
    insurance_provider: str | None = None
    insurance_member_id: str | None = None
    preferred_language: str = "English"
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None

    @field_validator("first_name", "last_name")
    @classmethod
    def _check_name(cls, value):
        return _validate_name(value)

    @field_validator("date_of_birth")
    @classmethod
    def _check_dob(cls, value):
        return _validate_dob(value)

    @field_validator("phone_number")
    @classmethod
    def _check_phone(cls, value):
        return _validate_phone(value)

    @field_validator("emergency_contact_phone")
    @classmethod
    def _check_emergency_phone(cls, value):
        return None if value is None else _validate_phone(value)

    @field_validator("state")
    @classmethod
    def _check_state(cls, value):
        return _validate_state(value)

    @field_validator("zip_code")
    @classmethod
    def _check_zip(cls, value):
        return _validate_zip(value)

    @field_validator("city")
    @classmethod
    def _check_city(cls, value):
        return _validate_city(value)


class PatientCreate(PatientBase):
    pass


class PatientUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    date_of_birth: date | None = None
    sex: Sex | None = None
    phone_number: str | None = None
    email: EmailStr | None = None
    address_line_1: str | None = None
    address_line_2: str | None = None
    city: str | None = None
    state: str | None = None
    zip_code: str | None = None
    insurance_provider: str | None = None
    insurance_member_id: str | None = None
    preferred_language: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None

    @field_validator("first_name", "last_name")
    @classmethod
    def _check_name(cls, value):
        return None if value is None else _validate_name(value)

    @field_validator("date_of_birth")
    @classmethod
    def _check_dob(cls, value):
        return None if value is None else _validate_dob(value)

    @field_validator("phone_number", "emergency_contact_phone")
    @classmethod
    def _check_phone(cls, value):
        return None if value is None else _validate_phone(value)

    @field_validator("state")
    @classmethod
    def _check_state(cls, value):
        return None if value is None else _validate_state(value)

    @field_validator("zip_code")
    @classmethod
    def _check_zip(cls, value):
        return None if value is None else _validate_zip(value)

    @field_validator("city")
    @classmethod
    def _check_city(cls, value):
        return None if value is None else _validate_city(value)


class PatientRead(PatientBase):
    model_config = ConfigDict(from_attributes=True)

    patient_id: UUID
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None
