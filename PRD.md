# PRD — SplitBill

**Product Requirements Document · Source of Truth**

| Field | Value |
|---|---|
| Product | SplitBill (aplikasi patungan / bill splitting) |
| Repository | `Xelvetica/Tugas-Kelompok-DDP1-SHY-5` |
| Course | Dasar-Dasar Pemrograman 1 (DDP1) — Kelompok SHY-5 |
| Document version | 1.0 |
| Status | Living document — authoritative for scope and behavior |
| Last updated | 2026-12-06 |
| Owner | Kelompok SHY-5 |

> **Change control.** This document is the single source of truth for *what* the product must do. Code that contradicts this document is a defect in the code. Behavior that is not described here is out of scope until this document is amended. Any change to a numbered requirement (`FR-*`, `BR-*`, `NFR-*`) requires a version bump and a note in §13.

---

## 1. Summary

SplitBill is a web application that removes the awkward arithmetic from group dining. A user records a bill — who ate what, who paid, and the restaurant's tax and service charge — and the app computes exactly how much each person owes and to whom, then tracks whether those debts have been settled.

The product has two independent features:

1. **Split Bill** — the core feature: create a bill, split it, track settlements.
2. **Canteen Picker** — a discovery helper: filter a restaurant list by budget and cuisine, or pick one at random.

---

## 2. Problem & motivation

Splitting a restaurant bill in a group is error-prone for three reasons:

- **Shared items.** A pizza eaten by three people is not a three-way equal split of the whole bill; it is one-third of *that item*.
- **Tax and service.** Indonesian restaurants commonly add a service charge and PB1/tax. These must be distributed proportionally, not equally, or people who ordered less overpay.
- **Rounding.** Rupiah has no cents. Naive division produces fractions that either lose money or invent it, and the totals stop matching the receipt.

The result is usually one person doing mental math on a phone, a total that does not reconcile, and a lingering "I'll transfer you later" that nobody tracks.

**SplitBill's promise:** the sum of what everyone is asked to pay always equals the bill total, to the rupiah, and every debt is recorded and can be marked paid.

---

## 3. Goals and non-goals

### 3.1 Goals

| ID | Goal | Measure |
|---|---|---|
| G-1 | Compute a per-person split that reconciles exactly with the bill total | `sum(per_person) == grand_total` for every bill, always — **currently met in 83.5% of randomized bills; see D-11** |
| G-2 | Support both item-level and equal splitting | Both modes selectable per bill |
| G-3 | Distribute tax and service proportionally to each person's subtotal | Verified against a hand-computed receipt |
| G-4 | Persist bills so they can be reviewed and settled later | Bills survive app restart |
| G-5 | Let a group find a place to eat within budget | Filter by max price and cuisine; random pick |

### 3.2 Non-goals (explicitly out of scope for v1)

- Real authentication (passwords, OAuth, sessions with expiry). Identity is an email string.
- Real money movement, payment gateway integration, or bank/QRIS transfer.
- Multi-currency. All amounts are Indonesian rupiah, integer.
- Mobile native apps. Web only.
- Receipt OCR / photo scanning.
- Discounts. The schema has `discount_amount`, but no requirement in v1 applies it.
- Weighted portions. The schema has `item_shares.units`, but v1 always writes `1` and splits equally.
- Notifications, email, or push.

---

## 4. Personas

| Persona | Description | Primary need |
|---|---|---|
| **The Organizer** (primary) | Creates the bill, collects the money, chases people | Enter items fast, get a trustworthy number, see who still owes |
| **The Participant** (secondary) | Ate the food, owes money | Know exactly what they owe and to whom |
| **The Indecisive Group** | Cannot agree where to eat | Filter by budget/cuisine, or let the app choose |

v1 serves the Organizer directly. The Participant is represented only as a name in the bill; they do not log in.

---

## 5. Scope

### 5.1 In scope (v1)

