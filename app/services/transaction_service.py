"""
Transaction service – processes top-ups, bonuses, and spends.

Orchestrates the core business logic including:
- Double-entry ledger bookkeeping
- SELECT ... FOR UPDATE row-level locking for concurrency control
- Ordered wallet locking (by UUID) for deadlock avoidance
- Idempotency via unique idempotency_key
"""

from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import (
    InsufficientBalanceError,
    WalletNotFoundError,
    WalletServiceError,
)
from app.models.enums import (
    LedgerDirection,
    OwnerType,
    TransactionStatus,
    TransactionType,
)
from app.models.ledger_entry import LedgerEntry
from app.models.transaction import Transaction
from app.repositories import asset_repository, wallet_repository, transaction_repository
from app.schemas.responses import LedgerEntryResponse, TransactionResponse


# Helper functions

async def _check_idempotency(
    session: AsyncSession, idempotency_key: str
) -> TransactionResponse | None:
    """Check if a transaction with this idempotency key already exists.

    Returns the existing transaction response if found, None otherwise.
    """
    existing_txn = await transaction_repository.get_transaction_by_idempotency_key(
        session, idempotency_key
    )
    if existing_txn is None:
        return None

    entries = await transaction_repository.get_ledger_entries_for_transaction(
        session, existing_txn.id
    )

    return _build_response(existing_txn, entries)


def _build_response(txn: Transaction, entries: list[LedgerEntry]) -> TransactionResponse:
    """Build a TransactionResponse from ORM objects."""
    return TransactionResponse(
        transaction_id=str(txn.id),
        transaction_type=txn.transaction_type.value,
        status=txn.status.value,
        idempotency_key=txn.idempotency_key,
        reference=txn.reference,
        created_at=txn.created_at.isoformat(),
        ledger_entries=[
            LedgerEntryResponse(
                wallet_id=str(e.wallet_id),
                direction=e.direction.value,
                amount=str(e.amount),
            )
            for e in entries
        ],
    )


async def _execute_transfer(
    session: AsyncSession,
    source_wallet_id,
    destination_wallet_id,
    amount: Decimal,
    transaction_type: TransactionType,
    idempotency_key: str,
    reference: str | None,
    check_source_balance: bool = True,
) -> TransactionResponse:
    """Execute a double-entry transfer between two wallets.

    This is the core atomic operation that:
    1. Acquires row-level locks in UUID order (deadlock avoidance)
    2. Validates sufficient balance if required
    3. Creates the transaction and ledger entries
    4. Updates materialized balances

    All within a single database transaction.
    """
    # Lock balances in consistent UUID order
    wallet_ids = sorted([source_wallet_id, destination_wallet_id])
    locked_balances = {}
    for wid in wallet_ids:
        locked_balances[wid] = await wallet_repository.lock_balance_for_update(session, wid)

    source_balance = locked_balances[source_wallet_id]
    dest_balance = locked_balances[destination_wallet_id]

    # Check balance if needed
    if check_source_balance:
        if Decimal(str(source_balance.available_balance)) < amount:
            raise InsufficientBalanceError(
                available=Decimal(str(source_balance.available_balance)),
                requested=amount,
            )

    # Create transaction record
    txn = Transaction(
        transaction_type=transaction_type,
        idempotency_key=idempotency_key,
        status=TransactionStatus.COMPLETED,
        reference=reference,
    )
    session.add(txn)
    await session.flush()  # Get the txn.id

    # Create ledger entries (double-entry)
    debit_entry = LedgerEntry(
        transaction_id=txn.id,
        wallet_id=source_wallet_id,
        direction=LedgerDirection.DEBIT,
        amount=amount,
    )
    credit_entry = LedgerEntry(
        transaction_id=txn.id,
        wallet_id=destination_wallet_id,
        direction=LedgerDirection.CREDIT,
        amount=amount,
    )
    session.add_all([debit_entry, credit_entry])

    # Update materialized balances
    source_balance.available_balance = (
        Decimal(str(source_balance.available_balance)) - amount
    )
    dest_balance.available_balance = (
        Decimal(str(dest_balance.available_balance)) + amount
    )

    await session.flush()

    return _build_response(txn, [debit_entry, credit_entry])


# Public API

