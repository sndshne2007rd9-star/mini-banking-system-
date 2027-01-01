import os
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bank
import storage


class BankTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        os.environ["BANK_DATA_DIR"] = self.folder.name
        self.number = bank.create_account("Amina Bello", "100")["account_number"]

    def tearDown(self):
        os.environ.pop("BANK_DATA_DIR")
        self.folder.cleanup()

    def saved(self):
        return storage.load_account(self.number)

    def test_new_account_is_saved(self):
        self.assertRegex(self.number, r"^\d{10}$")
        self.assertEqual(self.saved()["balance_cents"], 10_000)
        self.assertEqual(len(self.saved()["transactions"]), 1)

    def test_deposit_and_withdraw_are_exact(self):
        bank.deposit(self.number, "0.10")
        bank.deposit(self.number, "0.20")
        bank.withdraw(self.number, "100.30")
        self.assertEqual(self.saved()["balance_cents"], 0)
        self.assertEqual(len(self.saved()["transactions"]), 4)

    def test_overdraft_changes_nothing(self):
        before = self.saved()
        with self.assertRaisesRegex(bank.BankError, "Insufficient"):
            bank.withdraw(self.number, "100.01")
        self.assertEqual(self.saved(), before)

    def test_bad_amounts_are_rejected(self):
        for text in ["", "0", "-5", "abc", "1e5", "nan", "inf", "12,50",
                     "1.005", "$5", "2000000000", "9" * 5000]:
            with self.subTest(text=text[:20]), self.assertRaises(bank.BankError):
                bank.deposit(self.number, text)
        self.assertEqual(self.saved()["balance_cents"], 10_000)

    def test_names(self):
        for name in ["", " ", "A", "123", "<b>x</b>", "-Ann", "x" * 61]:
            with self.subTest(name=name), self.assertRaises(bank.BankError):
                bank.create_account(name, "0")
        for name in ["Chinedu O'Neil-Ade Jr.", "Adébáyọ̀ Ọlá", "أمينة بن علي"]:
            with self.subTest(name=name):
                bank.create_account(name, "0")

    def test_simultaneous_withdrawals_cannot_overdraw(self):
        def attempt(_):
            try:
                bank.withdraw(self.number, "30")
                return True
            except bank.BankError:
                return False

        with ThreadPoolExecutor(10) as pool:
            results = list(pool.map(attempt, range(10)))
        self.assertEqual(sum(results), 3)
        self.assertEqual(self.saved()["balance_cents"], 1_000)

    def test_damaged_file_is_reported_not_overwritten(self):
        path = Path(self.folder.name) / f"{self.number}.json"
        path.write_text("{broken")
        with self.assertRaises(storage.StorageError):
            bank.deposit(self.number, "5")
        self.assertEqual(path.read_text(), "{broken")

    def test_path_tricks_are_rejected(self):
        with self.assertRaises(storage.StorageError):
            storage.load_account("../secret")


if __name__ == "__main__":
    unittest.main()
