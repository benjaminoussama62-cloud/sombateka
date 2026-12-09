"""Ajout de flexpay à l'enum paymentprovider (agrégateur RDC)."""

from __future__ import annotations

from alembic import op

revision = "013_paymentprovider_flexpay"
down_revision = "012_listing_image_features"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # PostgreSQL natif — ALTER TYPE ... ADD VALUE ne peut pas tourner dans une
    # transaction sur certaines versions, on force l'autocommit si nécessaire.
    op.execute("ALTER TYPE paymentprovider ADD VALUE IF NOT EXISTS 'flexpay'")


def downgrade() -> None:
    # PostgreSQL ne permet pas de retirer une valeur d'un enum sans le recréer —
    # downgrade volontairement no-op.
    pass
