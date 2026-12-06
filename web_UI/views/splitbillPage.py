import random
import string
import pymysql
import streamlit as st
import data
import logic


def generate_share_code(length=6):
    chars = string.ascii_uppercase + string.digits
    return "".join(random.choices(chars, k=length))


def save_full_bill(
    owner_id,
    title,
    participant_names,
    items,
    tax_amount,
    service_amount,
    payer_name,
    total_paid,
    hasil_split,
):
    """Saves bill, participants, items, shares, payment, and logic.py settlements."""
    conn = None
    try:
        conn = data.get_conn()
        cursor = conn.cursor()

        # 1. Insert into `bills`
        share_code = generate_share_code()
        cursor.execute(
            """
            INSERT INTO bills (owner_id, title, share_code, tax_amount, service_amount, discount_amount)
            VALUES (%s, %s, %s, %s, %s, 0)
            """,
            (owner_id, title, share_code, tax_amount, service_amount),
        )
        bill_id = cursor.lastrowid

        # 2. Insert into `participants`
        participant_map = {}
        for idx, p_name in enumerate(participant_names):
            linked_user_id = owner_id if idx == 0 else None
            cursor.execute(
                "INSERT INTO participants (bill_id, user_id, display_name) VALUES (%s, %s, %s)",
                (bill_id, linked_user_id, p_name),
            )
            participant_map[p_name] = cursor.lastrowid

        # 3. Insert into `bill_items` and `item_shares`
        for item in items:
            cursor.execute(
                "INSERT INTO bill_items (bill_id, name, price, qty) VALUES (%s, %s, %s, %s)",
                (bill_id, item["name"], item["price"], item["qty"]),
            )
            item_id = cursor.lastrowid
            for p_name in item["shared_by"]:
                cursor.execute(
                    "INSERT INTO item_shares (item_id, participant_id, units) VALUES (%s, %s, 1)",
                    (item_id, participant_map[p_name]),
                )

        # 4. Insert into `payments`
        payer_id = participant_map[payer_name]
        cursor.execute(
            "INSERT INTO payments (bill_id, paid_by, amount) VALUES (%s, %s, %s)",
            (bill_id, payer_id, total_paid),
        )

        # 5. Save `settlements` calculated by logic.py
        for p_name, final_owed in hasil_split.items():
            if p_name == payer_name or final_owed <= 0:
                continue
            cursor.execute(
                """
                INSERT INTO settlements (bill_id, from_id, to_id, amount, is_paid)
                VALUES (%s, %s, %s, %s, FALSE)
                """,
                (bill_id, participant_map[p_name], payer_id, final_owed),
            )

        conn.commit()
        return share_code, None

    except pymysql.MySQLError as err:
        if conn:
            conn.rollback()
        return None, f"Database error: {err}"
    finally:
        if conn:
            conn.close()


