import os
import sys
import tempfile
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class AppTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        os.environ["BANK_DATA_DIR"] = self.folder.name

    def tearDown(self):
        os.environ.pop("BANK_DATA_DIR")
        self.folder.cleanup()

    def start(self):
        return AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()

    def click(self, app, label):
        next(b for b in app.button if b.label == label).click().run()
        self.assertFalse(app.exception)

    def field(self, app, label):
        return next(t for t in app.text_input if t.label == label)

    def test_full_journey(self):
        app = self.start()
        self.field(app, "Full name").input("Amina Bello")
        self.field(app, "Initial balance").input("500")
        self.click(app, "Create account")
        self.assertIn("Account created", app.success[0].value)
        self.assertEqual(app.metric[0].value, "\\$500.00")

        self.field(app, "Amount to deposit").input("250.50")
        self.click(app, "Deposit")
        self.assertEqual(app.metric[0].value, "\\$750.50")

        self.field(app, "Amount to withdraw").input("1000")
        self.click(app, "Withdraw")
        self.assertIn("Insufficient funds", app.error[0].value)
        self.assertEqual(app.metric[0].value, "\\$750.50")

        self.field(app, "Amount to withdraw").input("50.50")
        self.click(app, "Withdraw")
        self.assertEqual(app.metric[0].value, "\\$700.00")
        self.assertEqual(
            list(app.dataframe[0].value["Type"]),
            ["Withdrawal", "Deposit", "Opening balance"],
        )

        # A fresh session (like reopening the app) still has the data.
        self.assertEqual(self.start().metric[0].value, "\\$700.00")

    def test_invalid_account_form_keeps_input(self):
        app = self.start()
        self.field(app, "Full name").input("Amina Bello")
        self.field(app, "Initial balance").input("-1")
        self.click(app, "Create account")
        self.assertTrue(app.error)
        self.assertEqual(self.field(app, "Full name").value, "Amina Bello")
        self.assertEqual(list(Path(self.folder.name).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
