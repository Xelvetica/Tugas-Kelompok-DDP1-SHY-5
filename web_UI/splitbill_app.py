"""SplitBill app entry point.

Run from inside web_UI/:  streamlit run splitbill_app.py
"""

import os
import sys

import streamlit as st

# Make data.py, logic.py, ui.py and the views/ pages importable no matter
# which directory Streamlit was launched from.
WEB_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(WEB_DIR, ".."))
LOGIC_DIR = os.path.join(ROOT_DIR, "splitbill logic")

for path in (WEB_DIR, ROOT_DIR, LOGIC_DIR):
    if path not in sys.path:
        sys.path.insert(0, path)

st.set_page_config(
    page_title="SplitBill",
    page_icon="receipt_long",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def load_css(file_name):
    path = os.path.join(WEB_DIR, file_name)
    with open(path, "r", encoding="utf-8") as handle:
        st.markdown(f"<style>{handle.read()}</style>", unsafe_allow_html=True)


load_css("style.css")

st.session_state.setdefault("logged_in", False)
st.session_state.setdefault("user_info", {})

login_view = st.Page("views/loginPage.py", title="Sign In", url_path="sign-in")
home_view = st.Page("views/homePage.py", title="Bills", url_path="bills")
record_view = st.Page("views/splitbillPage.py", title="Record Bill", url_path="record")
settle_view = st.Page("views/settlementsPage.py", title="Settlements", url_path="settlements")
referral_view = st.Page("views/referralPage.py", title="Referral", url_path="referral")

# Every page stays registered so st.switch_page() can reach it from any state;
# each view guards its own access and the navigation chrome stays hidden.
if st.session_state.logged_in:
    pages = [
        st.Page("views/homePage.py", title="Bills", url_path="bills", default=True),
        st.Page("views/splitbillPage.py", title="Record Bill", url_path="record"),
        st.Page("views/settlementsPage.py", title="Settlements", url_path="settlements"),
        st.Page("views/referralPage.py", title="Referral", url_path="referral"),
        login_view,
    ]
else:
    pages = [login_view, home_view, record_view, settle_view, referral_view]

page = st.navigation(pages, position="hidden")
page.run()