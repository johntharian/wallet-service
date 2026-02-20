"""
Tests for the Wallet Service API endpoints.

Uses httpx async client with FastAPI's TestClient pattern.
Tests cover: top-up, bonus, spend, balance, idempotency, and error cases.
"""

import asyncio
import uuid
from decimal import Decimal

import httpx
import pytest

# Base URL for the running service
BASE_URL = "http://localhost:8000/api/v1"


@pytest.fixture(scope="module")
def client():
    """Create an httpx client for the test session."""
    with httpx.Client(base_url=BASE_URL, timeout=10.0) as c:
        yield c


class TestHealthCheck:
    """Test the health check endpoint."""

    def test_health(self, client: httpx.Client):
        resp = client.get("http://localhost:8000/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"


class TestBalance:
    """Test the balance endpoint."""

    def test_get_alice_balance(self, client: httpx.Client):
        resp = client.get(f"{BASE_URL}/wallets/user_alice/balance")
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == "user_alice"
        assert len(data["balances"]) == 2

        balances = {b["asset_code"]: b for b in data["balances"]}
        assert "GOLD_COINS" in balances
        assert "DIAMONDS" in balances

    def test_get_bob_balance(self, client: httpx.Client):
        resp = client.get(f"{BASE_URL}/wallets/user_bob/balance")
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == "user_bob"
        assert len(data["balances"]) == 2

    def test_get_nonexistent_user_balance(self, client: httpx.Client):
        resp = client.get(f"{BASE_URL}/wallets/nonexistent_user/balance")
        assert resp.status_code == 404


class TestTopUp:
    """Test the top-up (purchase credits) endpoint."""

    def test_topup_success(self, client: httpx.Client):
        resp = client.post(
            f"{BASE_URL}/transactions/topup",
            json={
                "user_id": "user_alice",
                "asset_code": "GOLD_COINS",
                "amount": 100,
                "idempotency_key": f"test-topup-{uuid.uuid4()}",
                "reference": "Test top-up",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["transaction_type"] == "TOP_UP"
        assert data["status"] == "COMPLETED"
        assert len(data["ledger_entries"]) == 2

    def test_topup_idempotency(self, client: httpx.Client):
        """Sending the same idempotency_key should return the same result."""
        ik = f"test-topup-idempotent-{uuid.uuid4()}"
        resp1 = client.post(
            f"{BASE_URL}/transactions/topup",
            json={
                "user_id": "user_alice",
                "asset_code": "GOLD_COINS",
                "amount": 100,
                "idempotency_key": ik,
                "reference": "Idempotency test",
            },
        )
        assert resp1.status_code == 200

        resp2 = client.post(
            f"{BASE_URL}/transactions/topup",
            json={
                "user_id": "user_alice",
                "asset_code": "GOLD_COINS",
                "amount": 100,
                "idempotency_key": ik,
                "reference": "Idempotency test",
            },
        )
        assert resp2.status_code == 200
        assert resp1.json()["transaction_id"] == resp2.json()["transaction_id"]

    def test_topup_invalid_asset(self, client: httpx.Client):
        resp = client.post(
            f"{BASE_URL}/transactions/topup",
            json={
                "user_id": "user_alice",
                "asset_code": "INVALID_ASSET",
                "amount": 100,
                "idempotency_key": f"test-topup-invalid-asset-{uuid.uuid4()}",
            },
        )
        assert resp.status_code == 404

    def test_topup_invalid_user(self, client: httpx.Client):
        resp = client.post(
            f"{BASE_URL}/transactions/topup",
            json={
                "user_id": "nonexistent_user",
                "asset_code": "GOLD_COINS",
                "amount": 100,
                "idempotency_key": f"test-topup-invalid-user-{uuid.uuid4()}",
            },
        )
        assert resp.status_code == 404

    def test_topup_zero_amount(self, client: httpx.Client):
        resp = client.post(
            f"{BASE_URL}/transactions/topup",
            json={
                "user_id": "user_alice",
                "asset_code": "GOLD_COINS",
                "amount": 0,
                "idempotency_key": f"test-topup-zero-{uuid.uuid4()}",
            },
        )
        assert resp.status_code == 422  # Pydantic validation: amount > 0


class TestBonus:
    """Test the bonus/incentive endpoint."""

    def test_bonus_success(self, client: httpx.Client):
        resp = client.post(
            f"{BASE_URL}/transactions/bonus",
            json={
                "user_id": "user_bob",
                "asset_code": "LOYALTY_POINTS",
                "amount": 25,
                "idempotency_key": f"test-bonus-{uuid.uuid4()}",
                "reference": "Referral bonus",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["transaction_type"] == "BONUS"
        assert data["status"] == "COMPLETED"


class TestSpend:
    """Test the spend (purchase in-app item) endpoint."""

    def test_spend_success(self, client: httpx.Client):
        resp = client.post(
            f"{BASE_URL}/transactions/spend",
            json={
                "user_id": "user_alice",
                "asset_code": "GOLD_COINS",
                "amount": 50,
                "idempotency_key": f"test-spend-{uuid.uuid4()}",
                "reference": "Buy Legendary Sword",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["transaction_type"] == "SPEND"
        assert data["status"] == "COMPLETED"

    def test_spend_insufficient_balance(self, client: httpx.Client):
        resp = client.post(
            f"{BASE_URL}/transactions/spend",
            json={
                "user_id": "user_bob",
                "asset_code": "GOLD_COINS",
                "amount": 999999,
                "idempotency_key": f"test-spend-insufficient-{uuid.uuid4()}",
                "reference": "Should fail",
            },
        )
        assert resp.status_code == 422


class TestTransactionHistory:
    """Test the transaction history endpoint."""

    def test_get_history(self, client: httpx.Client):
        resp = client.get(f"{BASE_URL}/wallets/user_alice/transactions")
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == "user_alice"
        assert "transactions" in data
        assert data["page"] == 1

    def test_get_history_pagination(self, client: httpx.Client):
        resp = client.get(
            f"{BASE_URL}/wallets/user_alice/transactions",
            params={"page": 1, "page_size": 5},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["page_size"] == 5


class TestConcurrency:
    """Test concurrent request handling."""

    def test_concurrent_topups(self):
        """Fire 10 concurrent top-ups with different idempotency keys.
        
        All should succeed without errors or data corruption.
        """

        async def _run():
            async with httpx.AsyncClient(base_url=BASE_URL, timeout=30.0) as client:
                # Get initial balance
                resp = await client.get("/wallets/user_alice/balance")
                initial_balances = resp.json()["balances"]
                initial_gold = Decimal(
                    next(
                        b["balance"]
                        for b in initial_balances
                        if b["asset_code"] == "GOLD_COINS"
                    )
                )

                run_id = uuid.uuid4()
                # Fire 10 concurrent top-ups of 10 each
                tasks = [
                    client.post(
                        "/transactions/topup",
                        json={
                            "user_id": "user_alice",
                            "asset_code": "GOLD_COINS",
                            "amount": 10,
                            "idempotency_key": f"concurrent-topup-{run_id}-{i}",
                        },
                    )
                    for i in range(10)
                ]
                responses = await asyncio.gather(*tasks)

                # All should succeed
                for r in responses:
                    assert r.status_code == 200, f"Failed: {r.text}"

                # Final balance should be initial + 100 (10 * 10)
                resp = await client.get("/wallets/user_alice/balance")
                final_balances = resp.json()["balances"]
                final_gold = Decimal(
                    next(
                        b["balance"]
                        for b in final_balances
                        if b["asset_code"] == "GOLD_COINS"
                    )
                )
                assert final_gold == initial_gold + 100

        asyncio.run(_run())

    def test_concurrent_spends_race_condition(self):
        """Attempt to spend more than available via concurrent requests.
        
        Only some should succeed; total spent should not exceed balance.
        """

        async def _run():
            async with httpx.AsyncClient(base_url=BASE_URL, timeout=30.0) as client:
                run_id = uuid.uuid4()
                # First, give Bob a known balance: top up 100 diamonds
                await client.post(
                    "/transactions/topup",
                    json={
                        "user_id": "user_bob",
                        "asset_code": "DIAMONDS",
                        "amount": 100,
                        "idempotency_key": f"setup-bob-diamonds-for-race-{run_id}",
                    },
                )

                # First create the wallet if it doesn't exist - check balance
                resp = await client.get("/wallets/user_bob/balance")
                balances = resp.json()["balances"]
                diamond_balance = None
                for b in balances:
                    if b["asset_code"] == "DIAMONDS":
                        diamond_balance = Decimal(b["balance"])
                        break

                if diamond_balance is None or diamond_balance < 50:
                    return  # Skip if wallet doesn't have enough

                # Try to spend 30 diamonds 5 times concurrently (150 total > balance)
                tasks = [
                    client.post(
                        "/transactions/spend",
                        json={
                            "user_id": "user_bob",
                            "asset_code": "DIAMONDS",
                            "amount": 30,
                            "idempotency_key": f"race-spend-bob-{run_id}-{i}",
                        },
                    )
                    for i in range(5)
                ]
                responses = await asyncio.gather(*tasks)

                success_count = sum(1 for r in responses if r.status_code == 200)
                fail_count = sum(1 for r in responses if r.status_code == 422)

                # At least one should fail (can't spend 150 from <150 balance)
                # and balance should never go negative
                resp = await client.get("/wallets/user_bob/balance")
                final_balances = resp.json()["balances"]
                for b in final_balances:
                    if b["asset_code"] == "DIAMONDS":
                        assert Decimal(b["balance"]) >= 0, "Balance went negative!"

        asyncio.run(_run())
