"""Separate reviewer and voice-provider credentials. No secrets in source."""
import os
import secrets
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials, HTTPBearer, HTTPAuthorizationCredentials

basic = HTTPBasic(auto_error=False)
bearer = HTTPBearer(auto_error=False)

def _matches(actual: str, expected: str) -> bool:
    return secrets.compare_digest(actual.encode(), expected.encode())

def require_reviewer(credentials: HTTPBasicCredentials | None = Depends(basic)):
    username, password = os.getenv("REVIEWER_USERNAME"), os.getenv("REVIEWER_PASSWORD")
    if not username or not password:
        raise HTTPException(503, "Reviewer credentials not configured")
    if credentials is None or not (_matches(credentials.username, username) and _matches(credentials.password, password)):
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Basic"})

def require_vapi(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    token = os.getenv("VAPI_WEBHOOK_SECRET")
    if not token:
        raise HTTPException(503, "Voice webhook not configured")
    if credentials is None or not _matches(credentials.credentials, token):
        raise HTTPException(401, "Invalid webhook credentials", headers={"WWW-Authenticate": "Bearer"})
