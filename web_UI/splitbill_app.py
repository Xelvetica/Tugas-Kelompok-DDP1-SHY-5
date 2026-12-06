import streamlit as st
import os
import sys

# Izinkan import data.py dan logic.py dari folder utama (root)
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LOGIC_DIR = os.path.join(ROOT_DIR, "splitbill logic")

for path in (ROOT_DIR, LOGIC_DIR):
    if path not in sys.path:
        sys.path.insert(0, path)

# 1. Page configuration (must be the very first Streamlit command)
st.set_page_config(page_title="SplitBill", layout="wide")


# 2. Load your green & turquoise CSS globally for all pages
def load_css(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


load_css("style.css")

# 3. Initialize session state variables so they exist across all pages
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_info" not in st.session_state:
    st.session_state.user_info = {}

# 4. Register your two pages from the views/ folder
login_view = st.Page("views/loginPage.py", title="Sign In", default=True)
home_view = st.Page("views/homePage.py", title="Home", default=True)
canteen_view = st.Page("views/canteenlistPage.py", title="Canteens & Dining")
splitbill_view = st.Page("views/splitbillPage.py", title="SplitBill Dashboard")

# 5. Switch pages automatically based on login status
if not st.session_state.logged_in:
    # Hide the sidebar navigation while on the login page
    pg = st.navigation([login_view], position="hidden")
else:
    # Once logged in, show the SplitBill dashboard
    pg = st.navigation([splitbill_view])

# 6. Run the active page
pg.run()