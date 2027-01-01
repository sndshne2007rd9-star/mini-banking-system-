"""Saving and loading data as JSON files.

Each account lives in its own file, data/<account number>.json, which holds
the account details and its transaction history together. Because one file is
replaced in a single step, a balance and its history can never get out of sync.
"""

import json
import os
import re
import tempfile
from pathlib import Path

# Set BANK_DATA_DIR to keep the data somewhere else (the tests do this).
DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data"


class StorageError(Exception):
    """Raised when saved data cannot be read or written."""


def data_dir():
    return Path(os.environ.get("BANK_DATA_DIR", DEFAULT_DATA_DIR))


def is_account_number(value):
    # Also stops anything like "../secret" being used as a file name.
    return isinstance(value, str) and re.fullmatch(r"[0-9]{10}", value) is not None


def _path_for(account_number):
    if not is_account_number(account_number):
        raise StorageError("Invalid account number.")
    return data_dir() / f"{account_number}.json"


def account_exists(account_number):
    return _path_for(account_number).exists()


def load_account(account_number):
    """Return the account as a dictionary, or None if it does not exist."""
    path = _path_for(account_number)
    try:
        with path.open(encoding="utf-8") as file:
            account = json.load(file)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        # Never overwrite a damaged file: the user may be able to repair it.
        raise StorageError(f"Could not read {path.name}: {error}") from error

    required = {"account_number", "full_name", "balance_cents", "transactions"}
    if not isinstance(account, dict) or not required <= account.keys():
        raise StorageError(f"{path.name} is missing required information.")
    return account


def save_account(account):
    """Write safely: fill a temporary file first, then swap it into place."""
    path = _path_for(account["account_number"])
    temp_name = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
        ) as file:
            temp_name = file.name
            json.dump(account, file, indent=2, ensure_ascii=False)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp_name, path)
    except OSError as error:
        if temp_name and os.path.exists(temp_name):
            os.remove(temp_name)
        raise StorageError(f"Could not save your data: {error}") from error


def load_all_accounts():
    """Return every saved account, sorted by name."""
    accounts = []
    for path in data_dir().glob("*.json"):
        if is_account_number(path.stem):
            accounts.append(load_account(path.stem))
    return sorted(accounts, key=lambda a: (a["full_name"].casefold(), a["account_number"]))
