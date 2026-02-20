"""Repository for transaction and ledger-entry data access."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ledger_entry import LedgerEntry
from app.models.transaction import Transaction


async def get_transaction_by_idempotency_key(
    session: AsyncSession, idempotency_key: str
) -> Transaction | None:
    """Look up a transaction by its idempotency key."""
    result = await session.execute(
        select(Transaction).where(Transaction.idempotency_key == idempotency_key)
    )
    return result.scalar_one_or_none()


async def get_ledger_entries_for_transaction(
    session: AsyncSession, transaction_id: uuid.UUID
) -> list[LedgerEntry]:
    """Return all ledger entries belonging to a transaction."""
    result = await session.execute(
        select(LedgerEntry).where(LedgerEntry.transaction_id == transaction_id)
    )
    return list(result.scalars().all())


async def count_user_ledger_entries(
    session: AsyncSession, wallet_ids: list[uuid.UUID]
) -> int:
    """Count total ledger entries across the given wallet IDs."""
    result = await session.execute(
        select(func.count())
        .select_from(LedgerEntry)
        .join(Transaction, LedgerEntry.transaction_id == Transaction.id)
        .where(LedgerEntry.wallet_id.in_(wallet_ids))
    )
    return result.scalar()


async def get_paginated_ledger_entries(
    session: AsyncSession,
    wallet_ids: list[uuid.UUID],
    offset: int,
    limit: int,
):
    """Fetch paginated ledger entries (with joined Transaction) for the given wallets."""
    result = await session.execute(
        select(LedgerEntry, Transaction)
        .join(Transaction, LedgerEntry.transaction_id == Transaction.id)
        .where(LedgerEntry.wallet_id.in_(wallet_ids))
        .order_by(LedgerEntry.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return result.all()
