from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import settings
from app.database import engine, Base
from app.routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: create tables on startup.
    
    This runs before the server starts accepting requests.
    We use it to ensure all database tables are created.
    """
    # Open a connection and run the synchronous create_all using run_sync
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)  
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Internal wallet service for managing virtual currency (Gold Coins, Diamonds, "
        "Loyalty Points) with double-entry ledger bookkeeping, idempotent transactions, "
        "and concurrency-safe operations."
    ),
    lifespan=lifespan,
)

app.include_router(router)

