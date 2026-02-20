"""Transaction ORM model – recorded transactions with idempotency support."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import TransactionStatus, TransactionType


class Transaction(Base):
    """A recorded transaction with idempotency support.
    
    A transaction represents a top-level business operation (e.g., TOP_UP).
    It guarantees exactly-once processing by enforcing a UNIQUE constraint
    on the `idempotency_key` column. It links to exactly two `LedgerEntry`
    records (one Debit, one Credit) to maintain double-entry balance.
    """

    __tablename__ = "transactions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4,
        server_default=text("gen_random_uuid()"),
    )
    transaction_type: Mapped[TransactionType] = mapped_column(
        Enum(TransactionType, name="transaction_type_enum", create_constraint=True),
        nullable=False,
    )
    idempotency_key: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False,
    )
    status: Mapped[TransactionStatus] = mapped_column(
        Enum(TransactionStatus, name="transaction_status_enum", create_constraint=True),
        nullable=False,
        default=TransactionStatus.COMPLETED,
    )
    reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
        server_default=text("now()"),
    )

    ledger_entries: Mapped[list["LedgerEntry"]] = relationship(back_populates="transaction")


