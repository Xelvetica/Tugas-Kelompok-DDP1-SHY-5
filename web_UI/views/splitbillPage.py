"""Record Bill — draft a bill and watch the split update live.

Mirrors Design/splitbill_record_split_bill/code.html: a setup column
(details, people, items, split mode, tax) and a sticky live summary.
"""

from __future__ import annotations

import streamlit as st

import services
import logic
import ui

ui.require_login()
user = st.session_state.user_info

SPLIT_MODES = ("Bagi per Item", "Bagi Rata")


def draft() -> dict:
    """Working draft, reset by Reset Draft / a successful save."""
    state = st.session_state
    state.setdefault("draft_title", "")
    state.setdefault("draft_guests", [])
    state.setdefault("draft_items", [])
    state.setdefault("draft_mode", SPLIT_MODES[0])
    state.setdefault("draft_tax", 10.0)
    state.setdefault("draft_service", 5.0)
    state.setdefault("draft_payer", user["name"])
    state.setdefault("draft_share_code", None)
    return state


state = draft()
participants = list(dict.fromkeys([user["name"]] + list(state.draft_guests)))

if state.draft_payer not in participants:
    state.draft_payer = participants[0]

ui.page_header("Record Bill")
ui.user_bar(user)

if state.draft_share_code:
    ui.card(
        f'<p class="sb-eyebrow">Bill saved</p>'
        f'<p class="sb-title sb-title--lg" style="margin:6px 0 0;">Share code '
        f'<span style="font-family:var(--sb-mono);letter-spacing:1px;color:var(--sb-primary);">'
        f"{ui.esc(state.draft_share_code)}</span></p>"
        '<p class="sb-subtitle" style="margin:6px 0 0;">Send this code to your table so they '
        "can check what they owe.</p>",
        tight=True,
    )

left, right = st.columns([7, 5], gap="large", vertical_alignment="top")

