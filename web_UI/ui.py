"""ui.py - shared presentation layer for the SplitBill Streamlit app.

Every page imports from here so the design system (Tropical Olive & Ocean
Teal) stays in one place: Rupiah formatting, the app header with underline
navigation, cards, badges, banners and small layout helpers.

No database or calculation logic lives in this file.
"""

from __future__ import annotations

import datetime as _dt
import html

import streamlit as st

# Design system palette (mirrors .streamlit/config.toml and style.css).
PRIMARY = "#1B4E58"
PRIMARY_BRIGHT = "#54C8CC"
PRIMARY_SOFT = "#D7F4F5"
SECONDARY = "#213702"
ACCENT = "#75A00E"
CITRON = "#DCD964"
SURFACE = "#F6F9EF"
SURFACE_LOW = "#EDF4E3"
SURFACE_CONTAINER = "#FFFFFF"
SURFACE_HIGH = "#E2ECCF"
ON_SURFACE = "#213702"
ON_SURFACE_VARIANT = "#3D5524"
OUTLINE_VARIANT = "#C2D9D6"
SUCCESS = "#3F5D04"
WARNING = "#BE123C"
ERROR = "#B91C1C"

# Pages of the authenticated shell, in navigation order.
NAV_PAGES = (
    ("Bills", "views/homePage.py"),
    ("Record Bill", "views/splitbillPage.py"),
    ("Settlements", "views/settlementsPage.py"),
)

_MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


# ---------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------
def format_rp(amount) -> str:
    """Indonesian Rupiah, dot thousands: 40425 -> 'Rp 40.425'."""
    rounded = int(round(float(amount or 0)))
    sign = "-" if rounded < 0 else ""
    return f"{sign}Rp {abs(rounded):,}".replace(",", ".")


def format_date(value) -> str:
    """'5 Dec 2026' for a date/datetime/ISO string; '' when unknown."""
    if not value:
        return ""
    if isinstance(value, str):
        try:
            value = _dt.datetime.fromisoformat(value)
        except ValueError:
            return value
    if isinstance(value, _dt.datetime):
        return f"{value.day} {_MONTHS[value.month - 1]} {value.year}"
    if isinstance(value, _dt.date):
        return f"{value.day} {_MONTHS[value.month - 1]} {value.year}"
    return str(value)


def esc(value) -> str:
    """Escape any user-entered text before it goes into an HTML string."""
    return html.escape(str(value or ""), quote=True)


def plural(count: int, singular: str, plural_form: str | None = None) -> str:
    return singular if count == 1 else (plural_form or singular + "s")


# ---------------------------------------------------------------
# Chrome
# ---------------------------------------------------------------
def page_header(active: str, *, show_new_bill: bool = True) -> None:
    """App header: wordmark, underline nav and the 'Split New Bill' action."""
    nav_col, action_col = st.columns([5, 2], vertical_alignment="center", gap="large")

    with nav_col:
            # Brand and links in one horizontal row, so the underline tabs sit
            # right after the wordmark like the design reference.
            with st.container(key="app-brand-nav", horizontal=True, gap="large", width="content"):
                st.markdown(
                    '<div class="sb-brand sb-brand--sm">SplitBill</div>', unsafe_allow_html=True
                )
                with st.container(key="app-nav", horizontal=True, gap="large", width="content"):
                    for label, target in NAV_PAGES:
                        # The current page gets a keyed wrapper so style.css can
                        # underline it (Streamlit's own active state is not exposed).
                        key = "nav-active" if label == active else f"nav-{label.lower().replace(' ', '-')}"
                        with st.container(key=key, width="content"):
                            st.page_link(target, label=label)

    with action_col:
        if show_new_bill:
            if st.button("Split New Bill", type="primary", icon=":material/add:", use_container_width=True):
                st.switch_page("views/splitbillPage.py")

    st.markdown('<div class="sb-header"></div>', unsafe_allow_html=True)


def user_bar(user: dict, *, show_home: bool = False) -> None:
    """Signed-in identity plus the Home/Logout actions for inner pages."""
    text_col, home_col, out_col = st.columns([6, 1.4, 1.4], vertical_alignment="center")
    with text_col:
        st.markdown(
            f'<p class="sb-note">Signed in as '
            f'<strong>{esc(user.get("name", ""))}</strong> · {esc(user.get("email", ""))}</p>',
            unsafe_allow_html=True,
        )
    with home_col:
        if show_home and st.button("Home", use_container_width=True):
            st.switch_page("views/homePage.py")
    with out_col:
        if st.button("Logout", use_container_width=True):
            logout()


def logout() -> None:
    st.session_state.logged_in = False
    st.session_state.user_info = {}
    st.switch_page("views/loginPage.py")


def require_login() -> None:
    """Redirect to Sign In when no session exists."""
    if not st.session_state.get("logged_in"):
        st.switch_page("views/loginPage.py")


