"""Banking rules: validation, creating accounts, deposits and withdrawals.

Money is stored as a whole number of cents (integers). Decimal numbers such as
0.1 + 0.2 are not exact in Python floats, so floats are never used for money.
"""

import re
import secrets
import threading
import unicodedata
from datetime import datetime
from decimal import Decimal

import storage

CURRENCY = "$"  # Change this to use another symbol.
MAX_AMOUNT_CENTS = 1_000_000_000_00      # largest single amount: 1 billion
MAX_BALANCE_CENTS = 1_000_000_000_000_00  # largest balance: 1 trillion

# Stops two browser tabs from changing the same data at the same moment.
_lock = threading.Lock()


class BankError(Exception):
    """An invalid request. The message is safe to show to the user."""


def format_money(cents):
    sign = "-" if cents < 0 else ""
    whole, part = divmod(abs(cents), 100)
    return f"{sign}{CURRENCY}{whole:,}.{part:02d}"


def parse_amount(text, allow_zero=False):
    """Turn typed text such as '1,250.50' into cents, or raise BankError."""
    text = (text or "").strip()
    if not text:
        raise BankError("Please enter an amount.")
    # Commas are only accepted as thousands separators, so that "12,50"
    # is rejected instead of being silently read as 1250.
    pattern = r"([0-9]+|[0-9]{1,3}(,[0-9]{3})+)(\.[0-9]{1,2})?"
    if not re.fullmatch(pattern, text):
        raise BankError(
            "Enter a positive number with at most 2 decimal places, "
            "for example 250 or 1,250.50."
        )
    cents = int(Decimal(text.replace(",", "")) * 100)
    if cents == 0 and not allow_zero:
        raise BankError("The amount must be greater than zero.")
    if cents > MAX_AMOUNT_CENTS:
        raise BankError(f"The largest amount allowed is {format_money(MAX_AMOUNT_CENTS)}.")
    return cents


def clean_name(name):
    """Tidy up a full name and check that it looks reasonable."""
    name = " ".join(unicodedata.normalize("NFC", name or "").split())
    if not name:
        raise BankError("Please enter your full name.")
    if not 2 <= len(name) <= 60:
        raise BankError("Your name must be between 2 and 60 characters.")
    # Category "M" covers accent marks used in many languages.
    allowed = all(
        char.isalpha() or unicodedata.category(char).startswith("M") or char in " .'’-"
        for char in name
    )
    if not allowed or not name[0].isalpha():
        raise BankError("Names may only contain letters, spaces, hyphens, apostrophes and periods.")
    return name


def _new_transaction(kind, cents, balance_cents):
    return {
        "type": kind,
        "amount_cents": cents,
        "balance_after_cents": balance_cents,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }


def create_account(full_name, initial_balance_text):
    name = clean_name(full_name)
    cents = parse_amount(initial_balance_text, allow_zero=True)

    with _lock:
        number = str(secrets.randbelow(9_000_000_000) + 1_000_000_000)
        while storage.account_exists(number):
            number = str(secrets.randbelow(9_000_000_000) + 1_000_000_000)

        account = {
            "account_number": number,
            "full_name": name,
            "balance_cents": cents,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "transactions": [_new_transaction("Opening balance", cents, cents)],
        }
        storage.save_account(account)
    return account


def _change_balance(account_number, amount_text, kind):
    cents = parse_amount(amount_text)

    with _lock:
        # Always read the latest saved balance, not the one shown on screen.
        account = storage.load_account(account_number)
        if account is None:
            raise BankError("Account not found.")

        balance = account["balance_cents"]
        if kind == "Withdrawal":
            if cents > balance:
                raise BankError(f"Insufficient funds. Your balance is {format_money(balance)}.")
            balance -= cents
        else:
            balance += cents
            if balance > MAX_BALANCE_CENTS:
                raise BankError("This deposit would exceed the maximum account balance.")

        account["balance_cents"] = balance
        account["transactions"].append(_new_transaction(kind, cents, balance))
        storage.save_account(account)
    return account


def deposit(account_number, amount_text):
    return _change_balance(account_number, amount_text, "Deposit")


def withdraw(account_number, amount_text):
    return _change_balance(account_number, amount_text, "Withdrawal")
