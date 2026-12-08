# Design System Implementation Plan

How `web_UI/Design/splitbill_design_system (1).md` maps onto the Streamlit app.

## 1. Token layer

| Design token | Where it lives |
|---|---|
| Palette (`primary`, `surface`, `on-surface`, `warning`, `success`, …) | `web_UI/.streamlit/config.toml` (`[theme]`) **and** CSS custom properties `--sb-*` in `web_UI/style.css` |
| Typography (Plus Jakarta Sans display, Instrument Sans body, Source Code Pro mono) | `theme.font` / `theme.headingFont` / `theme.codeFont` as `<name>:<css-url>`; `--sb-display` / `--sb-body` / `--sb-mono` in CSS |
| Radii (16px cards, 10px controls, pill badges) | `theme.baseRadius` / `theme.buttonRadius`; `--sb-radius-*` |
| Elevation (soft teal ambient shadow) | `--sb-shadow-card`, `--sb-shadow-hover` |
| Motion (120ms state change, ease-out) | `transition: … 120ms ease-out` on buttons, inputs, tabs, links |
| Dot-grid canvas | `radial-gradient` on `[data-testid="stAppViewContainer"]`, 24px grid at 10% teal |

The old `config.toml` was invalid TOML (unescaped Windows paths, duplicate `[server]`,
`[[theme.fontFace]]` instead of `fontFaces`), so the theme silently never loaded. It is
now valid and the tokens are live.

## 2. Component mapping

Streamlit has no native equivalent for several design components, so each is mapped to
the closest primitive and then skinned by `data-testid` (stable) rather than emotion hashes.

| Design component | Streamlit primitive | Skin |
|---|---|---|
| `button-primary` | `st.button(type="primary")` | deep teal fill, 10px radius, hover lift |
| `button-secondary` | `st.button()` | transparent, 1.5px teal border |
| `button-with-icon` | `st.button(icon=":material/add:")` | Material Symbols glyph + label |
| `input-field-text` / `-icon` | `st.text_input` | white field, 1.5px teal border, aqua focus ring |
| `tabs-horizontal` | `st.radio(horizontal=True)` | underline tablist (radio dot hidden) |
| `tabs-with-icon` | `st.tabs` | underline tabs, selection indicator suppressed |
| `card-elevated` | `st.container(key="card-…")` | white surface, 1.5px teal border, 16px radius, ambient shadow |
| `card-action` | keyed container + `st.button` | card holds its own action |
| `card-interactive` | `st.page_link` inside a ledger row | title link, hover teal |
| `nav-menu` | `st.popover` + `st.page_link` rows | burger trigger; page links and Logout in one panel |
| `banner-info` / `-with-action` | `ui.banner()` HTML | teal-tinted panel, Material icon |
| Badges / pills | `ui.badge()` / `ui.chip()` HTML | full-round, warning red / success olive / info teal |
| Ledger sheet | `st.container(key="bill-ledger")` + `st.columns` rows | one bordered sheet, hairline dividers |

## 3. Page mapping

| Mockup | Page | Notes |
|---|---|---|
| `splitbill_bills_home_refined` | `views/homePage.py` | unboxed balance strip, underline filters, search, ledger rows linking to the tracker |
| `splitbill_record_split_bill` | `views/splitbillPage.py` | 7/5 two-column layout, sticky live summary, receipt totals, per-person shares |
| `splitbill_settlement_tracker` | `views/settlementsPage.py` | bill context banner, filter tabs, debt cards with Mark as Paid |
| (sign-in) | `views/loginPage.py` | wordmark, intro card, form card |

## 4. Shared layer

`web_UI/ui.py` owns everything presentational: `format_rp` (Rp 40.425, tabular figures),
`format_date`, `page_header` (wordmark + burger menu + Split New Bill), `user_bar`,
`card`, `badge`, `chip`, `banner`, `summary_strip`, `bill_row`, `material_icons`.

## 5. Correctness dependency

The live summary in the mockup shows a receipt total that the per-person shares must
match exactly. That required fixing `logic.bagi_per_item` to the PRD's staged
largest-remainder allocation (BR-3b) targeting the bill-level total (BR-3a); the old
single-stage float rounding was off by ±1 rupiah in ~16.5% of bills. Verified over
20,000 randomized bills with zero mismatches, plus 6 new unit tests.

## 6. Verification

Each page was rendered in a real browser and checked for computed styles (fonts, colors,
radii, grid width), then exercised end to end: sign in → add people → add item → live
split → save → settlement tracker → mark paid → bill status flips to `settled`.