# =====================================================================
# Left column: setup
# =====================================================================
with left:
    # --- Bill details -------------------------------------------------
    with st.container(key="card-details"):
        st.markdown('<p class="sb-title sb-title--lg">Bill Details</p>', unsafe_allow_html=True)
        name_col, payer_col = st.columns(2, gap="medium")
        with name_col:
            state.draft_title = st.text_input(
                "Restaurant Name",
                value=state.draft_title,
                placeholder="e.g. Sate Khas Senayan",
                key="input_title",
            )
        with payer_col:
            state.draft_payer = st.selectbox(
                "Paid By",
                participants,
                index=participants.index(state.draft_payer),
                key="input_payer",
            )

        st.markdown(
                    '<p class="sb-eyebrow" style="display:flex;justify-content:space-between;'
                    'margin-top:8px;">'
                    "<span>People at the table</span>"
                    f'<span style="letter-spacing:0;text-transform:none;font-weight:400;">'
                    f"{len(participants)} {ui.plural(len(participants), 'person', 'people')}"
                    "</span></p>",
            unsafe_allow_html=True,
        )
        if participants:
            st.markdown(
                '<div style="display:flex;flex-wrap:wrap;gap:8px;margin:4px 0 10px;">'
                + "".join(
                    ui.chip(f"{name} · payer" if name == state.draft_payer else name)
                    for name in participants
                )
                + "</div>",
                unsafe_allow_html=True,
            )

        guest_col, add_col = st.columns([3, 1], vertical_alignment="bottom", gap="small")
        with guest_col:
            new_guest = st.text_input(
                "Add a friend",
                placeholder="Type a friend's name…",
                key="input_new_guest",
            )
        with add_col:
            if st.button("Add Person", use_container_width=True):
                clean = (new_guest or "").strip()
                if not clean:
                    st.toast("Type a name first.", icon=":material/info:")
                elif clean in participants:
                    st.toast(f"{clean} is already at the table.", icon=":material/info:")
                else:
                    state.draft_guests = list(state.draft_guests) + [clean]
                    st.rerun()

        if len(participants) > 1:
            removable = [name for name in participants if name != user["name"]]
            with st.expander("Remove someone"):
                victim = st.selectbox("Participant", removable, key="remove_pick")
                if st.button("Remove", key="remove_btn"):
                    state.draft_guests = [
                        name for name in state.draft_guests if name != victim
                    ]
                    cleaned = []
                    for item in state.draft_items:
                        eaters = [name for name in item["shared_by"]
                                  if name != victim]
                        if eaters:  # drop items nobody shares any more
                            item["shared_by"] = eaters
                            cleaned.append(item)
                    state.draft_items = cleaned
                    if state.draft_payer == victim:
                        state.draft_payer = user["name"]
                    st.rerun()

    # --- Split mode + items -------------------------------------------
    with st.container(key="card-items"):
        state.draft_mode = st.radio(
            "Split mode",
            SPLIT_MODES,
            index=SPLIT_MODES.index(state.draft_mode),
            horizontal=True,
            label_visibility="collapsed",
            key="input_mode",
        )

        equal_split = state.draft_mode == "Bagi Rata"

        if equal_split:
            # Everyone shares everything, so keep item eaters in step with the
            # table as people are added or removed.
            for item in state.draft_items:
                if item["shared_by"] != participants:
                    item["shared_by"] = list(participants)
            ui.banner(
                "Equal split across the table",
                "The grand total (including PB1 tax and service charge) is divided equally "
                "among everyone at the table.",
                icon="groups",
            )

        # The receipt is the source of the grand total (BR-3a), so items are
        # collected in BOTH modes — Bagi Rata divides the total they add up to.
        if state.draft_items:
            for index, item in enumerate(state.draft_items):
                row_title, row_amount, row_remove = st.columns(
                    [6, 2, 1], vertical_alignment="center", gap="small"
                )
                with row_title:
                    detail = f'{item["qty"]} × {ui.format_rp(item["price"])}'
                    if not equal_split:
                        detail += (
                            f' · shared by {ui.esc(", ".join(item["shared_by"]))}'
                        )
                    st.markdown(
                        f'<p class="sb-title sb-title--xs">{ui.esc(item["name"])}'
                        '<span class="sb-note sb-note--sm" '
                        'style="font-weight:400;display:block;">'
                        f"{detail}</span></p>",
                        unsafe_allow_html=True,
                    )
                with row_amount:
                    st.markdown(
                        f'<p class="sb-money sb-title" style="text-align:right;margin:0;">'
                        f'{ui.format_rp(item["price"] * item["qty"])}</p>',
                        unsafe_allow_html=True,
                    )
                with row_remove:
                    if st.button(
                        "",
                        key=f"del_item_{index}",
                        icon=":material/delete:",
                        help="Remove item",
                        type="tertiary",
                    ):
                        state.draft_items = [
                            entry
                            for position, entry in enumerate(state.draft_items)
                            if position != index
                        ]
                        st.rerun()
        else:
            st.markdown(
                '<p class="sb-note">No dishes yet — add the first one below.</p>',
                unsafe_allow_html=True,
            )

        scoped_form = st.container(key="card-add-item")
        with scoped_form:
            st.markdown(
                '<div style="height:1px;background:var(--sb-outline-variant);'
                'margin:2px 0 12px;"></div>',
                unsafe_allow_html=True,
            )
            with st.form("add_item_form", clear_on_submit=True, border=False):
                dish_col, price_col = st.columns([3, 2], gap="small")
                with dish_col:
                    dish_name = st.text_input(
                        "Dish or Drink", placeholder="e.g. Tahu Gejrot"
                    )
                with price_col:
                    price = st.number_input(
                        "Price (Rp)",
                        min_value=0,
                        step=1000,
                        value=None,
                        placeholder="35000",
                    )
                if equal_split:
                    # Who ate what is irrelevant when the total is split evenly.
                    qty = st.number_input("Qty", min_value=1, value=1, step=1)
                    shared_by = list(participants)
                else:
                    qty_col, who_col = st.columns([1, 3], gap="small")
                    with qty_col:
                        qty = st.number_input("Qty", min_value=1, value=1, step=1)
                    with who_col:
                        shared_by = st.multiselect(
                            "Who shared it?", participants, default=participants
                        )

                submitted = st.form_submit_button(
                    "Add Item", type="primary", icon=":material/add:"
                )
        if submitted:
            if not (dish_name or "").strip():
                st.warning("Give the dish a name.")
            elif not price:
                st.warning("Enter a price above zero.")
            elif not shared_by:
                st.warning("Pick at least one person who shared it.")
            else:
                state.draft_items = list(state.draft_items) + [
                    {
                        "name": dish_name.strip(),
                        "price": int(price),
                        "qty": int(qty),
                        "shared_by": list(shared_by),
                    }
                ]
                st.rerun()

    # --- Tax & service -------------------------------------------------
    with st.container(key="card-tax"):
        st.markdown('<p class="sb-title">Tax &amp; Service Charge</p>', unsafe_allow_html=True)
        tax_col, service_col = st.columns(2, gap="medium")
        with tax_col:
            state.draft_tax = st.number_input(
                "PB1 Restaurant Tax (%)",
                min_value=0.0,
                max_value=30.0,
                step=1.0,
                value=float(state.draft_tax),
                format="%g",
                key="input_tax",
            )
        with service_col:
            state.draft_service = st.number_input(
                "Service Charge (%)",
                min_value=0.0,
                max_value=30.0,
                step=1.0,
                value=float(state.draft_service),
                format="%g",
                key="input_service",
            )
        ui.banner(
            "How tax is shared",
            "Tax and service are spread proportionally over each person's ordered items, "
            "so the shares always add up to the grand total.",
            icon="info",
        )

# =====================================================================
# Compute the live split
# =====================================================================
logic_items = [
    {"nama": item["name"], "harga": item["price"] * item["qty"], "pemakan": item["shared_by"]}
    for item in state.draft_items
]

error_message = None
totals = {"subtotal": 0, "service_amount": 0, "tax_amount": 0, "grand_total": 0}
shares: dict[str, int] = {}

