import streamlit as st
import pandas as pd
import pymysql
from mysql.connector import Error
import data
import logic

def get_db_connection():
    return pymysql.connect(
        host='localhost',
        user='root',
        password='',
        database='splitbill'
    )

st.markdown('<div class="brand-title">SplitBill</div>', unsafe_allow_html=True)
st.subheader("Sign In")
st.write("Enter your details to create or join a bill.")

with st.form("login_form"):
    name = st.text_input("Display Name", placeholder="e.g., Budi")
    email = st.text_input("Email", placeholder="budi@example.com")
    phone = st.text_input("Phone Number", placeholder="08123456789")
    submit = st.form_submit_button("Continue")

    if submit:
        clean_name = name.strip()
        clean_email = email.strip().lower()
        clean_phone = phone.strip()

        if not clean_name or not clean_email or not clean_phone:
            st.error("Please fill in your name, email, and phone number.")
        else:
            try:
                user_data, status = data.login_or_register_user(
                    clean_name, clean_email, clean_phone
                )
                st.session_state.logged_in = True
                st.session_state.user_info = user_data
                st.rerun()
            except pymysql.MySQLError as err:
                st.error(f"Database error: {err}")


#session state init
if "logged in" not in st.session_state:
    st.session_state.logged_in = False
if "user_info" not in st.session_state:
    st.session_state.user_info = {}

#main app
def main_app():
    user = st.session_state.user_info
    st.sidebar.success(f'Signed in as **{user['name']}**')
    st.sidebar.caption(f'User ID: **{user['id']}** | {user['email']}')