import streamlit as st

if not st.session_state.get("logged_in"):
    st.switch_page("views/loginPage.py")

user = st.session_state.user_info

# Header & Logout
col_title, col_user = st.columns([3, 1])
with col_title:
    st.markdown('<div class="brand-title">SplitBill</div>', unsafe_allow_html=True)
    st.caption(f"Welcome back, **{user['name']}** ({user['email']})")
with col_user:
    if st.button("Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.user_info = {}
        st.rerun()

st.divider()
st.subheader("What would you like to do?")

col1, col2 = st.columns(2, gap="medium")

with col1:
    with st.container(border=True):
        st.markdown("### Split a Bill")
        st.write("Create a new bill, split items with friends, and track settlements.")
        if st.button("Open SplitBill", type="primary", use_container_width=True):
            st.switch_page("views/splitbillPage.py")

with col2:
    with st.container(border=True):
        st.markdown("### Canteen List")
        st.write("Browse canteens, filter by budget or cuisine, or pick a random spot.")
        if st.button("Browse Canteens", use_container_width=True):
            st.switch_page("views/canteenPage.py")