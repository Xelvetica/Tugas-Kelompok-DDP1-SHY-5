import streamlit as st
import pandas as pd
import mysql.connector as sql
from mysql.connector import Error

def get_db_connection():
    return sql.connect(
        host='localhost',
        user='root',
        password='',
        database='splitbill'
    )

def login_register(name, email, phone):
    conn = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        #checking if email exists
        cursor.execute(
            'SELECT id, name, email, phone FROM users WHERE email = %s',
            (email,),
        )
        existing_user = cursor.fetchone()

        #updating user data
        if existing_user:
            cursor.execute(
                "UPDATE users SET name = %s, phone = %s WHERE id = %s",
                (name, phone, existing_user['id'])
            )
            conn.commit()
            existing_user['name'] = name
            existing_user['phone'] = phone
            return existing_user, "logged_in", None

        #new user
        cursor.execute(
            "INSERT INTO users (name, email, phone) VALUES (%s, %s, %s)", (name, email, phone), 
        )
        conn.commit()
        new_user = {
            'id': cursor.lastrowid,
            'name': name,
            'email': email,
            'phone': phone,
        }
        return new_user, 'registered', None

    except Error as err:
        return None, None, f'Database error: {err}'
    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()


#session state init
if "logged in" not in st.session_state:
    st.session_state.logged_in = False
if "user_info" not in st.session_state:
    st.session_state.user_info = {}

#login page GUI
def login_page():
    st.title('SplitBill - Sign in')
    st.write('Create an account')

    with st.form('Login_form'):
        name = st.text_input('Display Name', placeholder='e.g. John Doe')
        email = st.text_input('Email', placeholder = 'e.g. johndoe@email.com')
        phone = st.text_input('Phone Number', placeholder = 'e.g. 09123456789')
        submit = st.form_submit_button('Continue')

        if submit:
            clean_name = name.strip()
            clean_email = email.strip()
            clean_phone = phone.strip()

            if not clean_name or not clean_email or not clean_phone:
                st.error('Please fill in your credentials')
                return

            user_data, status, err_msg = login_register(
                clean_name, clean_email, clean_phone
            )

            if err_msg:
                st.error(err_msg)
                return

            st.session_state.logged_in = True
            st.session_state.user_info = user_data
            st.rerun()

#main app
def main_app():
    user = st.session_state.user_info
    st.sidebar.success(f'Signed in as **{user['name']}**')
    st.sidebar.caption(f'User ID: **{user['id']}** | {user['email']}')

def load_css(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


# Call this near the top of login.py
load_css("style.css")

if not st.session_state.logged_in:
    login_page()
else:
    main_app()