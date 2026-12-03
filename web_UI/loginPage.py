import streamlit as st
import pandas as pd
import mysql.connector as sql
from mysql.connector import Error

def get_db_connection():
    return sql.connector.connect(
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
            'SELECT ID, name, email, phone FROM users WHERE email = %s', (email,)
        )
        existing_user = cursor.fetchnon()

        #updating user data
        if existing_user:
            cursor.execute(
                "UPDATE users SET name = %s, phone = %s WHERE id = %s"
            )
            conn.commit()
            existing_user['name'] = name
            existing_user['phone'] = phone
            return existing_user, "logged_in", None

        #new user
        cursor.execute(
            "INSERT INTO users (name, email, phone) VALUES (%s, %s, %s)", (name, email, phone)
        )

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