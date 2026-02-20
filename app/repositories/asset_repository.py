"""Repository for asset-type lookups."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AssetNotFoundError
from app.models.asset_type import AssetType


async def get_asset_type(session: AsyncSession, asset_code: str) -> AssetType:
    """Look up an asset type by its code. Raises AssetNotFoundError if missing."""
    result = await session.execute(
        select(AssetType).where(AssetType.code == asset_code)
    )
    asset_type = result.scalar_one_or_none()
    if not asset_type:
        raise AssetNotFoundError(asset_code)
    return asset_type
