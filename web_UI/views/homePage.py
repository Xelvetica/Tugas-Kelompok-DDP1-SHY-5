"""Bills home — balance summary, filters and the bill ledger.

Mirrors Design/splitbill_bills_home_refined/code.html.
"""

import streamlit as st

import services
import ui

ui.require_login()
user = st.session_state.user_info

try:
    balance = services.get_user_balance(user["id"])
    bills = services.list_bills_for_owner(user["id"])
except Exception as err:  # noqa: BLE001 - NFR-6: never surface a traceback
    ui.page_header("Bills")
    st.error(f"Could not load your bills: {err}")
    st.stop()

ui.page_header("Bills")
ui.user_bar(user)

# A ledger row links to ?bill=<id>; hand it to the tracker page.
requested_bill = st.query_params.get("bill")
if requested_bill:
    try:
        st.session_state.settlement_bill_id = int(requested_bill)
    except (TypeError, ValueError):
        pass
    st.query_params.clear()
    st.switch_page("views/settlementsPage.py")

# ---------------------------------------------------------------
# Balance summary (typographic, unboxed)
# ---------------------------------------------------------------
ui.summary_strip(
    [
        ("Owed to you", ui.format_rp(balance["owed_to_you"])),
        ("You owe", ui.format_rp(balance["you_owe"])),
        ("Open bills", str(balance["open_count"])),
    ],
    lead=("Net balance owed to you", ui.format_rp(balance["net"])),
)

# ---------------------------------------------------------------
# Filter tabs + search
# ---------------------------------------------------------------
FILTERS = ("All", "Unsettled", "Settled")
counts = {
    "All": len(bills),
    "Unsettled": sum(1 for bill in bills if bill["status"] == "open"),
    "Settled": sum(1 for bill in bills if bill["status"] == "settled"),
}

filter_col, search_col = st.columns([2, 1], vertical_alignment="bottom", gap="large")

with filter_col:
    active_filter = st.radio(
        "Filter bills",
        FILTERS,
        horizontal=True,
        index=0,
        label_visibility="collapsed",
        format_func=lambda label: f"{label} ({counts[label]})",
        key="bill_filter",
        width="content",
    )

with search_col:
    query = st.text_input(
        "Find bill",
        placeholder="Restaurant or payer…",
        icon=":material/search:",
        key="bill_search",
        label_visibility="collapsed",
    )


def matches(bill) -> bool:
    if active_filter == "Unsettled" and bill["status"] != "open":
        return False
    if active_filter == "Settled" and bill["status"] != "settled":
        return False
    needle = (query or "").strip().lower()
    if not needle:
        return True
    haystack = f"{bill['title']} {bill['share_code']} {bill.get('payer_name') or ''}"
    return needle in haystack.lower()


visible = [bill for bill in bills if matches(bill)]

# ---------------------------------------------------------------
# Ledger
# ---------------------------------------------------------------
if not bills:
    ui.card(
        '<p class="sb-title sb-title--lg">No bills yet</p>'
        '<p class="sb-subtitle" style="margin:6px 0 0;">Record your first meal and SplitBill '
        "works out exactly who owes whom.</p>",
        muted=True,
    )
    if st.button("Split New Bill", type="primary", icon=":material/add:"):
        st.switch_page("views/splitbillPage.py")
    st.stop()

if not visible:
    ui.card(
        '<p class="sb-title">Nothing matches that filter</p>'
        '<p class="sb-subtitle" style="margin:6px 0 0;">Try another tab, or clear the search.</p>',
        muted=True,
    )
    st.stop()

with st.container(key="bill-ledger"):
    for bill in visible:
        ui.bill_row(bill)

st.markdown(
    '<p class="sb-note sb-note--sm" style="margin-top:4px;">Select a bill to open its '
    "settlement tracker.</p>",
    unsafe_allow_html=True,
)