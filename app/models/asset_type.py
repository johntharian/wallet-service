"""AssetType ORM model – virtual currency types (e.g. Gold Coins, Diamonds)."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class AssetType(Base):
    """Types of virtual currency in the system (e.g. Gold Coins, Diamonds)."""

    __tablename__ = "asset_types"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    scale: Mapped[int] = mapped_column(nullable=False, default=2)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
    )

    wallets: Mapped[list["Wallet"]] = relationship(back_populates="asset_type")