# ---------------------------------------------------------------
# HTML primitives
# ---------------------------------------------------------------
def card(inner_html: str, *, tight: bool = False, muted: bool = False, extra_class: str = "") -> None:
    cls = "sb-card"
    if tight:
        cls += " sb-card--tight"
    if muted:
        cls += " sb-card--muted"
    if extra_class:
        cls += " " + extra_class
    st.markdown(f'<div class="{cls}">{inner_html}</div>', unsafe_allow_html=True)


def badge(label: str, variant: str = "muted") -> str:
    """Pill badge markup: variant: warning | success | info | muted."""
    return f'<span class="sb-badge sb-badge--{variant}">{esc(label)}</span>'


def chip(label: str) -> str:
    return f'<span class="sb-chip">{esc(label)}</span>'


def material_icons() -> None:
    """Load the Material Symbols font so :material/...: icons render as glyphs."""
    st.markdown(
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
        'family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200'
        '&display=block" />'
        '<style>[data-testid="stIconMaterial"]{font-family:"Material Symbols Outlined";'
        "font-weight:normal;font-style:normal;line-height:1;letter-spacing:normal;"
        "text-transform:none;display:inline-block;white-space:nowrap;"
        "word-wrap:normal;direction:ltr;font-feature-settings:'liga';"
        "-webkit-font-feature-settings:'liga';-webkit-font-smoothing:antialiased;}</style>",
        unsafe_allow_html=True,
    )


def banner(title: str, body: str, *, icon: str = "info") -> None:
    st.markdown(
        f'<div class="sb-banner">'
        f'<span class="material-symbols-outlined sb-banner__icon">{esc(icon)}</span>'
        f'<div><p class="sb-banner__title">{esc(title)}</p>'
        f'<p class="sb-banner__body">{esc(body)}</p></div></div>',
        unsafe_allow_html=True,
    )


def summary_strip(items: list[tuple[str, str]], *, lead: tuple[str, str] | None = None) -> None:
    """Typography-only balance strip above the ledger.

    items: [(label, value_html), ...] rendered on the right.
    lead:  (label, value_html) rendered larger on the left.
    """
    parts = ['<div class="sb-summary">']
    if lead:
        label, value = lead
        parts.append(
            f'<div class="sb-summary__item"><p class="sb-eyebrow">{esc(label)}</p>'
            f'<p class="sb-metric sb-money">{value}</p></div>'
        )
    else:
        parts.append('<div class="sb-summary__item"></div>')

    parts.append('<div class="sb-summary__group">')
    for index, (label, value) in enumerate(items):
        if index:
            parts.append('<div class="sb-summary__divider"></div>')
        parts.append(
            f'<div class="sb-summary__item"><p class="sb-eyebrow">{esc(label)}</p>'
            f'<p class="sb-metric sb-metric--ink sb-metric--sm sb-money">{value}</p></div>'
        )
    parts.append("</div></div>")

    st.markdown("".join(parts), unsafe_allow_html=True)


def section_note(text: str) -> None:
    st.markdown(f'<p class="sb-note">{text}</p>', unsafe_allow_html=True)


def bill_row(bill: dict) -> None:
    """One ledger line: title link, meta, status pill and amount.

    Uses native Streamlit elements so the whole line stays accessible and
    the title/open link carries ?bill=<id> to the settlement tracker.
    """
    settled = bill["status"] == "settled"
    unpaid = int(bill.get("unpaid_count") or 0)

    if settled:
        status_html = badge("Settled", "success")
    elif unpaid:
        status_html = badge(f"{unpaid} unpaid", "warning")
    else:
        status_html = badge("No debts", "muted")

    people = int(bill.get("num_participants") or 0)
    title_col, meta_col, status_col, amount_col = st.columns(
        [3.2, 4.2, 1.8, 1.8], vertical_alignment="center", gap="medium"
    )

    with title_col:
        st.page_link(
            "views/settlementsPage.py",
            label=bill["title"],
            query_params={"bill": bill["id"]},
        )
    with meta_col:
        st.markdown(
            f'<p class="sb-subtitle" style="margin:0;">'
            f"{format_date(bill.get('created_at'))} · paid by "
            f"<strong>{esc(bill.get('payer_name'))}</strong> · "
            f"{people} {plural(people, 'person', 'people')}</p>",
            unsafe_allow_html=True,
        )
    with status_col:
        st.markdown(
            f'<div style="text-align:right;">{status_html}</div>', unsafe_allow_html=True
        )
    with amount_col:
        amount_cls = "sb-subtitle sb-money" if settled else "sb-title sb-money"
        st.markdown(
            f'<p class="{amount_cls}" style="margin:0;text-align:right;">'
            f'{format_rp(bill["grand_total"])}</p>',
            unsafe_allow_html=True,
        )