- Email-keyed sign-in / registration
- Create a bill with participants, items, tax, service, payer
- Two split modes: per-item and equal
- Live preview of the split before saving
- Persist bill, participants, items, item shares, payment, settlements
- Bill history for the bill owner, with per-debt "Mark Paid"
- Restaurant list with budget/cuisine filter and random pick

### 5.2 Out of scope (v1)

See §3.2. Additionally: joining a bill by share code, editing a saved bill, deleting a bill, and multi-owner bills are **not** in v1.

---

## 6. Information architecture

```mermaid
graph TD
    L["Sign In<br/>name · email · phone"] -->|success| H["Home"]
    H -->|"Open SplitBill"| S["Split Bill"]
    H -->|"Browse Canteens"| C["Canteen Picker"]
    S --> T1["Tab: Create New Bill"]
    S --> T2["Tab: My Bills & Settlements"]
    S -->|"← Home"| H
    S -->|"Logout"| L
    H -->|"Logout"| L
```

**Navigation rules**

- Unauthenticated users see **only** Sign In. No navigation chrome.
- Authenticated users see Home and Split Bill. Navigation chrome is hidden; movement is via in-page buttons.
- Logout clears identity and returns to Sign In.

---

## 7. Functional requirements

Each requirement has an ID, a statement, and acceptance criteria. Status is tracked in §11.

### FR-1 · Identity

**FR-1.1** The system shall identify a user by email address. No password is required.

**FR-1.2** On submit, the system shall look up the email:
- If the email exists, the system shall update that user's `name` and `phone` and sign them in.
- If the email does not exist, the system shall create a user and sign them in.

**FR-1.3** The system shall reject submission when name, email, or phone is blank after trimming.

**FR-1.4** The system shall normalize email to lowercase and trim all three fields before use.

**FR-1.5** The system shall surface database failures to the user as an error message rather than crashing.

*Acceptance criteria*

- [ ] Submitting three blank fields shows a validation error and creates no user.
- [ ] Submitting a new email creates exactly one `users` row.
- [ ] Submitting an existing email updates `name`/`phone` and creates no new row.
- [ ] `Budi@Mail.com` and `budi@mail.com` resolve to the same user.
- [ ] With MySQL stopped, the page shows an error and does not raise an unhandled exception.

### FR-2 · Session & navigation

**FR-2.1** The system shall hold `logged_in` (boolean) and `user_info` (dict) in session state for the lifetime of the browser session.

**FR-2.2** The system shall show only the Sign In page while `logged_in` is false.

**FR-2.3** The system shall show Home and Split Bill while `logged_in` is true.

**FR-2.4** Logout shall clear `logged_in` and `user_info` and return the user to Sign In.

**FR-2.5** Any authenticated page reached without a session shall redirect to Sign In.

*Acceptance criteria*

- [ ] A fresh browser session lands on Sign In.
- [ ] After sign-in, Home renders with the user's name and email.
- [ ] Logout returns to Sign In and Home is no longer reachable without signing in again.
- [ ] Reloading the browser does not sign the user out.

### FR-3 · Bill creation

**FR-3.1** The user shall provide a bill title (event or restaurant name). A blank title shall block saving.

**FR-3.2** The user shall provide participants as a comma-separated list. The signed-in user shall always be the first participant.

**FR-3.3** The system shall de-duplicate participant names while preserving order.

**FR-3.4** The user shall add items, each with a name, a unit price, a quantity, and the set of participants who shared it.

**FR-3.5** An item shall be rejected unless it has a non-blank name, a price greater than zero, and at least one sharer.

**FR-3.6** Added items shall accumulate in a draft that survives reruns, and the user shall be able to clear the draft.

**FR-3.7** The user shall choose a split mode: **Bagi per Item** (default) or **Bagi Rata**.

**FR-3.8** The user shall provide a tax/PB1 percentage (default 10) and a service percentage (default 5), both non-negative.

**FR-3.9** The user shall select which participant paid the bill upfront.

**FR-3.10** The system shall display a live grand total and a per-person preview before saving.

**FR-3.11** Saving shall be blocked when the title is blank or the draft has no items.

