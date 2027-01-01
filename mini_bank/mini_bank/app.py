"""Streamlit interface. Run with:  streamlit run app.py"""

from datetime import datetime

import streamlit as st

import bank
import storage

MY_ACCOUNT = "My account"
NEW_ACCOUNT = "Open new account"

st.set_page_config(page_title="Mini Bank", page_icon="🏦", layout="centered")


def money(cents):
    """Format money for Markdown, where a bare $ would start a maths formula."""
    return bank.format_money(cents).replace("$", "\\$")


def flash(kind, message):
    """Remember a message so it can be shown after the page reloads."""
    st.session_state.flash = (kind, message.replace("$", "\\$"))


# Button callbacks run before the page is redrawn, so it always shows fresh data.
def handle_create():
    try:
        account = bank.create_account(
            st.session_state.new_name, st.session_state.new_balance
        )
    except (bank.BankError, storage.StorageError) as error:
        flash("error", str(error))
        return
    st.session_state.selected = account["account_number"]
    st.session_state.page = MY_ACCOUNT
    st.session_state.new_name = ""
    st.session_state.new_balance = ""
    flash("success", f"Account created! Your account number is {account['account_number']}.")


def handle_money(action, account_number, input_key):
    try:
        account = action(account_number, st.session_state[input_key])
    except (bank.BankError, storage.StorageError) as error:
        flash("error", str(error))
        return
    latest = account["transactions"][-1]
    st.session_state[input_key] = ""
    flash(
        "success",
        f"{latest['type']} of {bank.format_money(latest['amount_cents'])} complete. "
        f"New balance: {bank.format_money(account['balance_cents'])}.",
    )


def show_create_form():
    st.subheader("Open a new account")
    with st.form("create_account"):
        st.text_input("Full name", key="new_name", placeholder="e.g. Amina Bello")
        st.text_input("Initial balance", key="new_balance", placeholder="e.g. 500.00")
        st.caption("Your account number is generated automatically.")
        st.form_submit_button(
            "Create account", type="primary", on_click=handle_create, width="stretch"
        )


def show_money_form(account_number, label, action):
    input_key = f"{label}_{account_number}"  # separate box for each account
    with st.form(f"form_{input_key}"):
        st.text_input(f"Amount to {label.lower()}", key=input_key, placeholder="0.00")
        st.form_submit_button(
            label,
            type="primary",
            on_click=handle_money,
            args=(action, account_number, input_key),
            width="stretch",
        )


def show_history(account):
    choice = st.selectbox(
        "Show",
        ["All", "Deposit", "Withdrawal", "Opening balance"],
        key=f"filter_{account['account_number']}",
    )
    rows = []
    for item in reversed(account["transactions"]):  # newest first
        if choice not in ("All", item["type"]):
            continue
        sign = -1 if item["type"] == "Withdrawal" else 1
        rows.append(
            {
                "Date": datetime.fromisoformat(item["timestamp"]).strftime("%d %b %Y, %H:%M"),
                "Type": item["type"],
                "Amount": bank.format_money(sign * item["amount_cents"]),
                "Balance after": bank.format_money(item["balance_after_cents"]),
            }
        )
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch")
    else:
        st.info("No transactions of this type yet.")


def show_account(accounts):
    if not accounts:
        st.info("No accounts yet. Choose **Open new account** in the sidebar to begin.")
        return

    by_number = {a["account_number"]: a for a in accounts}
    if st.session_state.get("selected") not in by_number:
        st.session_state.selected = next(iter(by_number))

    number = st.selectbox(
        "Account",
        list(by_number),
        key="selected",
        format_func=lambda n: f"{by_number[n]['full_name']} · {n}",
    )
    account = by_number[number]

    with st.container(border=True):
        st.metric("Current balance", money(account["balance_cents"]))
        st.caption(f"{account['full_name']} · Account number {number}")

    deposit_tab, withdraw_tab, history_tab = st.tabs(["Deposit", "Withdraw", "History"])
    with deposit_tab:
        show_money_form(number, "Deposit", bank.deposit)
    with withdraw_tab:
        show_money_form(number, "Withdraw", bank.withdraw)
    with history_tab:
        show_history(account)


def main():
    st.title("🏦 Mini Bank")

    try:
        accounts = storage.load_all_accounts()
    except storage.StorageError as error:
        st.error(f"{error}\n\nFix or move that file in the data folder, then reload.")
        return

    if "page" not in st.session_state:
        st.session_state.page = MY_ACCOUNT if accounts else NEW_ACCOUNT
    st.sidebar.radio("Menu", [MY_ACCOUNT, NEW_ACCOUNT], key="page")
    st.sidebar.caption("Practice app. No real money, and no login.")

    # This slot always exists, so showing a message doesn't move the tabs below.
    message_slot = st.empty()
    if "flash" in st.session_state:
        kind, message = st.session_state.pop("flash")
        getattr(message_slot, kind)(message)

    if st.session_state.page == NEW_ACCOUNT:
        show_create_form()
    else:
        show_account(accounts)


main()
