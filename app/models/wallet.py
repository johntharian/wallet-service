"""Wallet and WalletBalance ORM models."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DECIMAL,
    DateTime,
    Enum,
    ForeignKey,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import OwnerType


class Wallet(Base):
    """A wallet belonging to a user or system account for a specific asset.
    
    Acts as the parent container. The actual numeric balance is stored in the 
    `WalletBalance` table to allow row-level locking during transactions without
    locking the main wallet metadata.
    """
    __tablename__ = "wallets"
    __table_args__ = (
        UniqueConstraint("owner_type", "owner_id", "asset_type_id", name="uq_wallet_owner_asset"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    owner_type: Mapped[OwnerType] = mapped_column(
        Enum(OwnerType, name="owner_type_enum", create_constraint=True), nullable=False,
    )
    owner_id: Mapped[str] = mapped_column(String(100), nullable=False)
    asset_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("asset_types.id"), nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
    )

    asset_type: Mapped["AssetType"] = relationship(back_populates="wallets")
    balance: Mapped["WalletBalance"] = relationship(
        back_populates="wallet", uselist=False, lazy="joined",
    )
    ledger_entries: Mapped[list["LedgerEntry"]] = relationship(back_populates="wallet")


class WalletBalance(Base):
    """Materialized balance for a wallet, updated atomically within transactions.
    """

    __tablename__ = "wallet_balances"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    wallet_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("wallets.id"), unique=True, nullable=False,
    )
    available_balance: Mapped[float] = mapped_column(
        DECIMAL(precision=20, scale=4), nullable=False, default=0,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
    )

    wallet: Mapped["Wallet"] = relationship(back_populates="balance")


