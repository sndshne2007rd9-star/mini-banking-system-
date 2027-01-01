# Mini Banking System

A small banking app built with Python and Streamlit. You can open accounts,
deposit, withdraw, check balances and view transaction history. Data is saved
in JSON files, so it is still there after you close the app.

## Run it

You need Python 3.10 or newer. Open a terminal inside the `mini_bank` folder.

**Windows (PowerShell)**

    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m streamlit run app.py

**macOS / Linux**

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python -m streamlit run app.py

Your browser should open at http://localhost:8501. Press `Ctrl+C` in the
terminal to stop the app. To start it again, run only the last command.

## How to use it

1. Choose **Open new account** in the sidebar, enter your name and starting
   balance (0 is allowed), then select **Create account**.
2. Under **My account**, pick an account to see its balance.
3. Use the **Deposit**, **Withdraw** and **History** tabs.

Amounts can be written as `250`, `250.50` or `1,250.50`. Use a dot for decimals.

## Project layout

| File | What it does |
| --- | --- |
| `app.py` | The Streamlit screens and buttons |
| `bank.py` | Banking rules and input validation |
| `storage.py` | Reading and writing JSON files |
| `tests/` | Automated tests |
| `.streamlit/config.toml` | Colours and local-only server setting |

## Your data

The app creates a `data` folder with one file per account, such as
`data/4821093756.json`, containing the details and transactions. Amounts are
stored in cents (`150000` means 1,500.00) to avoid rounding errors.
Back up or move that folder to keep your data. Delete it to start over.

## Run the tests

With the same Python you used above (on Windows, `.venv\Scripts\python`):

    .venv/bin/python -m unittest discover -s tests -v

The tests use a temporary folder and never touch your real data.

## Limitations

This is a learning project, not a real bank.

- There is no login or PIN: anyone using the app can open any account.
- Run only one copy of the app at a time against the same `data` folder.
- To change the currency symbol, edit `CURRENCY` in `bank.py`.
