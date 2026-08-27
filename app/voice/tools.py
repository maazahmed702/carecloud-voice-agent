# Provider-agnostic function/tool-calling schemas for the voice agent's LLM.
# This shape (name/description/parameters JSON Schema) is understood directly by
# Vapi, Retell, and raw OpenAI/Anthropic tool-use with no translation, so it doesn't
# need to change once a telephony provider is picked. Field names and types mirror
# app.schemas.patient exactly so a tool call's arguments can be passed straight
# through to PatientCreate/PatientUpdate without remapping.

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
        "description": "Optional insurance member/subscriber ID.",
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

TOOLS = [
    {
        "name": "lookup_patient_by_phone",
        "description": (
            "Look up an existing patient by phone number, to recognize a returning "
            "caller before creating a duplicate record. Call this as soon as you "
            "have the caller's phone number."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "phone_number": {
                    "type": "string",
                    "description": "10-digit U.S. phone number to look up.",
                }
            },
            "required": ["phone_number"],
        },
    },
    {
        "name": "register_patient",
        "description": (
            "Create a new patient registration record. Only call this after the "
            "caller has confirmed all collected information is correct."
        ),
        "parameters": {
            "type": "object",
            "properties": _PATIENT_PROPERTIES,
            "required": _REQUIRED_FOR_REGISTRATION,
        },
    },
    {
        "name": "update_patient",
        "description": (
            "Update an existing patient record. Use this instead of "
            "register_patient when lookup_patient_by_phone found a returning "
            "caller and they confirmed they want to update their info."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "patient_id": {
                    "type": "string",
                    "description": "UUID of the existing patient record to update.",
                },
                **_PATIENT_PROPERTIES,
            },
            "required": ["patient_id"],
        },
    },
]
