-- Wallet Service - Seed Data
-- ==========================
-- This script seeds the database with:
--   1. Asset types (Gold Coins, Diamonds, Loyalty Points)
--   2. System wallets (Treasury, Revenue) for each asset
--   3. User wallets (Alice, Bob) with initial balances
--   4. Initial balance ledger entries (proper double-entry)

-- Asset Types
INSERT INTO asset_types (id, code, name, scale) VALUES
    ('a0000000-0000-0000-0000-000000000001', 'GOLD_COINS', 'Gold Coins', 2),
    ('a0000000-0000-0000-0000-000000000002', 'DIAMONDS', 'Diamonds', 0),
    ('a0000000-0000-0000-0000-000000000003', 'LOYALTY_POINTS', 'Loyalty Points', 2)
ON CONFLICT (code) DO NOTHING;

-- System Wallets (Treasury)
INSERT INTO wallets (id, owner_type, owner_id, asset_type_id) VALUES
    ('b0000000-0000-0000-0000-000000000001', 'SYSTEM', 'treasury', 'a0000000-0000-0000-0000-000000000001'),
    ('b0000000-0000-0000-0000-000000000002', 'SYSTEM', 'treasury', 'a0000000-0000-0000-0000-000000000002'),
    ('b0000000-0000-0000-0000-000000000003', 'SYSTEM', 'treasury', 'a0000000-0000-0000-0000-000000000003')
ON CONFLICT ON CONSTRAINT uq_wallet_owner_asset DO NOTHING;

-- System Wallets (Revenue)
INSERT INTO wallets (id, owner_type, owner_id, asset_type_id) VALUES
    ('b0000000-0000-0000-0000-000000000004', 'SYSTEM', 'revenue', 'a0000000-0000-0000-0000-000000000001'),
    ('b0000000-0000-0000-0000-000000000005', 'SYSTEM', 'revenue', 'a0000000-0000-0000-0000-000000000002'),
    ('b0000000-0000-0000-0000-000000000006', 'SYSTEM', 'revenue', 'a0000000-0000-0000-0000-000000000003')
ON CONFLICT ON CONSTRAINT uq_wallet_owner_asset DO NOTHING;

-- User Wallets
-- Alice: Gold Coins + Diamonds
INSERT INTO wallets (id, owner_type, owner_id, asset_type_id) VALUES
    ('c0000000-0000-0000-0000-000000000001', 'USER', 'user_alice', 'a0000000-0000-0000-0000-000000000001'),
    ('c0000000-0000-0000-0000-000000000002', 'USER', 'user_alice', 'a0000000-0000-0000-0000-000000000002')
ON CONFLICT ON CONSTRAINT uq_wallet_owner_asset DO NOTHING;

-- Bob: Gold Coins + Loyalty Points
INSERT INTO wallets (id, owner_type, owner_id, asset_type_id) VALUES
    ('c0000000-0000-0000-0000-000000000003', 'USER', 'user_bob', 'a0000000-0000-0000-0000-000000000001'),
    ('c0000000-0000-0000-0000-000000000004', 'USER', 'user_bob', 'a0000000-0000-0000-0000-000000000003')
ON CONFLICT ON CONSTRAINT uq_wallet_owner_asset DO NOTHING;

-- Wallet Balances
-- Treasury balances (1,000,000 of each - acts as the "mint")
INSERT INTO wallet_balances (wallet_id, available_balance) VALUES
    ('b0000000-0000-0000-0000-000000000001', 1000000.0000),
    ('b0000000-0000-0000-0000-000000000002', 1000000.0000),
    ('b0000000-0000-0000-0000-000000000003', 1000000.0000)
ON CONFLICT (wallet_id) DO NOTHING;

-- Revenue balances (start at 0)
INSERT INTO wallet_balances (wallet_id, available_balance) VALUES
    ('b0000000-0000-0000-0000-000000000004', 0.0000),
    ('b0000000-0000-0000-0000-000000000005', 0.0000),
    ('b0000000-0000-0000-0000-000000000006', 0.0000)
ON CONFLICT (wallet_id) DO NOTHING;