if state.draft_items:
    try:
        totals = services.hitung_total(logic_items, state.draft_tax, state.draft_service)
        if state.draft_mode == "Bagi Rata":
            shares = logic.bagi_rata(totals["grand_total"], participants)
        else:
            shares = logic.bagi_per_item(
                logic_items, participants, state.draft_tax, state.draft_service
            )
    except ValueError as err:
        error_message = str(err)
        totals = {"subtotal": 0, "service_amount": 0, "tax_amount": 0, "grand_total": 0}
        shares = {}

# =====================================================================
# Right column: live split summary
# =====================================================================
with right:
    with st.container(key="card-summary"):
        st.markdown(
            '<p class="sb-title sb-title--lg">Live Split Summary</p>'
            f'<p class="sb-subtitle">{ui.esc(state.draft_mode)} · Paid by '
            f"<strong>{ui.esc(state.draft_payer)}</strong></p>",
            unsafe_allow_html=True,
        )

        if error_message:
            st.error(error_message)

        grand_total = totals["grand_total"]
        st.markdown(
            '<div style="display:flex;justify-content:space-between;padding:6px 0;">'
            '<span class="sb-note">Subtotal</span>'
            f'<span class="sb-money sb-note">{ui.format_rp(totals["subtotal"])}</span></div>'
            '<div style="display:flex;justify-content:space-between;padding:6px 0;">'
            f'<span class="sb-note">PB1 Tax ({state.draft_tax:g}%)</span>'
            f'<span class="sb-money sb-note">{ui.format_rp(totals["tax_amount"])}</span></div>'
            '<div style="display:flex;justify-content:space-between;padding:6px 0;">'
            f'<span class="sb-note">Service Charge ({state.draft_service:g}%)</span>'
            f'<span class="sb-money sb-note">{ui.format_rp(totals["service_amount"])}</span></div>'
            '<div style="display:flex;justify-content:space-between;align-items:baseline;'
            'padding:12px 0 0;margin-top:6px;border-top:1px solid var(--sb-outline-variant);">'
            '<span class="sb-title">Grand Total</span>'
            f'<span class="sb-metric sb-money">{ui.format_rp(grand_total)}</span></div>',
            unsafe_allow_html=True,
        )

        if shares:
            st.markdown(
                '<p class="sb-eyebrow" style="margin-top:14px;">Per-person share</p>',
                unsafe_allow_html=True,
            )
            rows_html = []
            for name, amount in shares.items():
                badge_html = ui.badge("payer", "info") if name == state.draft_payer else ""
                rows_html.append(
                    '<div style="display:flex;align-items:center;justify-content:space-between;'
                    'gap:12px;padding:8px 0;border-bottom:1px solid var(--sb-outline-variant);">'
                    f'<span class="sb-note" style="color:var(--sb-on-surface);font-weight:600;">'
                    f"{ui.esc(name)} {badge_html}</span>"
                    f'<span class="sb-title sb-money" style="margin:0;">'
                    f"{ui.format_rp(amount)}</span></div>"
                )
            st.markdown("".join(rows_html), unsafe_allow_html=True)
            st.markdown(
                f'<p class="sb-note" style="margin-top:10px;">Shares add up to '
                f"{ui.format_rp(sum(shares.values()))}, matching the receipt.</p>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<p class="sb-note" style="margin-top:12px;">Add an item and the per-person '
                "breakdown appears here.</p>",
                unsafe_allow_html=True,
            )

        st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)
        save_col, reset_col = st.columns([2, 1], gap="small")
        with save_col:
            save_clicked = st.button(
                "Save & Track Debts", type="primary", use_container_width=True
            )
        with reset_col:
            if st.button("Reset", use_container_width=True):
                for key in (
                    "draft_title",
                    "draft_guests",
                    "draft_items",
                    "draft_mode",
                    "draft_tax",
                    "draft_service",
                    "draft_payer",
                    "draft_share_code",
                ):
                    st.session_state.pop(key, None)
                for key in ("input_title", "input_payer", "input_mode", "input_tax", "input_service"):
                    st.session_state.pop(key, None)
                st.rerun()

if save_clicked:
    if not (state.draft_title or "").strip():
        st.error("Please enter an Event / Restaurant Name.")
    elif not state.draft_items:
        st.error("Add at least one item before saving.")
    elif error_message:
        st.error(error_message)
    else:
        code, failure = services.save_full_bill(
            owner_id=user["id"],
            title=state.draft_title.strip(),
            participant_names=participants,
            items=[
                {
                    "name": item["name"],
                    "price": item["price"],
                    "qty": item["qty"],
                    "shared_by": item["shared_by"],
                }
                for item in state.draft_items
            ],
            tax_amount=totals["tax_amount"],
            service_amount=totals["service_amount"],
            payer_name=state.draft_payer,
            total_paid=grand_total,
            hasil_split=shares,
        )
        if failure:
            st.error(failure)
        else:
            st.session_state.draft_share_code = code
            st.session_state.draft_items = []
            st.session_state.draft_title = ""
            for key in ("input_title",):
                st.session_state.pop(key, None)
            st.toast(f"Bill saved · share code {code}", icon=":material/check_circle:")
            st.rerun()