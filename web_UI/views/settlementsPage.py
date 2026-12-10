"""Settlement Tracker — who owes whom, and marking transfers paid.

Mirrors Design/splitbill_settlement_tracker/code.html.
"""

from __future__ import annotations

import importlib

import streamlit as st

import data
import services
import ui

# Streamlit keeps imported modules in sys.modules across reruns and only
# re-executes page scripts, so a server started before a services helper was
# added still holds the old module. Reload it once when the API is missing.
if not hasattr(services, "list_bills_for_user"):
    services = importlib.reload(services)

ui.require_login()
ui.material_icons()
user = st.session_state.user_info

ui.page_header("Settlements")
ui.user_bar(user)

# ---------------------------------------------------------------
# Bill selector
# ---------------------------------------------------------------
try:
    bills = services.list_bills_for_user(user["id"])
except Exception as err:  # noqa: BLE001
    st.error(f"Could not load your bills: {err}")
    st.stop()

if not bills:
    ui.card(
        '<p class="sb-title sb-title--lg">No bills to settle yet</p>'
        '<p class="sb-subtitle" style="margin:6px 0 0;">Record a bill first, then this page '
        "tracks every transfer until it is paid.</p>",
        muted=True,
    )
    if st.button("Split New Bill", type="primary", icon=":material/add:"):
        st.switch_page("views/splitbillPage.py")
    st.stop()

bill_ids = [bill["id"] for bill in bills]
requested = st.session_state.pop("settlement_bill_id", None)
default_id = requested if requested in bill_ids else bill_ids[0]
labels = {f"{bill['title']} · {bill['share_code']}": bill["id"] for bill in bills}

pick_col, spacer_col = st.columns([2, 2], vertical_alignment="bottom", gap="medium")
with pick_col:
    chosen_label = st.selectbox(
        "Bill",
        list(labels),
        index=bill_ids.index(default_id),
        label_visibility="collapsed",
        key="settle_bill_pick",
    )
bill_id = labels[chosen_label]
bill = next(item for item in bills if item["id"] == bill_id)

# ---------------------------------------------------------------
# Context banner
# ---------------------------------------------------------------
try:
    settlements = services.get_bill_settlements(bill_id)
except Exception as err:  # noqa: BLE001
    st.error(f"Could not load settlements: {err}")
    st.stop()

total = len(settlements)
pending = sum(1 for row in settlements if not row["is_paid"])
paid = total - pending

ui.card(
    '<div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;'
    'gap:16px;">'
    '<div style="display:flex;gap:14px;align-items:flex-start;">'
    '<span class="material-symbols-outlined sb-banner__icon" aria-hidden="true">'
    "receipt_long</span>"
    "<div>"
    f'<p class="sb-title sb-title--lg">{ui.esc(bill["title"])} · Settlement Tracker</p>'
    f'<p class="sb-subtitle">Paid by <strong>{ui.esc(bill.get("payer_name"))}</strong> '
    f'({ui.format_rp(bill["grand_total"])} total) · '
    f'{pending} of {total} {ui.plural(total, "transfer")} pending</p>'
    "</div></div>"
        f'<div style="display:flex;gap:8px;align-items:center;">{ui.badge(bill["share_code"], "info")}'
    f'{ui.badge(bill["status"].title(), "success" if bill["status"] == "settled" else "warning")}'
    "</div></div>",
    tight=True,
)

# ---------------------------------------------------------------
# Filter + cards
# ---------------------------------------------------------------
FILTERS = ("All", "Pending", "Paid")
counts = {"All": total, "Pending": pending, "Paid": paid}

filter_col, action_col = st.columns([3, 1], vertical_alignment="bottom", gap="medium")
with filter_col:
    active = st.radio(
        "Filter transfers",
        FILTERS,
        horizontal=True,
        label_visibility="collapsed",
        format_func=lambda label: f"{label} ({counts[label]})",
        key="settle_filter",
    )
with action_col:
    if pending and st.button("Mark all paid", icon=":material/done_all:", use_container_width=True):
        for row in settlements:
            if not row["is_paid"]:
                data.mark_settlement_paid(row["id"], paid=True)
        st.toast("Every transfer on this bill is now marked paid.", icon=":material/check_circle:")
        st.rerun()

visible = [
    row
    for row in settlements
    if active == "All"
    or (active == "Pending" and not row["is_paid"])
    or (active == "Paid" and row["is_paid"])
]

if not settlements:
    ui.card(
        '<p class="sb-title">No debts recorded</p>'
        '<p class="sb-subtitle" style="margin:6px 0 0;">Either the payer covered everyone, '
        "or no one owes a positive amount on this bill.</p>",
        muted=True,
    )
elif not visible:
    ui.card(
        '<p class="sb-title">Nothing in this tab</p>'
        '<p class="sb-subtitle" style="margin:6px 0 0;">Switch the filter to see other '
        "transfers.</p>",
        muted=True,
    )
else:
    columns = st.columns(2, gap="large")
    for index, row in enumerate(visible):
        with columns[index % 2]:
            status = "Paid" if row["is_paid"] else "Pending"
            status_variant = "success" if row["is_paid"] else "warning"
            amount_class = "sb-metric sb-metric--sm" if row["is_paid"] else "sb-metric"
            amount_color = (
                "var(--sb-on-surface-variant)" if row["is_paid"] else "var(--sb-primary)"
            )
            paid_note = (
                f' · paid {ui.format_date(row["paid_at"])}'
                if row["is_paid"] and row["paid_at"]
                else ""
            )

            with st.container(key=f"debt-card-{row['id']}"):
                st.markdown(
                    '<div style="display:flex;align-items:flex-start;justify-content:space-between;'
                    'gap:12px;">'
                    f'<div><p class="sb-title">{ui.esc(row["debtor"])} owes '
                    f'{ui.esc(row["creditor"])}</p>'
                    f'<p class="sb-subtitle">Bill {ui.esc(bill["share_code"])}{paid_note}</p></div>'
                    f'{ui.badge(status, status_variant)}'
                    "</div>"
                    f'<p class="{amount_class} sb-money" style="margin:14px 0 16px;'
                    f'color:{amount_color};">{ui.format_rp(row["amount"])}</p>',
                    unsafe_allow_html=True,
                )
                label = "Mark Unpaid" if row["is_paid"] else "Mark as Paid"
                icon = ":material/undo:" if row["is_paid"] else ":material/check_circle:"
                if st.button(
                    label,
                    key=f"toggle_{row['id']}",
                    icon=icon,
                    type="secondary" if row["is_paid"] else "primary",
                    use_container_width=True,
                ):
                    data.mark_settlement_paid(row["id"], paid=not row["is_paid"])
                    st.rerun()