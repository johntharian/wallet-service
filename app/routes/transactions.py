"""Transaction-related API routes (top-up, bonus, spend)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_session
from app.exceptions import WalletServiceError
from app.schemas.requests import BonusRequest, SpendRequest, TopUpRequest
from app.schemas.responses import ErrorResponse, TransactionResponse
from app.services.transaction_service import process_bonus, process_spend, process_topup

router = APIRouter(tags=["Transactions"])


@router.post(
    "/transactions/topup",
    response_model=TransactionResponse,
    responses={
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Top-up wallet (purchase credits)",
    description="Credit a user's wallet simulating a real-money purchase. "
    "DEBIT Treasury → CREDIT User wallet.",
)
async def topup(
    request: TopUpRequest,
    session: AsyncSession = Depends(get_session),
):
    try:
        return await process_topup(
            session=session,
            user_id=request.user_id,
            asset_code=request.asset_code,
            amount=request.amount,
            idempotency_key=request.idempotency_key,
            reference=request.reference,
        )
    except WalletServiceError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post(
    "/transactions/bonus",
    response_model=TransactionResponse,
    responses={
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
    summary="Issue bonus/incentive credits",
    description="System issues free credits to a user (e.g. referral bonus). "
    "DEBIT Treasury → CREDIT User wallet.",
)
async def bonus(
    request: BonusRequest,
    session: AsyncSession = Depends(get_session),
):
    try:
        return await process_bonus(
            session=session,
            user_id=request.user_id,
            asset_code=request.asset_code,
            amount=request.amount,
            idempotency_key=request.idempotency_key,
            reference=request.reference,
        )
    except WalletServiceError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)


@router.post(
    "/transactions/spend",
    response_model=TransactionResponse,
    responses={
        404: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Spend credits on in-app purchase",
    description="User spends credits to buy an in-app service/item. "
    "DEBIT User wallet → CREDIT Revenue wallet.",
)
async def spend(
    request: SpendRequest,
    session: AsyncSession = Depends(get_session),
):
    try:
        return await process_spend(
            session=session,
            user_id=request.user_id,
            asset_code=request.asset_code,
            amount=request.amount,
            idempotency_key=request.idempotency_key,
            reference=request.reference,
        )
    except WalletServiceError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