**FR-3.12** On successful save, the system shall display the generated share code and clear the draft.

*Acceptance criteria*

- [ ] Adding "Nasi Goreng, 25000, qty 1, shared by all" appends one draft row.
- [ ] Adding an item with price 0 shows a warning and appends nothing.
- [ ] Entering `Andi, Siti, Andi` yields participants `[<me>, Andi, Siti]`.
- [ ] The preview total equals the saved bill total.
- [ ] Saving with no items shows an error and writes nothing to the database.
- [ ] A successful save shows a 6-character share code.

### FR-4 · Split computation

**FR-4.1** In **Bagi per Item** mode, each item's line total shall be divided equally among that item's sharers, then service and tax shall be added proportionally per person.

**FR-4.2** In **Bagi Rata** mode, the grand total (already including service and tax) shall be divided equally among all participants.

**FR-4.3** In both modes, the sum of all per-person amounts shall equal the bill-level grand total exactly, in whole rupiah, where the grand total is defined by BR-3a.

**FR-4.4** The system shall reject an item with no sharers with a clear message, not a crash.

**FR-4.5** The system shall reject an empty participant list with a clear message.

*Acceptance criteria*

- [ ] `bagi_rata(100000, [A,B,C])` → `{A: 33334, B: 33333, C: 33333}`, sum 100000.
- [ ] One item of 10000 shared by three people → sum of shares is exactly 10000.
- [ ] 100000 with 5% service and 10% tax for a single person → 115500.
- [ ] An item with an empty sharer list raises a `ValueError` naming the item.
- [ ] For 10 000 randomized bills, `sum(per_person) == bill_level_total` in **all** cases. *(Currently fails ~16.5% of the time — D-11.)*

### FR-5 · Persistence

**FR-5.1** Saving a bill shall atomically write: one `bills` row, one `participants` row per participant, one `bill_items` row per item, one `item_shares` row per (item, sharer), one `payments` row for the payer, and one `settlements` row per non-payer with a positive amount.

**FR-5.2** The bill owner shall be linked to their `participants` row via `user_id`; guests shall have `user_id` NULL.

**FR-5.3** The share code shall be unique across all bills. On collision, the system shall retry rather than fail.

**FR-5.4** A failure mid-save shall roll back the entire bill; no partial bill shall remain.

**FR-5.5** All SQL shall be parameterized. No user input shall be interpolated into SQL text.

*Acceptance criteria*

- [ ] Saving a 3-person, 2-item bill creates 1 bill, 3 participants, 2 items, N item_shares, 1 payment, 2 settlements.
- [ ] Forcing a duplicate share code results in a different code, not an error.
- [ ] Killing the connection mid-save leaves zero rows for that bill.
- [ ] A participant name containing `'` or `--` saves and reads back intact.

### FR-6 · Settlement tracking

**FR-6.1** The system shall record, for each non-payer with a positive amount, a settlement from that participant to the payer.

**FR-6.2** The payer shall not have a settlement row against themselves.

**FR-6.3** The user shall be able to mark an individual settlement as paid.

**FR-6.4** Marking paid shall set `is_paid` and `paid_at`.

**FR-6.5** When every settlement on a bill is paid, the bill status shall become `settled`; otherwise `open`.

*Acceptance criteria*

- [ ] A 3-person bill paid by A creates exactly 2 settlements, both to A.
- [ ] Marking one settlement paid leaves the bill `open` while another is unpaid.
- [ ] Marking the last unpaid settlement paid flips the bill to `settled`.
- [ ] `paid_at` is set on mark-paid and cleared on unmark.

### FR-7 · Bill history

**FR-7.1** The system shall list bills owned by the signed-in user, newest first.

**FR-7.2** Each bill shall show title, share code, status, and its settlements with debtor, creditor, amount, and paid state.

**FR-7.3** The user shall be able to mark an unpaid settlement paid from the history view.

**FR-7.4** A user with no bills shall see an empty-state message.

*Acceptance criteria*

