"""Wallet service – balance queries and transaction history."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import WalletNotFoundError
from app.repositories import wallet_repository, transaction_repository
from app.schemas.responses import (
    AssetBalance,
    TransactionHistoryEntry,
    TransactionHistoryResponse,
    WalletBalanceResponse,
)


async def get_balance(
    session: AsyncSession,
    user_id: str,
) -> WalletBalanceResponse:
    """Get all balances for a user across all asset types."""
    rows = await wallet_repository.get_user_wallets_with_balances(session, user_id)

    if not rows:
        # Check if the user exists at all
        if not await wallet_repository.user_has_wallets(session, user_id):
            raise WalletNotFoundError(user_id, "any")

    balances = [
        AssetBalance(
            asset_code=asset_type.code,
            asset_name=asset_type.name,
            balance=str(wallet_balance.available_balance),
        )
        for wallet, wallet_balance, asset_type in rows
    ]

    return WalletBalanceResponse(user_id=user_id, balances=balances)


async def get_transactions(
    session: AsyncSession,
    user_id: str,
    page: int = 1,
    page_size: int = 20,
) -> TransactionHistoryResponse:
    """Get paginated transaction history for a user."""
    wallet_ids = await wallet_repository.get_user_wallet_ids(session, user_id)

    if not wallet_ids:
        raise WalletNotFoundError(user_id, "any")

    total = await transaction_repository.count_user_ledger_entries(session, wallet_ids)

    offset = (page - 1) * page_size
    entries = await transaction_repository.get_paginated_ledger_entries(
        session, wallet_ids, offset, page_size
    )

    transactions = [
        TransactionHistoryEntry(
            transaction_id=str(txn.id),
            transaction_type=txn.transaction_type.value,
            direction=entry.direction.value,
            amount=str(entry.amount),
            reference=txn.reference,
            created_at=txn.created_at.isoformat(),
        )
        for entry, txn in entries
    ]

    return TransactionHistoryResponse(
        user_id=user_id,
        transactions=transactions,
        page=page,
        page_size=page_size,
        total=total,
    )


async def get_all_users(session: AsyncSession) -> list[str]:
    """Return all distinct user IDs that have wallets."""
    return await wallet_repository.get_all_user_ids(session)