-- User balances (initial)
-- Alice: 500 Gold Coins, 100 Diamonds
-- Bob: 200 Gold Coins, 50 Loyalty Points
INSERT INTO wallet_balances (wallet_id, available_balance) VALUES
    ('c0000000-0000-0000-0000-000000000001', 500.0000),
    ('c0000000-0000-0000-0000-000000000002', 100.0000),
    ('c0000000-0000-0000-0000-000000000003', 200.0000),
    ('c0000000-0000-0000-0000-000000000004', 50.0000)
ON CONFLICT (wallet_id) DO NOTHING;

-- Seed Ledger Entries (Initial Balance Grants)
-- Record proper double-entry ledger entries for the initial balances.
-- These represent the "genesis" transactions from Treasury → Users.

-- Transaction: Initial grant for Alice's Gold Coins (500)
INSERT INTO transactions (id, transaction_type, idempotency_key, status, reference) VALUES
    ('d0000000-0000-0000-0000-000000000001', 'BONUS', 'seed-alice-gold-initial', 'COMPLETED', 'Initial balance seed')
ON CONFLICT (idempotency_key) DO NOTHING;

INSERT INTO ledger_entries (id, transaction_id, wallet_id, direction, amount) VALUES
    ('e0000000-0000-0000-0000-000000000001', 'd0000000-0000-0000-0000-000000000001', 'b0000000-0000-0000-0000-000000000001', 'DEBIT', 500.0000),
    ('e0000000-0000-0000-0000-000000000002', 'd0000000-0000-0000-0000-000000000001', 'c0000000-0000-0000-0000-000000000001', 'CREDIT', 500.0000)
ON CONFLICT (id) DO NOTHING;

-- Transaction: Initial grant for Alice's Diamonds (100)
INSERT INTO transactions (id, transaction_type, idempotency_key, status, reference) VALUES
    ('d0000000-0000-0000-0000-000000000002', 'BONUS', 'seed-alice-diamonds-initial', 'COMPLETED', 'Initial balance seed')
ON CONFLICT (idempotency_key) DO NOTHING;

INSERT INTO ledger_entries (id, transaction_id, wallet_id, direction, amount) VALUES
    ('e0000000-0000-0000-0000-000000000003', 'd0000000-0000-0000-0000-000000000002', 'b0000000-0000-0000-0000-000000000002', 'DEBIT', 100.0000),
    ('e0000000-0000-0000-0000-000000000004', 'd0000000-0000-0000-0000-000000000002', 'c0000000-0000-0000-0000-000000000002', 'CREDIT', 100.0000)
ON CONFLICT (id) DO NOTHING;

-- Transaction: Initial grant for Bob's Gold Coins (200)
INSERT INTO transactions (id, transaction_type, idempotency_key, status, reference) VALUES
    ('d0000000-0000-0000-0000-000000000003', 'BONUS', 'seed-bob-gold-initial', 'COMPLETED', 'Initial balance seed')
ON CONFLICT (idempotency_key) DO NOTHING;

INSERT INTO ledger_entries (id, transaction_id, wallet_id, direction, amount) VALUES
    ('e0000000-0000-0000-0000-000000000005', 'd0000000-0000-0000-0000-000000000003', 'b0000000-0000-0000-0000-000000000001', 'DEBIT', 200.0000),
    ('e0000000-0000-0000-0000-000000000006', 'd0000000-0000-0000-0000-000000000003', 'c0000000-0000-0000-0000-000000000003', 'CREDIT', 200.0000)
ON CONFLICT (id) DO NOTHING;

-- Transaction: Initial grant for Bob's Loyalty Points (50)
INSERT INTO transactions (id, transaction_type, idempotency_key, status, reference) VALUES
    ('d0000000-0000-0000-0000-000000000004', 'BONUS', 'seed-bob-loyalty-initial', 'COMPLETED', 'Initial balance seed')
ON CONFLICT (idempotency_key) DO NOTHING;

INSERT INTO ledger_entries (id, transaction_id, wallet_id, direction, amount) VALUES
    ('e0000000-0000-0000-0000-000000000007', 'd0000000-0000-0000-0000-000000000004', 'b0000000-0000-0000-0000-000000000003', 'DEBIT', 50.0000),
    ('e0000000-0000-0000-0000-000000000008', 'd0000000-0000-0000-0000-000000000004', 'c0000000-0000-0000-0000-000000000004', 'CREDIT', 50.0000)
ON CONFLICT (id) DO NOTHING;