- [ ] A user with two bills sees both, newest first.
- [ ] A user sees only their own bills.
- [ ] A bill with no settlements shows "no debts recorded".
- [ ] Marking paid from history updates the row without a manual refresh.

### FR-8 · Canteen picker

**FR-8.1** The system shall list restaurants with name, cuisine, and average price per person.

**FR-8.2** The user shall filter by maximum average price and by cuisine.

**FR-8.3** The cuisine filter options shall be derived from the data, not hardcoded.

**FR-8.4** The user shall be able to request one random restaurant matching the active filters.

**FR-8.5** When no restaurant matches, the system shall say so rather than error.

*Acceptance criteria*

- [ ] Filtering to max 40000 returns only restaurants at or below 40000.
- [ ] The cuisine dropdown lists each distinct cuisine once.
- [ ] Random pick always returns a restaurant satisfying the active filters.
- [ ] An impossible filter combination shows an empty-state message.

---

## 8. Business rules — money

All amounts are **whole rupiah**. No decimal amount may ever be saved or shown as a final number.

### 8.1 Terms used in this section

| Term | Meaning |
|---|---|
| **Line total** | Unit price × quantity for one item. Example: 5 000 × 2 = 10 000 |
| **Sharer** | A participant who ate part of an item |
| **Subtotal** | What one person owes for food only, before service and tax |
| **Service amount** | The bill-level service charge in rupiah |
| **Tax amount** | The bill-level tax (PB1) in rupiah |
| **Bill total** | Subtotal + service amount + tax amount, as printed on the receipt |
| **Share** | The final amount one person must pay |

### 8.2 BR-1 · Divide each item only among the people who ate it

For every item, split its line total equally among its sharers. Add up each person's portions across all items. That sum is their subtotal.

Example: a 60 000 pizza eaten by three people gives each of them 20 000. A 25 000 drink eaten by one person gives that person 25 000.

A person who shared nothing has a subtotal of 0.

### 8.3 BR-2 · Service first, then tax

Service is charged on the food subtotal. Tax is charged on the food subtotal **plus** the service. This matches how Indonesian restaurants usually bill.

For one person:

```
service = subtotal × service_percent / 100
tax     = (subtotal + service) × tax_percent / 100
share   = subtotal + service + tax
```

The bill-level `service_amount` and `tax_amount` stored in the database are the same calculation applied to the whole bill, and they must agree with the per-person result.

### 8.4 BR-3 · Rounding must never change the total

Rupiah has no cents, so every share must be a whole number. Rounding each person independently would make the shares add up to more or less than the receipt.

**The rule:** after rounding, the shares must still add up to exactly the bill total. This is the product's core guarantee.

### 8.5 BR-3a · The total must come from the receipt, not from the shares

The number we round towards must be the bill total calculated once from the receipt:

```
subtotal       = sum of all line totals
service_amount = round(subtotal × service_percent / 100)
tax_amount     = round((subtotal + service_amount) × tax_percent / 100)
bill_total     = subtotal + service_amount + tax_amount
```

This is the same number stored in the database and shown as the grand total.

**The current code does not do this.** `logic.bulatkan()` rounds towards the sum of the per-person decimals instead. Each person's decimal carries a small error, so the two numbers can differ by 1 rupiah.

Measured over 20 000 random bills:

| Result | Share of bills |
|---|---|
| Shares add up exactly to the bill total | 83.5% |
| Shares are 1 rupiah too low | 8.2% |
| Shares are 1 rupiah too high | 8.3% |

*Example of the failure:* one item of 31 249 shared by 5 of 6 people, service 5%, tax 10%. The receipt total is 36 092, but the shares add up to 36 093. See D-11.

### 8.6 BR-3b · How to round correctly

Round in three separate steps, and keep every step in whole rupiah. Never round a final decimal.

Use this helper, called **largest remainder**:

```
allocate(total, weights):
    for each person: exact = total × weight / sum_of_weights
    give each person the whole-number part of exact
    leftover = total - sum of what was given
    give 1 extra rupiah to the `leftover` people whose decimal part was largest
```

