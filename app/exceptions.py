"""
Custom exceptions for the Wallet Service.

Provides a hierarchy of domain-specific errors that map
cleanly to HTTP status codes in the API layer.
"""

from decimal import Decimal


class WalletServiceError(Exception):
    """Base exception for wallet service errors."""

    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class InsufficientBalanceError(WalletServiceError):
    """Raised when a wallet has insufficient balance for a spend."""

    def __init__(self, available: Decimal, requested: Decimal):
        super().__init__(
            f"Insufficient balance: available={available}, requested={requested}",
            status_code=422,
        )


class WalletNotFoundError(WalletServiceError):
    """Raised when a wallet is not found."""

    def __init__(self, owner_id: str, asset_code: str):
        super().__init__(
            f"Wallet not found for owner='{owner_id}', asset='{asset_code}'",
            status_code=404,
        )


class AssetNotFoundError(WalletServiceError):
    """Raised when an asset type is not found."""

    def __init__(self, asset_code: str):
        super().__init__(
            f"Asset type '{asset_code}' not found",
            status_code=404,
        )