async def process_topup(
    session: AsyncSession,
    user_id: str,
    asset_code: str,
    amount: Decimal,
    idempotency_key: str,
    reference: str | None = None,
) -> TransactionResponse:
    """Process a wallet top-up (user purchases credits with real money).

    Flow: DEBIT Treasury → CREDIT User wallet
    """
    existing = await _check_idempotency(session, idempotency_key)
    if existing:
        return existing

    asset_type = await asset_repository.get_asset_type(session, asset_code)

    user_wallet = await wallet_repository.get_wallet(
        session, OwnerType.USER, user_id, asset_type.id
    )
    if not user_wallet:
        raise WalletNotFoundError(user_id, asset_code)

    treasury_wallet = await wallet_repository.get_wallet(
        session, OwnerType.SYSTEM, "treasury", asset_type.id
    )
    if not treasury_wallet:
        raise WalletServiceError("Treasury wallet not found", status_code=500)

    try:
        result = await _execute_transfer(
            session=session,
            source_wallet_id=treasury_wallet.id,
            destination_wallet_id=user_wallet.id,
            amount=amount,
            transaction_type=TransactionType.TOP_UP,
            idempotency_key=idempotency_key,
            reference=reference,
            check_source_balance=False,  # Treasury has unlimited funds
        )
        await session.commit()
        return result
    except IntegrityError:
        await session.rollback()
        existing = await _check_idempotency(session, idempotency_key)
        if existing:
            return existing
        raise WalletServiceError("Transaction conflict, please retry", status_code=409)


async def process_bonus(
    session: AsyncSession,
    user_id: str,
    asset_code: str,
    amount: Decimal,
    idempotency_key: str,
    reference: str | None = None,
) -> TransactionResponse:
    """Process a bonus/incentive credit issuance.

    Flow: DEBIT Treasury → CREDIT User wallet
    """
    existing = await _check_idempotency(session, idempotency_key)
    if existing:
        return existing

    asset_type = await asset_repository.get_asset_type(session, asset_code)

    user_wallet = await wallet_repository.get_wallet(
        session, OwnerType.USER, user_id, asset_type.id
    )
    if not user_wallet:
        raise WalletNotFoundError(user_id, asset_code)

    treasury_wallet = await wallet_repository.get_wallet(
        session, OwnerType.SYSTEM, "treasury", asset_type.id
    )
    if not treasury_wallet:
        raise WalletServiceError("Treasury wallet not found", status_code=500)

    try:
        result = await _execute_transfer(
            session=session,
            source_wallet_id=treasury_wallet.id,
            destination_wallet_id=user_wallet.id,
            amount=amount,
            transaction_type=TransactionType.BONUS,
            idempotency_key=idempotency_key,
            reference=reference,
            check_source_balance=False,
        )
        await session.commit()
        return result
    except IntegrityError:
        await session.rollback()
        existing = await _check_idempotency(session, idempotency_key)
        if existing:
            return existing
        raise WalletServiceError("Transaction conflict, please retry", status_code=409)


async def process_spend(
    session: AsyncSession,
    user_id: str,
    asset_code: str,
    amount: Decimal,
    idempotency_key: str,
    reference: str | None = None,
) -> TransactionResponse:
    """Process a credit spend (user purchases an in-app item).

    Flow: DEBIT User wallet → CREDIT Revenue (system) wallet
    """
    existing = await _check_idempotency(session, idempotency_key)
    if existing:
        return existing

    asset_type = await asset_repository.get_asset_type(session, asset_code)

    user_wallet = await wallet_repository.get_wallet(
        session, OwnerType.USER, user_id, asset_type.id
    )
    if not user_wallet:
        raise WalletNotFoundError(user_id, asset_code)

    revenue_wallet = await wallet_repository.get_wallet(
        session, OwnerType.SYSTEM, "revenue", asset_type.id
    )
    if not revenue_wallet:
        raise WalletServiceError("Revenue wallet not found", status_code=500)

    try:
        result = await _execute_transfer(
            session=session,
            source_wallet_id=user_wallet.id,
            destination_wallet_id=revenue_wallet.id,
            amount=amount,
            transaction_type=TransactionType.SPEND,
            idempotency_key=idempotency_key,
            reference=reference,
            check_source_balance=True,  # User must have enough balance
        )
        await session.commit()
        return result
    except IntegrityError:
        await session.rollback()
        existing = await _check_idempotency(session, idempotency_key)
        if existing:
            return existing
        raise WalletServiceError("Transaction conflict, please retry", status_code=409)
