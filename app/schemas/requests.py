"""Request schemas for the Wallet Service API."""

from decimal import Decimal

from pydantic import BaseModel, Field


class TransactionRequest(BaseModel):
    """Base schema for all transaction requests."""

    user_id: str = Field(
        ..., min_length=1, examples=["user_alice"], description="Unique identifier of the user"
    )
    asset_code: str = Field(
        ..., min_length=1, examples=["GOLD_COINS"], description="The asset being exchanged"
    )
    amount: Decimal = Field(
        ..., gt=0, examples=[100.00], description="Amount to transfer (must be positive)"
    )
    idempotency_key: str = Field(
        ..., min_length=1, examples=["topup-user1-abc123"], description="Unique client generated key to prevent duplicate processing"
    )
    reference: str | None = Field(
        None, examples=["Payment ref #PG-001"], description="Optional external reference for reconciliation"
    )


class TopUpRequest(TransactionRequest):
    """Request to top-up (purchase credits with real money)."""

    pass


class BonusRequest(TransactionRequest):
    """Request to issue bonus/incentive credits."""

    pass


class SpendRequest(TransactionRequest):
    """Request to spend credits on an in-app purchase."""

    pass
