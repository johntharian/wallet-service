"""Domain enumerations for the wallet service."""

import enum


class OwnerType(str, enum.Enum):
    USER = "USER"
    SYSTEM = "SYSTEM"


class TransactionType(str, enum.Enum):
    TOP_UP = "TOP_UP"
    BONUS = "BONUS"
    SPEND = "SPEND"


class TransactionStatus(str, enum.Enum):
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class LedgerDirection(str, enum.Enum):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"
