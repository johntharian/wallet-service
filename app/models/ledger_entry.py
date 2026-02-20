"""LedgerEntry ORM model – double-entry bookkeeping legs."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DECIMAL, DateTime, Enum, ForeignKey, Index, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import LedgerDirection


class LedgerEntry(Base):
    """A single debit or credit leg of a transaction (double-entry bookkeeping).
    
    Every transaction must have at least one debit entry and one credit entry
    where the sums equal zero. This acts as the immutable, append-only
    source of truth for all wallet balances over time.
    """

    __tablename__ = "ledger_entries"
    __table_args__ = (
        Index("ix_ledger_wallet_created", "wallet_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    transaction_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("transactions.id"), nullable=False,
    )
    wallet_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("wallets.id"), nullable=False,
    )
    direction: Mapped[LedgerDirection] = mapped_column(
        Enum(LedgerDirection, name="ledger_direction_enum", create_constraint=True),
        nullable=False,
    )
    amount: Mapped[float] = mapped_column(
        DECIMAL(precision=20, scale=4), nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
    )

    transaction: Mapped["Transaction"] = relationship(back_populates="ledger_entries")
    wallet: Mapped["Wallet"] = relationship(back_populates="ledger_entries")


