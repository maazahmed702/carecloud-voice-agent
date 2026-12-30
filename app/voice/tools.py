_SEX_ENUM = ["Male", "Female", "Other", "Decline to Answer"]

_PATIENT_PROPERTIES = {
    "first_name": {
        "type": "string",
        "description": "Patient's first name (letters, hyphens, apostrophes only).",
    },
    "last_name": {
        "type": "string",
        "description": "Patient's last name (letters, hyphens, apostrophes only).",
    },
    "date_of_birth": {
        "type": "string",
        "description": "Date of birth as YYYY-MM-DD. Must not be in the future.",
    },
    "sex": {
        "type": "string",
        "enum": _SEX_ENUM,
        "description": "One of the four options; always offer 'Decline to Answer'.",
    },
    "phone_number": {
        "type": "string",
        "description": "10-digit U.S. phone number.",
    },
    "email": {"type": "string", "description": "Optional email address."},
    "address_line_1": {"type": "string", "description": "Street address."},
    "address_line_2": {
        "type": "string",
        "description": "Optional apartment/suite/unit.",
    },
    "city": {"type": "string"},
    "state": {
        "type": "string",
        "description": "2-letter U.S. state abbreviation, e.g. 'TX'.",
    },
    "zip_code": {
        "type": "string",
        "description": "5-digit ZIP or ZIP+4, e.g. '73301' or '73301-1234'.",
    },
    "insurance_provider": {
        "type": "string",
        "description": "Optional insurance company name.",
    },
    "insurance_member_id": {
        "type": "string",
        "description": "Optional alphanumeric insurance member/subscriber ID.",
    },
    "preferred_language": {
        "type": "string",
        "description": "Optional; defaults to English if not mentioned.",
    },
    "emergency_contact_name": {
        "type": "string",
        "description": "Optional emergency contact full name.",
    },
    "emergency_contact_phone": {
        "type": "string",
        "description": "Optional emergency contact 10-digit U.S. phone number.",
    },
}

_REQUIRED_FOR_REGISTRATION = [
    "first_name",
    "last_name",
    "date_of_birth",
    "sex",
    "phone_number",
    "address_line_1",
    "city",
    "state",
    "zip_code",
]

PATIENT_PARAMETERS = {
    "type": "object",
    "properties": _PATIENT_PROPERTIES,
    "required": _REQUIRED_FOR_REGISTRATION,
    "additionalProperties": False,
}

TOOLS = [
    {
        "name": "prepare_registration",
        "description": "Validate the complete patient draft before reading it back. Does not create a patient. Re-run after every correction.",
        "parameters": PATIENT_PARAMETERS,
    },
    {
        "name": "register_patient",
        "description": "Save only after the caller explicitly confirms the exact validated draft. Use the latest confirmation token and the exact normalized patient object from prepare_registration; omit optional null fields.",
        "parameters": {
            "type": "object",
            "properties": {
                "confirmation_token": {"type": "string"},
                "confirmed": {"type": "boolean", "description": "True only after explicit caller confirmation following readback."},
                "patient": PATIENT_PARAMETERS,
            },
            "required": ["confirmation_token", "confirmed", "patient"],
            "additionalProperties": False,
        },
    },
    {
        "name": "reset_registration",
        "description": "Invalidate any pending registration when the caller asks to start over or cancels.",
        "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]
