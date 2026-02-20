# Internal Wallet Service

A internal wallet service for managing virtual currency (Gold Coins, Diamonds, Loyalty Points) in a gaming/loyalty platform. Built with **Python (FastAPI)** and **PostgreSQL**, featuring a **double-entry ledger**, **idempotent transactions**, and **concurrency-safe operations**.

---

## Table of Contents

- [Quick Start (Docker)](#quick-start-docker)
- [API Endpoints](#api-endpoints)
- [Technology Choices](#technology-choices)
- [Architecture](#architecture)
- [Concurrency Strategy](#concurrency-strategy)
- [Idempotency](#idempotency)
- [Seed Data](#seed-data)
- [Running Tests](#running-tests)

---

## Quick Start (Docker)

The fastest way to get the service running:

```bash
# Clone and navigate to the project
cd wallet-service

# Spin up everything (PostgreSQL + App + Seed data)
docker compose up --build

# The service is now running at:
#   API:     http://localhost:8000
#   Swagger: http://localhost:8000/docs
#   Health:  http://localhost:8000/health
```

To stop:
```bash
docker compose down          # Stop services
docker compose down -v       # Stop and remove data volumes
```

---

## Manual Setup

### Prerequisites
- Python 3.12+
- PostgreSQL 14+

### Steps

1. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up PostgreSQL:**
   ```bash
   # Create the database and user
   psql -U postgres -c "CREATE USER wallet_user WITH PASSWORD 'wallet_pass';"
   psql -U postgres -c "CREATE DATABASE wallet_db OWNER wallet_user;"
   psql -U postgres -c "GRANT ALL PRIVILEGES ON DATABASE wallet_db TO wallet_user;"
   ```

4. **Set environment variables** (or create a `.env` file):
   ```bash
   export DATABASE_URL="postgresql+asyncpg://wallet_user:wallet_pass@localhost:5432/wallet_db"
   ```

5. **Run the application** (auto-creates tables on startup):
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

6. **Run the seed script:**
   ```bash
   PGPASSWORD=wallet_pass psql -h localhost -U wallet_user -d wallet_db -f seed.sql
   ```

---

## API Endpoints

All endpoints are under `/api/v1/`. Full interactive documentation is available at `/docs` (Swagger UI).

### Transactions

| Method | Endpoint                     | Description                                     |
|--------|------------------------------|-------------------------------------------------|
| `POST` | `/api/v1/transactions/topup` | Purchase credits (real money → virtual currency)|
| `POST` | `/api/v1/transactions/bonus` | Issue free credits (referral bonus, rewards)    |
| `POST` | `/api/v1/transactions/spend` | Spend credits on in-app items/services          |

### Wallets

| Method | Endpoint                                     | Description                         |
|--------|----------------------------------------------|-------------------------------------|
| `GET`  | `/api/v1/wallets/{user_id}/balance`          | Get all balances for a user         |
| `GET`  | `/api/v1/wallets/{user_id}/transactions`     | Get transaction history (paginated) |

### Example Requests

```bash
# Top-up: Add 100 Gold Coins to Alice's wallet
curl -X POST http://localhost:8000/api/v1/transactions/topup \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_alice",
    "asset_code": "GOLD_COINS",
    "amount": 100,
    "idempotency_key": "topup-alice-001",
    "reference": "Payment ref #PG-001"
  }'

# Bonus: Give Bob 25 Loyalty Points
curl -X POST http://localhost:8000/api/v1/transactions/bonus \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_bob",
    "asset_code": "LOYALTY_POINTS",
    "amount": 25,
    "idempotency_key": "bonus-bob-referral-001",
    "reference": "Referral bonus"
  }'

# Spend: Alice buys an item for 30 Gold Coins
curl -X POST http://localhost:8000/api/v1/transactions/spend \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user_alice",
    "asset_code": "GOLD_COINS",
    "amount": 30,
    "idempotency_key": "spend-alice-sword-001",
    "reference": "Purchase: Legendary Sword"
  }'

# Check Alice's balance
curl http://localhost:8000/api/v1/wallets/user_alice/balance

# Get Alice's transaction history
curl http://localhost:8000/api/v1/wallets/user_alice/transactions?page=1&page_size=10
```

---

## Technology Choices

| Component     | Choice                 | Why                                                                                          |
|---------------|------------------------|---------------------------------------------------------------------------------------------|
| **Language**  | Python 3.12            | Rapid development, rich ecosystem, native async support                                     |
| **Framework** | FastAPI                | Async-first, automatic OpenAPI docs, Pydantic validation, high performance.                 |
| **ORM**       | SQLAlchemy 2.0 (async) | Industry standard, supports `SELECT ... FOR UPDATE`, mature migration capabilities          |
| **Database**  | PostgreSQL 16          | Gold-standard for ACID compliance, row-level locking, advisory locks, excellent concurrency |
| **Driver**    | asyncpg                | Fastest PostgreSQL driver for Python, native async support                                  |
| **Container** | Docker + Compose       | One-command deployment, reproducible environments across machines                           | 

---

## Architecture

### Double-Entry Ledger

Instead of a simple mutable `balance` column, we implement **double-entry bookkeeping**:

A single Transaction (such as a TOP_UP or SPEND) acts as the parent record. It is always linked to exactly two Ledger Entries: a **DEBIT leg** that deducts from the source wallet, and a **CREDIT leg** that adds to the destination wallet.

Every transaction creates **exactly two ledger entries** (debit + credit), ensuring:
- **Auditability**: Complete history of every credit movement
- **Integrity**: Sum of all debits must equal sum of all credits at all times
- **Traceability**: Each balance change is linked to a specific transaction

### Transaction Flows

| Flow        | Source (DEBIT)   | Destination (CREDIT) |
|-------------|------------------|----------------------|
| **Top-up**  | Treasury wallet  | User wallet          |
| **Bonus**   | Treasury wallet  | User wallet          |
| **Spend**   | User wallet      | Revenue wallet       |

### Materialized Balance

For fast reads, a `wallet_balances` table caches the current balance. It is updated **atomically within the same database transaction** as the ledger write, so it's always consistent.

---

## Concurrency Strategy

### Problem
Multiple concurrent requests to the same wallet can cause race conditions (e.g., double spending).

### Solution: Row-Level Locking

We use PostgreSQL's `SELECT ... FOR UPDATE` to acquire exclusive row level locks on wallet balances before modifying them:

```python
# Acquire lock on the wallet balance row
balance = await session.execute(
    select(WalletBalance)
    .where(WalletBalance.wallet_id == wallet_id)
    .with_for_update()  # ← Row level lock
)
```

**How it works:**
1. When a transaction starts, it locks the relevant `wallet_balances` rows
2. Concurrent transactions on the **same wallet** are serialized (they wait for the lock)
3. Concurrent transactions on **different wallets** proceed in parallel (no contention)
4. The lock is held only for the duration of the database transaction

### Deadlock Avoidance

When a transaction involves two wallets (source + destination), we **always lock them in UUID order** (smallest first):

```python
wallet_ids = sorted([source_wallet_id, destination_wallet_id])
for wid in wallet_ids:
    locked_balances[wid] = await _lock_balance_for_update(session, wid)
```

This consistent ordering ensures that no two transactions can create a circular wait condition, **eliminating deadlocks entirely**.

---

## Idempotency

Every transaction request requires an `idempotency_key`. The strategy:

1. **UNIQUE constraint** on `transactions.idempotency_key`
2. Before processing, check if a transaction with the same key exists → return existing result
3. **Concurrent duplicate requests**: The UNIQUE constraint ensures only one INSERT succeeds; the other gets an `IntegrityError`, rolls back, and returns the existing transaction

This guarantees that retrying the same request (e.g., due to network timeout) **never processes the transaction twice**.

---

## Seed Data

The `seed.sql` script initializes:

| Category            | Data |
|---------------------|------|
| **Asset Types**     | Gold Coins, Diamonds, Loyalty Points |
| **System Wallets**  | Treasury (1M each asset), Revenue (0 each asset) |
| **Users**           | Alice (500 Gold Coins, 100 Diamonds), Bob (200 Gold Coins, 50 Loyalty Points) |
| **Ledger Entries**  | 4 genesis transactions with proper double-entry records |

The seed script is **idempotent** — it uses `ON CONFLICT DO NOTHING` and can be safely re-run.

---

## Running Tests

Tests require the service to be running:

```bash
# With Docker
docker compose up --build -d
docker compose exec app pytest tests/ -v

# Or manually (with local service running)
pip install pytest httpx
pytest tests/ -v
```

## Project Structure

```text
wallet-service/
├── app/
│   ├── main.py            # FastAPI app entry point & lifespan
│   ├── config.py          # Environment-based Pydantic settings
│   ├── database.py        # Async SQLAlchemy engine & sessions
│   ├── exceptions.py      # Custom domain exceptions
│   ├── models/            # SQLAlchemy ORM models (table mappings)
│   ├── schemas/           # Pydantic request/response schemas
│   ├── repositories/      # Data access layer (SQL queries & locking)
│   ├── services/          # Core business logic & workflows
│   └── routes/            # API endpoints & sub-routers
├── tests/
│   └── test_api.py        # API & concurrency integration tests
├── seed.sql               # Database seed script
├── setup.sh               # DB init & app startup script
├── requirements.txt       # Python dependencies
├── Dockerfile             # Container image definition
├── docker-compose.yml     # Full stack orchestration
└── README.md              # This file
```
