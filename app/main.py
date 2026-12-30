import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse

from app.api.patients import router as patients_router
from app.api.voice import router as voice_router
from app.security import require_reviewer
from app.database import engine
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

STATIC_DIR = Path(__file__).parent / "static"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger("carecloud.app")

app = FastAPI(
    title="CareCloud Voice AI Patient Registration API",
    version="1.0.0",
)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"data": None, "error": {"message": exc.detail}},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={
            "data": None,
            "error": {
                "message": "validation error",
                "details": jsonable_encoder([{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]),
            },
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.error("unhandled error on %s %s: %s", request.method, request.url.path, type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"data": None, "error": {"message": "internal server error"}},
    )


app.include_router(patients_router, dependencies=[Depends(require_reviewer)])
app.include_router(voice_router)


@app.get("/")
def root():
    return {
        "message": "CareCloud Voice AI Patient Registration API"
    }


@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable")
    return {"status": "healthy"}


@app.get("/dashboard", dependencies=[Depends(require_reviewer)])
def dashboard():
    return FileResponse(STATIC_DIR / "dashboard.html")