This always distributes exactly `total`, because the leftover is never more than the number of people.

Apply it three times, in this order:

1. **Food.** For each item, `allocate(line_total, equal weights for its sharers)`. Add the results per person to get each subtotal.
2. **Service.** `allocate(service_amount, subtotals)`.
3. **Tax.** `allocate(tax_amount, subtotals + service shares)`.

Then each person's share is their food + service + tax portion. Because every step distributes its own bill-level amount exactly, the shares always add up to the bill total.

This also fixes a second bug: the simple "give the leftover to the largest decimals" rule assumes the leftover is smaller than the number of people. When it is not, the loop runs out of people and silently under-allocates.

*Verification:* this three-step method reconciles **20 000 out of 20 000** random bills. The current single-step method reconciles 16 694 out of 20 000.

### 8.7 BR-4 · Equal split

For **Bagi Rata**, divide the bill total by the number of participants and round down. Then give 1 extra rupiah to the first participants in list order until the total is used up.

Example: 100 000 split three ways gives 33 334, 33 333, 33 333.

The leftover goes to the first people in the list. This is a different tie-break from BR-3b, and that is intentional: an equal split has no decimal parts to rank people by. `bagi_rata` is verified to preserve the total over 3 000 random bills.

### 8.8 BR-5 · Who owes whom

The payer is the person who paid the restaurant. For every other participant with a share greater than 0, record a debt from that person to the payer for the amount of their share.

The payer's own share is not a debt and gets no settlement row.

### 8.9 BR-6 · Worked example

Three people. A ate a 25 000 item alone. B and C shared a 10 000 item. Service 5%, tax 10%.

| Person | Food | Service | Tax | Share |
|---|---|---|---|---|
| A | 25 000 | 1 250 | 2 625 | 28 875 |
| B | 5 000 | 250 | 525 | 5 775 |
| C | 5 000 | 250 | 525 | 5 775 |
| **Total** | 35 000 | 1 750 | 3 675 | **40 425** |

If A paid, the debts are B → A 5 775 and C → A 5 775.

---

## 9. Data model

```mermaid
erDiagram
    users ||--o{ bills : owns
    users ||--o{ participants : "may be"
    bills ||--o{ participants : has
    bills ||--o{ bill_items : has
    bills ||--o{ payments : has
    bills ||--o{ settlements : has
    bill_items ||--o{ item_shares : "split into"
    participants ||--o{ item_shares : "shares"
    participants ||--o{ payments : pays
    participants ||--o{ settlements : "owes / is owed"
```

| Table | Purpose | Key columns |
|---|---|---|
| `users` | Registered accounts | `id`, `name`, `email` (unique), `phone` |
| `bills` | One dining event | `id`, `owner_id`, `title`, `share_code` (unique), `tax_amount`, `service_amount`, `discount_amount`, `status` |
| `participants` | Who is on the bill | `id`, `bill_id`, `user_id` (nullable), `display_name` |
| `bill_items` | Ordered items | `id`, `bill_id`, `name`, `price` (unit), `qty` |
| `item_shares` | Who bears which item | `item_id`, `participant_id`, `units` |
| `payments` | Who fronted the cash | `id`, `bill_id`, `paid_by`, `amount` |
| `settlements` | Debts between participants | `id`, `bill_id`, `from_id`, `to_id`, `amount`, `is_paid`, `paid_at` |
| `restaurants` | Canteen picker source | `id`, `name`, `cuisine`, `avg_price`, `address` |

**Constraints**

- `bills.status` ∈ {`open`, `settled`}.
- `item_shares` primary key is `(item_id, participant_id)`.
- `participants`, `bill_items`, `item_shares`, `payments`, `settlements` cascade on bill delete.
- `restaurants` is independent of the bill graph.

---

