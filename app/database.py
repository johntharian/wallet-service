from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# Create the async database engine
engine = create_async_engine(
    settings.DATABASE_URL,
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
