"""Add durable per-call registration state."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        "voice_registrations",
        sa.Column("call_id", sa.String(128), primary_key=True),
        sa.Column("token", sa.String(64), nullable=True),
        sa.Column("draft_hash", sa.String(64), nullable=True),
        sa.Column("expires_at", sa.BigInteger(), nullable=False),
        sa.Column("patient_id", sa.String(36), nullable=True),
    )

def downgrade():
    op.drop_table("voice_registrations")