## 10. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | **Correctness.** `sum(per_person) == grand_total` for every bill, in whole rupiah. No exceptions. |
| NFR-2 | **Portability.** Database connection is configured entirely by environment variables (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_SSL`). No credentials in source. |
| NFR-3 | **Security.** All SQL parameterized. `.env` never committed. No password stored (v1 has no passwords). |
| NFR-4 | **Runtime.** Python **3.12 or newer** (the codebase uses PEP 701 f-strings). Streamlit 1.68+. MySQL 8 / MariaDB 10.4+. |
| NFR-5 | **Startup.** The app must start with `streamlit run splitbill_app.py` executed from inside `web_UI/`. |
| NFR-6 | **Resilience.** A database outage produces a user-visible error, never an unhandled traceback in the UI. |
| NFR-7 | **Resource safety.** Every opened database connection is closed on all paths, including reruns and exceptions. |
| NFR-8 | **Testability.** The calculation layer is pure and unit-tested independently of UI and database. |
| NFR-9 | **Reproducibility.** A fresh clone plus `requirements.txt` plus `python import_sql.py database` yields a working app. |

---

## 11. Traceability & implementation status

Status legend: ✅ implemented and verified · ⚠️ partial or defective · ❌ missing

| Req | Implementation | Status | Note |
|---|---|---|---|
| FR-1.1–1.5 | `data.login_or_register_user`, `views/loginPage.py` | ✅ | Email-keyed, no password, as specified |
| FR-2.1–2.5 | `splitbill_app.py`, `views/homePage.py` | ⚠️ | Works; `loginPage.py` re-initializes state under a misspelled key `"logged in"` |
| FR-3.1–3.12 | `views/splitbillPage.py` | ⚠️ | Works; draft/participant desync can crash (see D-1) |
| FR-4.1–4.5 | `splitbill logic/logic.py` | ⚠️ | Math correct; unknown sharer raises `KeyError` instead of `ValueError` (D-2) |
| FR-5.1–5.5 | `views/splitbillPage.py::save_full_bill` | ⚠️ | Bypasses `data.py`; no share-code retry (D-3) |
| FR-6.1–6.5 | `data.save_settlements`, `data.mark_settlement_paid` | ✅ | Status flip verified |
| FR-7.1–7.4 | `views/splitbillPage.py` history tab | ⚠️ | Connection leaks on rerun (D-4) |
| FR-8.1–8.5 | `data.list_restaurants`, `data.random_restaurant` | ❌ | Data layer exists; **no page**; `restaurants` table absent from live DB |
| BR-1–BR-6 | `logic.py` | ⚠️ | BR-1, BR-2, BR-4, BR-5, BR-6 correct; **BR-3a and BR-3b violated** (D-11) |
| NFR-1 | `logic.bulatkan`, `logic.bagi_rata` | ⚠️ | `bagi_rata` total-preserving (0/3000 failures); `bagi_per_item` off by ±1 in ~16.5% of randomized bills (D-11) |
| NFR-2 | `data.get_conn` | ✅ | Env-var driven, optional SSL |
| NFR-3 | `data._query`, `data._execute` | ✅ | Parameterized throughout |
| NFR-4 | — | ⚠️ | No `requirements.txt`; 3.12+ requirement undocumented |
| NFR-5 | `splitbill_app.py::load_css` | ⚠️ | Relative `style.css` path breaks when launched from repo root |
| NFR-6 | `loginPage.py` | ⚠️ | Catches `pymysql.MySQLError` only |
| NFR-7 | `splitbillPage.py` history tab | ❌ | `st.rerun()` inside cursor block skips `close()` |
| NFR-8 | `splitbill logic/test_logic.py` | ✅ | Pure functions, no DB/UI imports |
| NFR-9 | — | ❌ | No `requirements.txt`, no run instructions in README |

---

## 12. Known defects

| ID | Severity | Defect | Requirement violated |
|---|---|---|---|
| D-11 | **Critical** | `bagi_per_item` rounds to the sum of per-person floats instead of the bill-level total, so the split can be ±1 rupiah off the receipt (~16.5% of randomized bills) | FR-4.3, BR-3a, BR-3b, NFR-1 |
| D-1 | High | Removing a participant after adding an item leaves stale names in the draft; computing then raises `KeyError` | FR-3.4, FR-4.4 |
| D-2 | Medium | An item naming a non-participant raises `KeyError` instead of a clear `ValueError` | FR-4.4 |
| D-3 | Medium | `save_full_bill` re-implements the data layer and has no share-code collision retry | FR-5.3 |
| D-4 | Medium | History tab leaks a DB connection when `st.rerun()` fires inside the cursor block | NFR-7 |
| D-5 | Medium | `web_UI/.streamlit/config.toml` is invalid TOML (unescaped Windows paths, duplicate `[server]`, `[[theme.fontFace]]` instead of `[[theme.fontFaces]]`); the theme silently never loads | NFR-5 |
| D-6 | Medium | "Browse Canteens" navigates to a page that is not registered → `StreamlitPageNotFoundError` | FR-8 |
| D-7 | Low | `main.py` imports `logic` from `database`, which does not exist | NFR-9 |
| D-8 | Low | `loginPage.py` uses PEP 701 f-strings; fails to compile on Python 3.11 | NFR-4 |
| D-9 | Low | `restaurants` table missing from the live database | FR-8.1 |
| D-10 | Low | `__pycache__/*.pyc` and `desktop.ini` are tracked in git | NFR-9 |

---

## 13. Roadmap

### v1.0 — Make the documented behavior true

1. **Fix the reconciliation defect (D-11).** Replace the single-stage float rounding in `bagi_per_item` with the staged largest-remainder allocation of BR-3b, targeting the bill-level total of BR-3a. Add a property test asserting `sum(per_person) == bill_level_total` over randomized bills.
2. Fix `config.toml` so the theme loads (D-5).
3. Register or remove the canteen page; make "Browse Canteens" reachable (D-6).
4. Add `requirements.txt` and real run instructions (NFR-4, NFR-9).
5. Validate draft items against the current participant list before computing (D-1, D-2).
6. Route `save_full_bill` through `data.py` to inherit retry and transactions (D-3).
7. Close connections on all paths in the history tab (D-4).
8. Import `restaurants.sql` into the live database (D-9).
9. Untrack build artifacts; extend `.gitignore` (D-10).

### v1.1 — Close the sharing gap

- Join a bill by share code (the `share_code` column exists but is unused).
- Participant view: a guest opens a code and sees only their own share.

### v1.2 — Editing and lifecycle

- Edit a saved bill and recompute settlements.
- Delete a bill.
- Apply `discount_amount` in the calculation.

### Backlog (unscheduled)

- Weighted portions via `item_shares.units`.
- Real authentication.
- Export to image/PDF for sharing.

---

## 14. Glossary

| Term | Meaning |
|---|---|
| **Bill** | One dining event being split |
| **Participant** | A person on a bill; may or may not have an account |
| **Payer** | The participant who paid the restaurant upfront |
| **Settlement** | A debt from one participant to the payer |
| **Share code** | 6-character uppercase alphanumeric bill identifier |
| **Bagi per Item** | Split mode where each item is divided among its sharers |
| **Bagi Rata** | Split mode where the grand total is divided equally |
| **PB1** | Indonesian restaurant tax, entered as a percentage |
| **Service charge** | Restaurant service fee, entered as a percentage |
| **Grand total** | Bill total including service and tax |

---

## 15. Open questions

| # | Question | Blocks |
|---|---|---|
| Q-1 | Should a guest be able to open a bill by share code without an account? | v1.1 scope |
| Q-2 | Should the payer's own share be excluded from settlements, or should the payer also "pay themselves"? | FR-6.1 (current: excluded) |
| Q-3 | Should equal-split remainder go to the first participants or be randomized? | BR-4 (current: first) |
| Q-4 | Is `discount_amount` intended to be a percentage or an absolute rupiah value? | v1.2 |
| Q-5 | Should the canteen picker be a separate page or a section of Home? | FR-8 |
| Q-6 | When the bill-level total and the per-person sum disagree by 1 rupiah, should the extra rupiah go to the payer, the largest share, or the first participant? | D-11 fix |