def render_splitbill_dashboard(user):
    # Top Bar with User Info & Logout
    col_title, col_home, col_user = st.columns([3, 1, 1])
    with col_title:
        st.markdown('<div class="brand-title">SplitBill</div>', unsafe_allow_html=True)
        st.caption(f"Logged in as **{user['name']}** ({user['email']})")
    with col_home:
        if st.button("← Home", use_container_width=True):
            st.switch_page("views/homePage.py")
    with col_user:
        if st.button("Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_info = {}
            st.rerun()

    tab_create, tab_history = st.tabs(["+ Create New Bill", "My Bills & Settlements"])

    # --- TAB 1: CREATE BILL ---
    with tab_create:
        bill_title = st.text_input("Event / Restaurant Name", placeholder="e.g., Makan Malam Blok M")

        st.subheader("1. Participants")
        guests_raw = st.text_input(
            "Add friends (comma-separated)",
            placeholder="e.g., Andi, Siti, Reza",
            help="You are automatically included as the bill creator.",
        )
        guest_list = [g.strip() for g in guests_raw.split(",") if g.strip()]
        participants = list(dict.fromkeys([user["name"]] + guest_list))
        st.info(f"Splitting between ({len(participants)}): **{', '.join(participants)}**")

        st.subheader("2. Order Items")
        if "draft_items" not in st.session_state:
            st.session_state.draft_items = []

        with st.form("add_item_form", clear_on_submit=True):
            c1, c2, c3 = st.columns([3, 2, 1])
            item_name = c1.text_input("Item Name", placeholder="Nasi Goreng")
            item_price = c2.number_input("Unit Price (Rp)", min_value=0, step=1000)
            item_qty = c3.number_input("Qty", min_value=1, value=1, step=1)
            shared_by = st.multiselect("Who shared this item?", participants, default=participants)

            if st.form_submit_button("Add Item"):
                if item_name.strip() and item_price > 0 and shared_by:
                    st.session_state.draft_items.append(
                        {
                            "name": item_name.strip(),
                            "price": int(item_price),
                            "qty": int(item_qty),
                            "shared_by": shared_by,
                        }
                    )
                else:
                    st.warning("Enter an item name, price > 0, and at least one participant.")

        if st.session_state.draft_items:
            for i, it in enumerate(st.session_state.draft_items):
                st.write(
                    f"**{i+1}. {it['name']}** ({it['qty']} × Rp {it['price']:,}) — "
                    f"Shared by: *{', '.join(it['shared_by'])}*"
                )
            if st.button("Clear Items"):
                st.session_state.draft_items = []
                st.rerun()

        st.subheader("3. Split Mode, Tax, Service & Payer")
        split_mode = st.radio(
            "Split Mode",
            ["Bagi per Item", "Bagi Rata"],
            horizontal=True,
        )

        c_tax, c_srv = st.columns(2)
        pajak_persen = c_tax.number_input("Tax / PB1 (%)", min_value=0.0, value=10.0, step=1.0)
        service_persen = c_srv.number_input("Service Charge (%)", min_value=0.0, value=5.0, step=1.0)
        payer = st.selectbox("Who paid the bill upfront?", participants)

        # Format items for logic.py
        logic_items = [
            {
                "nama": it["name"],
                "harga": it["price"] * it["qty"],
                "pemakan": it["shared_by"],
            }
            for it in st.session_state.draft_items
        ]

        hasil_split = {}
        grand_total = 0
        subtotal = sum(it["harga"] for it in logic_items)
        service_rp = round(subtotal * service_persen / 100)
        tax_rp = round((subtotal + service_rp) * pajak_persen / 100)

        if logic_items:
            per_item_result = logic.bagi_per_item(
                logic_items,
                participants,
                pajak_persen=pajak_persen,
                service_persen=service_persen,
            )
            grand_total = sum(per_item_result.values())

            if split_mode == "Bagi Rata":
                hasil_split = logic.bagi_rata(grand_total, participants)
            else:
                hasil_split = per_item_result

            st.metric("Grand Total", f"Rp {grand_total:,}")
            with st.expander("Preview Split Breakdown", expanded=True):
                for nama, jumlah in hasil_split.items():
                    status_txt = " (Payer)" if nama == payer else f" → owes {payer}"
                    st.write(f"- **{nama}**: Rp {jumlah:,}{status_txt}")
        else:
            st.metric("Grand Total", "Rp 0")

        if st.button("Save & Calculate Split", type="primary"):
            if not bill_title.strip():
                st.error("Please enter an Event / Restaurant Name.")
            elif not st.session_state.draft_items:
                st.error("Add at least one item before saving.")
            else:
                code, err = save_full_bill(
                    owner_id=user["id"],
                    title=bill_title.strip(),
                    participant_names=participants,
                    items=st.session_state.draft_items,
                    tax_amount=tax_rp,
                    service_amount=service_rp,
                    payer_name=payer,
                    total_paid=grand_total,
                    hasil_split=hasil_split,
                )
                if err:
                    st.error(err)
                else:
                    st.session_state.draft_items = []
                    st.success(f"Bill saved! Share Code: **{code}**")

    # --- TAB 2: VIEW BILLS & SETTLEMENTS ---
    with tab_history:
        conn = data.get_conn()
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, title, share_code, status, created_at FROM bills WHERE owner_id = %s ORDER BY id DESC",
                (user["id"],),
            )
            my_bills = cursor.fetchall()

            if not my_bills:
                st.info("You haven't created any bills yet.")
            else:
                for b in my_bills:
                    with st.expander(f"{b['title']} — Code: {b['share_code']} ({b['status'].upper()})"):
                        cursor.execute(
                            """
                            SELECT s.id, p_from.display_name AS debtor, p_to.display_name AS creditor,
                                   s.amount, s.is_paid
                            FROM settlements s
                            JOIN participants p_from ON s.from_id = p_from.id
                            JOIN participants p_to ON s.to_id = p_to.id
                            WHERE s.bill_id = %s
                            """,
                            (b["id"],),
                        )
                        debts = cursor.fetchall()
                        if not debts:
                            st.write("No debts recorded for this bill.")
                        for d in debts:
                            col_d, col_btn = st.columns([3, 1])
                            status_label = "PAID" if d["is_paid"] else "UNPAID"
                            col_d.write(
                                f"**{d['debtor']}** owes **{d['creditor']}**: "
                                f"**Rp {d['amount']:,}** (`{status_label}`)"
                            )
                            if not d["is_paid"]:
                                if col_btn.button("Mark Paid", key=f"pay_{d['id']}"):
                                    data.mark_settlement_paid(d["id"], paid=True)
                                    st.rerun()
        conn.close()


# Entry point guard
if not st.session_state.get("logged_in"):
    st.switch_page("views/loginPage.py")
else:
    render_splitbill_dashboard(st.session_state.user_info)