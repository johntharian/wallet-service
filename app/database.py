from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# Handle cloud providers (like Render) injecting standard postgres:// URLs
db_url = settings.DATABASE_URL
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+asyncpg://", 1)
elif db_url.startswith("postgresql://") and not db_url.startswith("postgresql+asyncpg://"):
    db_url = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

# Create the async database engine
engine = create_async_engine(
    db_url,
    echo=settings.DEBUG,     
    pool_size=20,            # Maintain up to 20 connections in the pool
    max_overflow=10,         # Allow up to 10 extra connections if the pool is full
    pool_pre_ping=True,      # Check connection health before using it from the pool
)

# Factory for creating new database sessions
async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Prevent lazy-loading issues after transaction commits
)


class Base(DeclarativeBase):
    """Base class for all ORM models.
    """

    pass


async def get_session() -> AsyncSession:
    """Dependency that provides a database session.
    
    Used in FastAPI routes with `Depends(get_session)`.
    Yields the session and ensures it is closed after the request completes.
    """
    async with async_session_factory() as session:
        yield session
