"""Suivi d'appareil sur les sessions (refresh tokens) — alertes nouvel
appareil + révocation par appareil (façon Google/Binance)."""

from __future__ import annotations

from alembic import op

revision = "014_refresh_token_device"
down_revision = "013_paymentprovider_flexpay"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE refresh_tokens ADD COLUMN IF NOT EXISTS device_id VARCHAR(64)"
    )
    op.execute(
        "ALTER TABLE refresh_tokens ADD COLUMN IF NOT EXISTS device_label VARCHAR(160)"
    )
    op.execute(
        "ALTER TABLE refresh_tokens ADD COLUMN IF NOT EXISTS last_used_at TIMESTAMPTZ"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_refresh_tokens_user_device "
        "ON refresh_tokens (user_id, device_id)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_refresh_tokens_user_device")
    op.execute("ALTER TABLE refresh_tokens DROP COLUMN IF EXISTS last_used_at")
    op.execute("ALTER TABLE refresh_tokens DROP COLUMN IF EXISTS device_label")
    op.execute("ALTER TABLE refresh_tokens DROP COLUMN IF EXISTS device_id")
