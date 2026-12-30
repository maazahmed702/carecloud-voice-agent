"""Adapter for Vapi's documented tool-calls webhook protocol."""
import json
import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app.database import get_db
from app.security import require_vapi
from app.services.voice_service import ToolError, execute_tool

router = APIRouter(prefix="/voice", tags=["voice"], dependencies=[Depends(require_vapi)])
logger = logging.getLogger("carecloud.voice")

@router.post("/webhook")
def webhook(payload: dict, db: Session = Depends(get_db)):
    message = payload.get("message")
    if not isinstance(message, dict):
        raise HTTPException(400, "Missing message")
    if message.get("type") != "tool-calls":
        return {"results": []}
    calls = message.get("toolCallList")
    if calls is None and isinstance(message.get("toolWithToolCallList"), list):
        calls = [item.get("toolCall") if isinstance(item, dict) else None for item in message["toolWithToolCallList"]]
    if not isinstance(calls, list) or not calls or len(calls) > 10:
        raise HTTPException(400, "Invalid tool-call list")
    call = message.get("call")
    call_id = call.get("id") if isinstance(call, dict) else None
    results = []
    for item in calls:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            raise HTTPException(400, "Missing tool-call ID")
    for item in calls:
        result = {"toolCallId": item["id"]}
        try:
            if not isinstance(call_id, str) or not 1 <= len(call_id) <= 128:
                raise ToolError("Missing call identifier")
            function = item.get("function")
            if not isinstance(function, dict):
                raise ToolError("Invalid function")
            if function.get("name") == "register_patient" and len(calls) != 1:
                raise ToolError("Registration must be requested alone, after confirmation.")
            args = function.get("arguments")
            if isinstance(args, str):
                args = json.loads(args)
            if not isinstance(args, dict):
                raise ToolError("Arguments must be a JSON object")
            data = execute_tool(db, call_id, function.get("name"), args)
            result["result"] = json.dumps(data, separators=(",", ":"))
        except ValidationError as exc:
            db.rollback()
            result["error"] = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        except (ToolError, json.JSONDecodeError, TypeError) as exc:
            db.rollback()
            result["error"] = str(exc) if isinstance(exc, ToolError) else "Invalid tool arguments"
        except SQLAlchemyError:
            db.rollback()
            logger.error("Voice database operation failed")
            result["error"] = "Database operation failed. Do not claim registration succeeded. You may retry the same confirmed token."
        except Exception:
            db.rollback()
            logger.error("Unexpected voice operation failure")
            result["error"] = "Registration service unavailable. Do not claim success."
        results.append(result)
    return {"results": results}
