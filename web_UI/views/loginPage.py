"""Sign In — email-keyed identity (PRD FR-1)."""

import streamlit as st

import data
import ui

# Session state must exist before anything reads it (the old page used a
# misspelled "logged in" key).
st.session_state.setdefault("logged_in", False)
st.session_state.setdefault("user_info", {})

if st.session_state.get("logged_in"):
    st.switch_page("views/homePage.py")

st.markdown(
    '<div class="sb-brand">SplitBill</div>'
    '<p class="sb-note" style="margin:6px 0 0;">Split restaurant bills with friends, '
    "down to the rupiah.</p>",
    unsafe_allow_html=True,
)
st.markdown('<div style="height:24px"></div>', unsafe_allow_html=True)

left, right = st.columns([1, 1.15], gap="large", vertical_alignment="top")

with left:
    ui.card(
        '<p class="sb-eyebrow">No password needed</p>'
        '<p class="sb-title sb-title--lg" style="margin:6px 0 0;">Sign in with your email</p>'
        '<p class="sb-subtitle" style="margin:8px 0 0;">We look your email up and either '
        "welcome you back or create your account. Everything stays tied to that address.</p>"
        '<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:18px;">'
        f'{ui.chip("Bagi per Item")}{ui.chip("Bagi Rata")}{ui.chip("PB1 + service")}'
        "</div>"
    )

with right:
    with st.form("login_form"):
        st.markdown('<p class="sb-title sb-title--lg">Sign In</p>', unsafe_allow_html=True)
        st.markdown(
            '<p class="sb-subtitle" style="margin:2px 0 8px;">Enter your details to '
            "create or join a bill.</p>",
            unsafe_allow_html=True,
        )

        name = st.text_input("Display Name", placeholder="e.g., Budi")
        email = st.text_input("Email", placeholder="budi@example.com")
        phone = st.text_input("Phone Number", placeholder="08123456789")
        submit = st.form_submit_button("Continue", type="primary", use_container_width=True)

    if submit:
        clean_name = (name or "").strip()
        clean_email = (email or "").strip().lower()
        clean_phone = (phone or "").strip()

        if not (clean_name and clean_email and clean_phone):
            st.error("Please fill in your name, email, and phone number.")
        elif "@" not in clean_email or "." not in clean_email.split("@")[-1]:
            st.error("That email address doesn't look right.")
        else:
            try:
                user_data, status = data.login_or_register_user(
                    clean_name, clean_email, clean_phone
                )
            except Exception as err:  # noqa: BLE001 - show the failure, never a traceback
                st.error(f"Could not reach the database: {err}")
            else:
                st.session_state.logged_in = True
                st.session_state.user_info = user_data
                st.toast(
                    "Welcome back!" if status == "logged_in" else "Account created!",
                    icon=":material/check_circle:",
                )
                st.switch_page("views/homePage.py")