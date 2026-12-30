from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class VoiceRegistration(Base):
    """One registration per Vapi call. Only a digest is stored until confirmation."""
    __tablename__ = "voice_registrations"
    call_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    token: Mapped[str | None] = mapped_column(String(64))
    draft_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expires_at: Mapped[int] = mapped_column(BigInteger, default=0)
    patient_id: Mapped[str | None] = mapped_column(String(36))
