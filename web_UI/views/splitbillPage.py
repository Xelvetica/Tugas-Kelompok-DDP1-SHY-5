import random
import string
import mysql.connector
from mysql.connector import Error
import streamlit as st
import data

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="splitbill",
    )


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
    discount_amount,
    payer_name,
    total_paid,
):
    """Saves bill, participants, items, shares, payment, and calculated settlements in one transaction."""
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        # 1. Insert into `bills`
        share_code = generate_share_code()
        cursor.execute(
            """
            INSERT INTO bills (owner_id, title, share_code, tax_amount, service_amount, discount_amount)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (owner_id, title, share_code, tax_amount, service_amount, discount_amount),
        )
        bill_id = cursor.lastrowid

        # 2. Insert into `participants` and map display_name -> participant_id
        participant_map = {}
        for idx, p_name in enumerate(participant_names):
            # Link the first participant (creator) to their `users.id`; guests get NULL
            linked_user_id = owner_id if idx == 0 else None
            cursor.execute(
                "INSERT INTO participants (bill_id, user_id, display_name) VALUES (%s, %s, %s)",
                (bill_id, linked_user_id, p_name),
            )
            participant_map[p_name] = cursor.lastrowid

        # Track how much each participant owes before tax/service/discount
        raw_owed = {p_name: 0.0 for p_name in participant_names}
        subtotal = 0.0

        # 3. Insert into `bill_items` and `item_shares`
        for item in items:
            item_total = item["price"] * item["qty"]
            subtotal += item_total

            cursor.execute(
                "INSERT INTO bill_items (bill_id, name, price, qty) VALUES (%s, %s, %s, %s)",
                (bill_id, item["name"], item["price"], item["qty"]),
            )
            item_id = cursor.lastrowid

            shared_by = item["shared_by"]
            split_cost = item_total / len(shared_by)

            for p_name in shared_by:
                raw_owed[p_name] += split_cost
                cursor.execute(
                    "INSERT INTO item_shares (item_id, participant_id, units) VALUES (%s, %s, %s)",
                    (item_id, participant_map[p_name], 1),
                )

        # 4. Insert into `payments` (who paid upfront)
        payer_id = participant_map[payer_name]
        cursor.execute(
            "INSERT INTO payments (bill_id, paid_by, amount) VALUES (%s, %s, %s)",
            (bill_id, payer_id, total_paid),
        )

        # 5. Distribute tax, service, and discount proportionally & save `settlements`
        net_adjustments = tax_amount + service_amount - discount_amount
        for p_name, base_cost in raw_owed.items():
            if p_name == payer_name:
                continue  # Payer doesn't owe themselves

            share_ratio = (base_cost / subtotal) if subtotal > 0 else (1 / len(participant_names))
            final_owed = round(base_cost + (net_adjustments * share_ratio))

            if final_owed > 0:
                cursor.execute(
                    """
                    INSERT INTO settlements (bill_id, from_id, to_id, amount, is_paid)
                    VALUES (%s, %s, %s, %s, FALSE)
                    """,
                    (bill_id, participant_map[p_name], payer_id, final_owed),
                )

        conn.commit()
        return share_code, None

    except Error as err:
        if conn:
            conn.rollback()
        return None, f"Database error: {err}"
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


def render_splitbill_dashboard(user):
    # Top Bar with User Info & Logout
    col_title, col_user = st.columns([3, 1])
    with col_title:
        st.markdown('<div class="brand-title">SplitBill</div>', unsafe_allow_html=True)
        st.caption(f"Logged in as **{user['name']}** ({user['email']})")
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
        # Creator is always first; remove duplicates while preserving order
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

        st.subheader("3. Tax, Service, Discount & Payer")
        c_tax, c_srv, c_disc = st.columns(3)
        tax_amt = c_tax.number_input("Tax (Rp)", min_value=0, step=1000)
        srv_amt = c_srv.number_input("Service Charge (Rp)", min_value=0, step=1000)
        disc_amt = c_disc.number_input("Discount (Rp)", min_value=0, step=1000)

        payer = st.selectbox("Who paid the bill upfront?", participants)

        subtotal = sum(it["price"] * it["qty"] for it in st.session_state.draft_items)
        grand_total = max(0, subtotal + int(tax_amt) + int(srv_amt) - int(disc_amt))
        st.metric("Grand Total", f"Rp {grand_total:,}")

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
                    tax_amount=int(tax_amt),
                    service_amount=int(srv_amt),
                    discount_amount=int(disc_amt),
                    payer_name=payer,
                    total_paid=grand_total,
                )
                if err:
                    st.error(err)
                else:
                    st.session_state.draft_items = []
                    st.success(f"Bill saved! Share Code: **{code}**")

    # --- TAB 2: VIEW BILLS & SETTLEMENTS ---
    with tab_history:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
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
                                cursor.execute(
                                    "UPDATE settlements SET is_paid = TRUE, paid_at = NOW() WHERE id = %s",
                                    (d["id"],),
                                )
                                conn.commit()
                                st.rerun()

        cursor.close()
        conn.close()

# Guard against direct access if not logged in
if not st.session_state.get("logged_in"):
    st.switch_page("views/loginPage.py")
else:
    render_splitbill_dashboard(st.session_state.user_info)