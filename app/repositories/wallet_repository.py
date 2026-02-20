"""Repository for wallet and wallet-balance data access."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import OwnerType
from app.models.wallet import Wallet, WalletBalance
from app.models.asset_type import AssetType


async def get_wallet(
    session: AsyncSession,
    owner_type: OwnerType,
    owner_id: str,
    asset_type_id: uuid.UUID,
) -> Wallet | None:
    """Look up a wallet by owner and asset type. Returns None if not found."""
    result = await session.execute(
        select(Wallet).where(
            Wallet.owner_type == owner_type,
            Wallet.owner_id == owner_id,
            Wallet.asset_type_id == asset_type_id,
        )
    )
    return result.scalar_one_or_none()


async def lock_balance_for_update(
    session: AsyncSession, wallet_id: uuid.UUID
) -> WalletBalance:
    """Acquire a row-level lock on the wallet balance using SELECT ... FOR UPDATE."""
    result = await session.execute(
        select(WalletBalance)
        .where(WalletBalance.wallet_id == wallet_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return result.scalar_one()


async def get_user_wallets_with_balances(
    session: AsyncSession, user_id: str
):
    """Return all (Wallet, WalletBalance, AssetType) rows for a user."""
    result = await session.execute(
        select(Wallet, WalletBalance, AssetType)
        .join(WalletBalance, Wallet.id == WalletBalance.wallet_id)
        .join(AssetType, Wallet.asset_type_id == AssetType.id)
        .where(
            Wallet.owner_type == OwnerType.USER,
            Wallet.owner_id == user_id,
        )
    )
    return result.all()


async def get_user_wallet_ids(
    session: AsyncSession, user_id: str
) -> list[uuid.UUID]:
    """Return all wallet IDs belonging to a user."""
    result = await session.execute(
        select(Wallet.id).where(
            Wallet.owner_type == OwnerType.USER,
            Wallet.owner_id == user_id,
        )
    )
    return [row[0] for row in result.all()]


async def user_has_wallets(session: AsyncSession, user_id: str) -> bool:
    """Check whether a user has any wallets at all."""
    result = await session.execute(
        select(Wallet).where(
            Wallet.owner_type == OwnerType.USER,
            Wallet.owner_id == user_id,
        )
    )
    return result.scalar_one_or_none() is not None


async def get_all_user_ids(session: AsyncSession) -> list[str]:
    """Return all distinct user owner IDs."""
    result = await session.execute(
        select(Wallet.owner_id)
        .where(Wallet.owner_type == OwnerType.USER)
        .distinct()
    )
    return [row[0] for row in result.all()]

