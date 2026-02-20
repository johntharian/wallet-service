"""Wallet-related API routes (balance, transaction history)."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.exceptions import WalletServiceError
from app.schemas.responses import (
    ErrorResponse,
    TransactionHistoryResponse,
    WalletBalanceResponse,
)
from app.services.wallet_service import get_all_users, get_balance, get_transactions

router = APIRouter(tags=["Wallets"])


@router.get(
    "/wallets/users",
    response_model=list[str],
    summary="List all user IDs",
    description="Returns all distinct user IDs that have wallets. Useful for testing.",
)
async def list_users(
    session: AsyncSession = Depends(get_session),
):
    return await get_all_users(session=session)


@router.get(
    "/wallets/{user_id}/balance",
    response_model=WalletBalanceResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Get user balance",
    description="Returns the current balance for all asset types for a given user.",
)
async def balance(
    user_id: str,
    session: AsyncSession = Depends(get_session),
):
    try:
        return await get_balance(session=session, user_id=user_id)
    except WalletServiceError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.get(
    "/wallets/{user_id}/transactions",
    response_model=TransactionHistoryResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Get transaction history",
    description="Returns paginated transaction history (ledger) for a user.",
)
async def transaction_history(
    user_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    session: AsyncSession = Depends(get_session),
):
    try:
        return await get_transactions(
            session=session,
            user_id=user_id,
            page=page,
            page_size=page_size,
        )
    except WalletServiceError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
