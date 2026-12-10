"""Referral — share a bill's code so friends can join its tracking.

A bill already carries a share_code (see database/schema_mysql.sql: "untuk
link yang dibagikan ke teman"). This page exposes that code and lets a
friend redeem it, which simply adds them as a participant of that bill via
data.add_participant(). No new tables, and data.py is untouched.
"""

import importlib

import streamlit as st

import services
import ui

# Streamlit keeps imported modules in sys.modules across reruns and only
# re-executes page scripts. A server started before these helpers existed
# therefore still holds the old services module, so reload it once when the
# expected API is missing instead of failing the whole page.
if not hasattr(services, "join_bill_by_code"):
    services = importlib.reload(services)

ui.require_login()
ui.material_icons()
user = st.session_state.user_info

ui.page_header("Referral")
ui.user_bar(user)

try:
    shared = services.list_shared_bills(user["id"])
    joined = services.list_joined_bills(user["id"])
except Exception as err:  # noqa: BLE001 - NFR-6: never surface a traceback
    st.error(f"Could not load your shared bills: {err}")
    st.stop()

# ---------------------------------------------------------------
# Summary
# ---------------------------------------------------------------
total_friends = sum(max(int(bill["num_participants"]) - 1, 0) for bill in shared)
ui.summary_strip(
    [
        ("Bills shared", str(len(shared))),
        ("Friends joined", str(total_friends)),
        ("Bills you joined", str(len(joined))),
    ],
    lead=("Share a code, split together", "Invite by code"),
)

# ---------------------------------------------------------------
# Join with a code
# ---------------------------------------------------------------
with st.form("join_bill_form", clear_on_submit=True):
    st.markdown('<p class="sb-title sb-title--lg">Join a bill</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sb-subtitle" style="margin:2px 0 8px;">Got a code from a friend? '
        "Enter it to join their bill tracking.</p>",
        unsafe_allow_html=True,
    )
    code_input = st.text_input("Bill code", placeholder="e.g., A1B2C3", max_chars=20)
    join_submitted = st.form_submit_button(
        "Join bill", type="primary", use_container_width=True
    )

if join_submitted:
    clean_code = (code_input or "").strip().upper().replace(" ", "")
    if not clean_code:
        st.error("Enter the code your friend shared.")
    else:
        bill, failure = services.join_bill_by_code(
            clean_code, user["id"], user.get("name")
        )
        if failure:
            st.error(failure)
        else:
            st.toast(
                f"Joined {bill['title']} · {bill['share_code']}",
                icon=":material/check_circle:",
            )
            st.session_state.settlement_bill_id = bill["id"]
            st.switch_page("views/settlementsPage.py")

# ---------------------------------------------------------------
# Codes to share
# ---------------------------------------------------------------
st.markdown(
    '<p class="sb-eyebrow" style="margin-top:6px;">Your bills to share</p>',
    unsafe_allow_html=True,
)

if not shared:
    ui.card(
        '<p class="sb-title">No bills to share yet</p>'
        '<p class="sb-subtitle" style="margin:6px 0 0;">Record a bill first, then share its '
        "code so friends can join the tracking.</p>",
        muted=True,
    )
    if st.button("Split New Bill", type="primary", icon=":material/add:"):
        st.switch_page("views/splitbillPage.py")
else:
    with st.container(key="referral-ledger"):
        for bill in shared:
            people = int(bill["num_participants"] or 0)
            friends = max(people - 1, 0)
            status_html = (
                ui.badge("Settled", "success")
                if bill["status"] == "settled"
                else ui.badge("Open", "warning")
            )

            with st.container(
                key=f"referral-row-{bill['id']}",
                horizontal=True,
                vertical_alignment="center",
                gap="medium",
                wrap=False,
            ):
                with st.container(key=f"referral-main-{bill['id']}", width="stretch"):
                    st.markdown(
                        f'<p class="sb-bill-row__title">{ui.esc(bill["title"])}</p>'
                        '<p class="sb-bill-row__meta">'
                        f"{ui.format_date(bill['created_at'])} · "
                        f"{people} {ui.plural(people, 'person', 'people')} · "
                        f"{friends} {ui.plural(friends, 'friend')} joined</p>",
                        unsafe_allow_html=True,
                    )
                with st.container(key=f"referral-side-{bill['id']}", width="content"):
                    st.markdown(status_html, unsafe_allow_html=True)
                    with st.container(
                        key=f"referral-code-{bill['id']}",
                        horizontal=True,
                        vertical_alignment="center",
                        gap="small",
                        wrap=False,
                    ):
                        st.markdown(
                            f'<p class="sb-bill-row__amount sb-money">'
                            f"{ui.esc(bill['share_code'])}</p>",
                            unsafe_allow_html=True,
                        )
                        if st.button(
                            "Copy",
                            key=f"referral-copy-{bill['id']}",
                            icon=":material/content_copy:",
                            type="tertiary",
                            help=f"Copy code {bill['share_code']}",
                        ):
                            st.toast(
                                f"Code {bill['share_code']} — share it with your friends",
                                icon=":material/content_copy:",
                            )

# ---------------------------------------------------------------
# Bills joined from someone else's code
# ---------------------------------------------------------------
if joined:
    st.markdown(
        '<p class="sb-eyebrow" style="margin-top:6px;">Bills you joined</p>',
        unsafe_allow_html=True,
    )
    with st.container(key="referral-ledger-joined"):
        for bill in joined:
            people = int(bill["num_participants"] or 0)
            status_html = (
                ui.badge("Settled", "success")
                if bill["status"] == "settled"
                else ui.badge("Open", "warning")
            )

            with st.container(
                key=f"joined-row-{bill['id']}",
                horizontal=True,
                vertical_alignment="center",
                gap="medium",
                wrap=False,
            ):
                with st.container(key=f"joined-main-{bill['id']}", width="stretch"):
                    st.markdown(
                        f'<p class="sb-bill-row__title">{ui.esc(bill["title"])}</p>'
                        '<p class="sb-bill-row__meta">'
                        f"Shared by {ui.esc(bill.get('owner_name') or 'a friend')} · "
                        f"{people} {ui.plural(people, 'person', 'people')}</p>",
                        unsafe_allow_html=True,
                    )
                with st.container(key=f"joined-side-{bill['id']}", width="content"):
                    st.markdown(status_html, unsafe_allow_html=True)
                    with st.container(
                        key=f"joined-amount-{bill['id']}",
                        horizontal=True,
                        vertical_alignment="center",
                        gap="small",
                        wrap=False,
                    ):
                        st.markdown(
                            f'<p class="sb-bill-row__amount sb-money">'
                            f"{ui.format_rp(bill['grand_total'])}</p>",
                            unsafe_allow_html=True,
                        )
                        if st.button(
                            "Open",
                            key=f"joined-open-{bill['id']}",
                            icon=":material/arrow_forward:",
                            type="tertiary",
                            help=f"Open {bill['title']}",
                        ):
                            st.session_state.settlement_bill_id = bill["id"]
                            st.switch_page("views/settlementsPage.py")
