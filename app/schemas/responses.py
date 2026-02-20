"""Response schemas for the Wallet Service API."""

from pydantic import BaseModel, Field


class LedgerEntryResponse(BaseModel):
    """A single ledger entry in a transaction."""

    wallet_id: str
    direction: str
    amount: str

    model_config = {"from_attributes": True}


class TransactionResponse(BaseModel):
    """Response after processing a transaction."""

    transaction_id: str = Field(description="Unique UUID of the completed transaction")
    transaction_type: str = Field(description="Type of operation performed (e.g., TOP_UP, SPEND)")
    status: str = Field(description="Current status of the transaction")
    idempotency_key: str = Field(description="The client idempotency key provided during the request")
    reference: str | None = Field(description="Optional external reference attached to this transaction")
    created_at: str = Field(description="ISO-8601 timestamp of transaction creation")
    ledger_entries: list[LedgerEntryResponse] = Field(description="The double-entry bookkeeping legs created")

    model_config = {"from_attributes": True}


class AssetBalance(BaseModel):
    """Balance for a single asset type."""

    asset_code: str
    asset_name: str
    balance: str


class WalletBalanceResponse(BaseModel):
    """All balances for a user."""

    user_id: str
    balances: list[AssetBalance]


class TransactionHistoryEntry(BaseModel):
    """A single transaction in the history list."""

    transaction_id: str
    transaction_type: str
    direction: str
    amount: str
    reference: str | None
    created_at: str


class TransactionHistoryResponse(BaseModel):
    """Paginated transaction history for a user."""

    user_id: str
    transactions: list[TransactionHistoryEntry]
    page: int
    page_size: int
    total: int


class ErrorResponse(BaseModel):
    """Standard error response."""

    detail: str
