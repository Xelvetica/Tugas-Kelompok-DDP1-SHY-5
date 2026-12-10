# PRD — SplitBill

**Product Requirements Document · Source of Truth**

| Field | Value |
|---|---|
| Product | SplitBill (aplikasi patungan / bill splitting) |
| Repository | `Xelvetica/Tugas-Kelompok-DDP1-SHY-5` |
| Course | Dasar-Dasar Pemrograman 1 (DDP1) — Kelompok SHY-5 |
| Document version | 1.1 |
| Status | Living document — authoritative for scope and behavior |
| Last updated | 2026-12-10 |
| Owner | Kelompok SHY-5 |

> **Change control.** This document is the single source of truth for *what* the product must do. Code that contradicts this document is a defect in the code. Behavior that is not described here is out of scope until this document is amended. Any change to a numbered requirement (`FR-*`, `BR-*`, `NFR-*`) requires a version bump and a note in §16.

---

## 1. Summary

SplitBill is a web application that removes the awkward arithmetic from group dining. A user records a bill — who ate what, who paid, and the restaurant's tax and service charge — and the app computes exactly how much each person owes and to whom, then tracks whether those debts have been settled.

The product has three shipped features:

1. **Split Bill** — the core feature: create a bill, split it, and record who owes whom.
2. **Settlements** — the tracker: open any bill you own or joined and mark transfers paid.
3. **Referral** — sharing: hand a bill's share code to a friend so they can join its tracking.

A fourth feature, **Canteen Picker** (restaurant discovery by budget and cuisine), was designed and its data layer still exists, but no page ships. It is deferred (§3.2, §13).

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
| G-1 | Compute a per-person split that reconciles exactly with the bill total | `sum(per_person) == grand_total` for every bill, always — **currently met in 84.1% of randomized bills; see D-11** |
| G-2 | Support both item-level and equal splitting | Both modes selectable per bill |
| G-3 | Distribute tax and service proportionally to each person's subtotal | Verified against a hand-computed receipt |
| G-4 | Persist bills so they can be reviewed and settled later | Bills survive app restart |
| G-5 | Let a friend join a bill by its share code and see it in their own list | Join by code creates a participant row; the bill appears under Referral |
| G-6 | *(deferred)* Let a group find a place to eat within budget | No page in v1.1; data layer only |

### 3.2 Non-goals (explicitly out of scope for v1.1)

- Real authentication (passwords, OAuth, sessions with expiry). Identity is an email string.
- Real money movement, payment gateway integration, or bank/QRIS transfer.
- Multi-currency. All amounts are Indonesian rupiah, integer.
- Mobile native apps. Web only.
- Receipt OCR / photo scanning.
- Discounts. The schema has `discount_amount`, but no requirement in v1.1 applies it.
- Weighted portions. The schema has `item_shares.units`, but v1.1 always writes `1` and splits equally.
- Notifications, email, or push.
- Canteen Picker UI. The `restaurants` table and `data.list_restaurants` / `data.list_cuisines` / `data.random_restaurant` remain in the codebase, but no page ships in v1.1.

---

## 4. Personas

| Persona | Description | Primary need |
|---|---|---|
| **The Organizer** (primary) | Creates the bill, collects the money, chases people | Enter items fast, get a trustworthy number, see who still owes |
| **The Participant** (secondary) | Ate the food, owes money | Know exactly what they owe and to whom |
| **The Indecisive Group** *(deferred)* | Cannot agree where to eat | Filter by budget/cuisine, or let the app choose — no page in v1.1 |

v1.1 serves the Organizer directly. A Participant can now sign in and join a bill by its share code, but only as a tracker: joining adds them to the participant list without recomputing their share (D-22).

---

## 5. Scope

### 5.1 In scope (v1.1)

- Email-keyed sign-in / registration
- Create a bill with participants, items, tax, service, payer
- Two split modes: per-item and equal
- Live preview of the split before saving
- Persist bill, participants, items, item shares, payment, settlements
- Bill ledger for the bill owner, with per-debt "Mark Paid"
- Settlements tracker for every bill the user owns **or joined**
- Join a bill by share code; share codes are listed on the Referral page

### 5.2 Out of scope (v1.1)

See §3.2. Additionally: editing a saved bill, deleting a bill, multi-owner bills, and the Canteen Picker page are **not** in v1.1.

---

## 6. Information architecture

```mermaid
graph TD
    L["Sign In<br/>name · email · phone"] -->|success| B["Bills<br/>(ledger + balance)"]
    B -->|"Split New Bill"| R["Record Bill"]
    B -->|"select a bill"| S["Settlements"]
    B -->|"burger menu"| F["Referral"]
    R -->|"burger menu"| B
    R -->|"burger menu"| S
    R -->|"burger menu"| F
    S -->|"burger menu"| B
    S -->|"burger menu"| R
    S -->|"burger menu"| F
    F -->|"join by code"| S
    F -->|"burger menu"| B
    B -->|"Logout"| L
    R -->|"Logout"| L
    S -->|"Logout"| L
    F -->|"Logout"| L
```

**Navigation rules**

- Unauthenticated users see **only** Sign In. No navigation chrome.
- Authenticated users see four pages: **Bills**, **Record Bill**, **Settlements**, **Referral**. Streamlit's own sidebar navigation is hidden (`position="hidden"`); movement is via the burger menu in the app header, in-page buttons, and ledger-row links.
- The burger menu marks the current page and offers Logout.
- Logout clears identity and returns to Sign In.
- A ledger row links to `?bill=<id>`; `homePage.py` consumes that query parameter, stores it in `settlement_bill_id`, and switches to Settlements.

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

**FR-2.3** The system shall show Bills, Record Bill, Settlements, and Referral while `logged_in` is true.

**FR-2.4** Logout shall clear `logged_in` and `user_info` and return the user to Sign In.

**FR-2.5** Any authenticated page reached without a session shall redirect to Sign In.

**FR-2.6** The burger menu shall mark the current page and shall be the only navigation chrome.

*Acceptance criteria*

- [ ] A fresh browser session lands on Sign In.
- [ ] After sign-in, Bills renders with the user's name and email.
- [ ] Logout returns to Sign In and Bills is no longer reachable without signing in again.
- [ ] Reloading the browser does not sign the user out.
- [ ] The burger menu lists all four pages and highlights the active one.

### FR-3 · Bill creation

**FR-3.1** The user shall provide a bill title (event or restaurant name). A blank title shall block saving.

**FR-3.2** The user shall add participants one at a time by name. The signed-in user shall always be the first participant and cannot be removed.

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

**FR-3.13** Removing a participant shall also remove them from every item's sharer list, and shall drop any item left with no sharers.

*Acceptance criteria*

- [ ] Adding "Nasi Goreng, 25000, qty 1, shared by all" appends one draft row.
- [ ] Adding an item with price 0 shows a warning and appends nothing.
- [ ] Adding `Andi`, then `Siti`, then `Andi` again yields participants `[<me>, Andi, Siti]`.
- [ ] The preview total equals the saved bill total.
- [ ] Saving with no items shows an error and writes nothing to the database.
- [ ] A successful save shows a 6-character share code.
- [ ] Removing a participant who shared an item leaves no stale name in the draft.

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
- [ ] For 10 000 randomized bills, `sum(per_person) == bill_level_total` in **all** cases. *(Currently fails ~15.9% of the time — D-11.)*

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

### FR-7 · Bill ledger

**FR-7.1** The system shall list bills owned by the signed-in user, newest first.

**FR-7.2** Each ledger row shall show title, date, payer, participant count, status, and grand total.

**FR-7.3** The ledger shall offer filters (All / Unsettled / Settled) with counts, and a search over title, share code, and payer.

**FR-7.4** A user with no bills shall see an empty-state message.

**FR-7.5** Selecting a ledger row shall open that bill in Settlements.

*Acceptance criteria*

- [ ] A user with two bills sees both, newest first.
- [ ] A user sees only their own bills in the ledger.
- [ ] The filter counts match the number of rows each filter shows.
- [ ] Searching a share code narrows the ledger to that bill.
- [ ] Clicking a row opens Settlements on that bill.

### FR-8 · Canteen picker *(deferred — not in v1.1)*

The data layer exists (`data.list_restaurants`, `data.list_cuisines`, `data.random_restaurant`, `database/restaurants.sql`), but no page is registered and the `restaurants` table is absent from the live database. These requirements are retained for the deferred feature and are **not** part of v1.1 acceptance.

**FR-8.1** The system shall list restaurants with name, cuisine, and average price per person.

**FR-8.2** The user shall filter by maximum average price and by cuisine.

**FR-8.3** The cuisine filter options shall be derived from the data, not hardcoded.

**FR-8.4** The user shall be able to request one random restaurant matching the active filters.

**FR-8.5** When no restaurant matches, the system shall say so rather than error.

*Acceptance criteria (for the deferred feature)*

- [ ] Filtering to max 40000 returns only restaurants at or below 40000.
- [ ] The cuisine dropdown lists each distinct cuisine once.
- [ ] Random pick always returns a restaurant satisfying the active filters.
- [ ] An impossible filter combination shows an empty-state message.

### FR-9 · Settlements tracker

**FR-9.1** The system shall let the user pick any bill they own **or** have joined, newest first.

**FR-9.2** The tracker shall show the bill's title, share code, status, payer, grand total, and how many transfers are pending.

**FR-9.3** The tracker shall list each settlement with debtor, creditor, amount, and paid state.

**FR-9.4** The user shall filter transfers by All / Pending / Paid, with counts.

**FR-9.5** The user shall mark an individual transfer paid or unpaid, and shall be able to mark all pending transfers paid at once.

**FR-9.6** Arriving from a ledger row or a successful join shall preselect that bill.

*Acceptance criteria*

- [ ] A user who joined a bill by code sees it in the bill picker.
- [ ] Marking a transfer paid updates the row and the pending count without a manual refresh.
- [ ] "Mark all paid" flips the bill to `settled`.
- [ ] Opening a bill from the ledger preselects it in the picker.

### FR-10 · Referral (share by code)

**FR-10.1** The system shall list the user's own bills with their share codes so they can be handed out.

**FR-10.2** The system shall show, per shared bill, how many friends have joined.

**FR-10.3** The user shall redeem a code to join another user's bill. Codes shall be normalized (trimmed, uppercased, spaces removed) before lookup.

**FR-10.4** Redeeming a code the user already used shall not create a duplicate participant row.

**FR-10.5** Redeeming an unknown code shall show an error, not a crash.

**FR-10.6** A successful join shall open that bill in Settlements.

**FR-10.7** The system shall list bills the user joined from someone else's code, with the owner's name.

*Acceptance criteria*

- [ ] A bill's share code appears on the Referral page.
- [ ] Entering `a1b2c3` joins the bill whose code is `A1B2C3`.
- [ ] Entering the same code twice leaves exactly one participant row for that user.
- [ ] Entering `ZZZZZZ` shows an error and writes nothing.
- [ ] A joined bill appears under "Bills you joined" and in the Settlements picker.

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

Measured over 20 000 random bills (seed 7, 1–6 people, 1–5 items, tax ∈ {0,5,10,11}%, service ∈ {0,5,10}%):

| Result | Share of bills |
|---|---|
| Shares add up exactly to the bill total | 84.1% |
| Shares are 1 rupiah too low | 8.05% |
| Shares are 1 rupiah too high | 7.81% |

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

The leftover in each step is always smaller than the number of people, because it is the sum of the fractional parts and each fractional part is below 1. The loop therefore always has enough people to give the extra rupiah to.

*Verification:* this three-step method reconciles **20 000 out of 20 000** random bills. The current single-step method reconciles 16 828 out of 20 000.

### 8.7 BR-4 · Equal split

For **Bagi Rata**, divide the bill total by the number of participants and round down. Then give 1 extra rupiah to the first participants in list order until the total is used up.

Example: 100 000 split three ways gives 33 334, 33 333, 33 333.

The leftover goes to the first people in the list. This is a different tie-break from BR-3b, and that is intentional: an equal split has no decimal parts to rank people by. `bagi_rata` is verified to preserve the total over 5 000 random bills.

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
| `restaurants` | Canteen picker source *(deferred; not in live DB)* | `id`, `name`, `cuisine`, `avg_price`, `address` |
| `referral_codes` | Per-user referral code *(live DB only; no code reads it)* | `user_id` (PK), `code` (unique), `created_at` |
| `referrals` | Referral ledger *(live DB only; no code reads it)* | `id`, `referrer_id`, `referred_name`, `referred_email`, `bill_id`, `reward_amount`, `is_paid`, `paid_at`, `created_at` |

**Constraints**

- `bills.status` ∈ {`open`, `settled`}.
- `item_shares` primary key is `(item_id, participant_id)`.
- `participants`, `bill_items`, `item_shares`, `payments`, `settlements` cascade on bill delete.
- `restaurants` is independent of the bill graph.
- `referral_codes` and `referrals` exist in the live database but are **not** in `database/schema_mysql.sql`, so a fresh import does not create them. The shipped Referral feature uses `bills.share_code` and `participants`, not these tables (D-23).

---

## 10. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | **Correctness.** `sum(per_person) == grand_total` for every bill, in whole rupiah. No exceptions. |
| NFR-2 | **Portability.** Database connection is configured entirely by environment variables (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_SSL`). No credentials in source. |
| NFR-3 | **Security.** All SQL parameterized. `.env` never committed. No password stored (v1.1 has no passwords). |
| NFR-4 | **Runtime.** Python **3.11 or newer** (Streamlit 1.68 requires ≥3.11; the codebase parses under 3.10 syntax). Streamlit 1.68, PyMySQL 1.2.4, python-dotenv 1.2.3, certifi 2026.11.20. MySQL 8 / MariaDB 10.4+. |
| NFR-5 | **Startup.** The app must start with `streamlit run splitbill_app.py` executed from inside `web_UI/`. |
| NFR-6 | **Resilience.** A database outage produces a user-visible error, never an unhandled traceback in the UI. |
| NFR-7 | **Resource safety.** Every opened database connection is closed on all paths, including reruns and exceptions. |
| NFR-8 | **Testability.** The calculation layer is pure and unit-tested independently of UI and database. |
| NFR-9 | **Reproducibility.** A fresh clone plus `web_UI/requirements.txt` plus `python import_sql.py database` yields a working app. |
| NFR-10 | **Unique widget keys.** Every Streamlit element key is unique within a page run; duplicate keys raise `StreamlitDuplicateElementKey` and blank the page. |

---

## 11. Traceability & implementation status

Status legend: ✅ implemented and verified · ⚠️ partial or defective · ❌ missing

| Req | Implementation | Status | Note |
|---|---|---|---|
| FR-1.1–1.5 | `data.login_or_register_user`, `views/loginPage.py` | ✅ | Email-keyed, no password, as specified |
| FR-2.1–2.6 | `splitbill_app.py`, `ui.page_header`, `ui.require_login` | ✅ | Four pages registered; burger menu marks the active page |
| FR-3.1–3.13 | `views/splitbillPage.py` | ✅ | Add/remove participant keeps item sharers in step (D-1 fixed) |
| FR-4.1–4.5 | `splitbill logic/logic.py` | ⚠️ | Math correct; unknown sharer raises `KeyError` instead of `ValueError` (D-2) |
| FR-5.1–5.5 | `services.save_full_bill` | ✅ | One transaction, share-code retry, parameterized |
| FR-6.1–6.5 | `services.save_full_bill`, `data.mark_settlement_paid` | ✅ | Status flip verified |
| FR-7.1–7.5 | `views/homePage.py`, `ui.bill_row` | ✅ | Filters, search, ledger rows link to Settlements |
| FR-8.1–8.5 | `data.list_restaurants`, `data.random_restaurant` | ❌ | Deferred: no page, `restaurants` table absent from live DB |
| FR-9.1–9.6 | `views/settlementsPage.py`, `services.list_bills_for_user` | ⚠️ | Works; preselecting a bill from the ledger is unreliable (D-21) |
| FR-10.1–10.7 | `views/referralPage.py`, `services.join_bill_by_code` | ❌ | Page raises `StreamlitDuplicateElementKey` when the user has both shared and joined bills (D-20) |
| BR-1–BR-6 | `logic.py` | ⚠️ | BR-1, BR-2, BR-4, BR-5, BR-6 correct; **BR-3a and BR-3b violated** (D-11) |
| NFR-1 | `logic.bulatkan`, `logic.bagi_rata` | ⚠️ | `bagi_rata` total-preserving (0/5000 failures); `bagi_per_item` off by ±1 in ~15.9% of randomized bills (D-11) |
| NFR-2 | `data.get_conn` | ✅ | Env-var driven, optional SSL |
| NFR-3 | `data._query`, `data._execute` | ✅ | Parameterized throughout |
| NFR-4 | `web_UI/requirements.txt` | ✅ | Pins Streamlit 1.68.0, PyMySQL 1.2.4, python-dotenv 1.2.3, certifi 2026.11.20 |
| NFR-5 | `splitbill_app.py::load_css` | ✅ | CSS path is absolute (`WEB_DIR`); `config.toml` parses as valid TOML |
| NFR-6 | `loginPage.py`, `homePage.py`, `settlementsPage.py`, `referralPage.py` | ✅ | Broad `except Exception` with a user-facing message |
| NFR-7 | `data._query`, `data._execute`, `services.save_full_bill` | ✅ | `try/finally` closes every connection |
| NFR-8 | `splitbill logic/test_logic.py` | ✅ | Pure functions, no DB/UI imports; 6 tests pass |
| NFR-9 | `web_UI/requirements.txt`, `import_sql.py` | ⚠️ | Requirements exist; `README.md` still has no run instructions (D-24) |
| NFR-10 | `views/referralPage.py` | ❌ | `referral-ledger` key reused for two containers (D-20) |

---

## 12. Known defects

| ID | Severity | Defect | Requirement violated |
|---|---|---|---|
| D-11 | **Critical** | `bagi_per_item` rounds to the sum of per-person floats instead of the bill-level total, so the split can be ±1 rupiah off the receipt (~15.9% of randomized bills) | FR-4.3, BR-3a, BR-3b, NFR-1 |
| D-20 | **Critical** | `referralPage.py` reuses the container key `referral-ledger` for both the "bills to share" and "bills you joined" lists. A user with both raises `StreamlitDuplicateElementKey` and the page renders blank | FR-10.1, FR-10.7, NFR-10 |
| D-21 | High | `settlementsPage.py` passes `index=` to a `selectbox` that also has a `key`. Once the picker has a stored value in the session, `index` is ignored, so a bill opened from the ledger or after joining lands on the previously selected bill | FR-9.6 |
| D-22 | High | Joining a bill by code adds a participant row but never recomputes that participant's share or settlement. The joiner appears in the participant count with no debt, and the bill's totals no longer describe who owes what | FR-10.3, BR-5 |
| D-2 | Medium | An item naming a non-participant raises `KeyError` instead of a clear `ValueError` | FR-4.4 |
| D-23 | Medium | `referral_codes` and `referrals` exist in the live database but not in `database/schema_mysql.sql`, and no code reads them. A fresh import silently lacks them | NFR-9 |
| D-24 | Medium | `README.md` contains only the repository title; no install, run, or database-setup instructions | NFR-9 |
| D-25 | Medium | ~~`web_UI/views/canteenlistPage.py` is tracked as an empty file~~ — **resolved**: the empty placeholder was removed; the Canteen Picker page is still unimplemented (FR-8) | FR-8 |
| D-7 | Low | ~~`main.py` imports `logic` from `database`~~ — **resolved**: the broken `main.py` stub was removed; the entry point is `web_UI/splitbill_app.py` | NFR-9 |
| D-10 | Low | ~~`__pycache__/*.pyc` and `desktop.ini` are tracked in git~~ — **resolved**: untracked and deleted; `.gitignore` now covers build artifacts and OS/editor noise | NFR-9 |
| D-26 | Low | `services.find_bill_by_code` and `services.get_bill_participants` are unused; `data.create_bill`, `data.add_item`, `data.set_item_shares`, `data.save_settlements`, `data.list_history`, `data.list_restaurants`, and `ui.section_note` are dead code | — |
| D-27 | Low | `data.py` opens with a `login_or_register_user` definition above its imports, and its docstring ends with the stray line `UPDATE: ada referral code yash` | — |

---

## 13. Roadmap

### v1.1 — Make the documented behavior true

1. **Fix the reconciliation defect (D-11).** Replace the single-stage float rounding in `bagi_per_item` with the staged largest-remainder allocation of BR-3b, targeting the bill-level total of BR-3a. Add a property test asserting `sum(per_person) == bill_level_total` over randomized bills.
2. **Fix the Referral page crash (D-20).** Give the two ledgers distinct container keys.
3. **Fix bill preselection (D-21).** Set the selectbox's session-state key instead of relying on `index=`.
4. **Recompute on join (D-22).** When a friend joins by code, either recompute the split and settlements or state plainly that joining is tracking-only and does not change anyone's share.
5. Validate draft items against the current participant list before computing (D-2).
6. Add `referral_codes` / `referrals` to `database/schema_mysql.sql`, or drop them (D-23).
7. Write real run instructions in `README.md` (D-24).
8. Remove or implement `web_UI/views/canteenlistPage.py` (D-25).
9. Delete dead code and tidy `data.py` (D-26, D-27).
10. Untrack build artifacts; extend `.gitignore` (D-10).

### v1.2 — Canteen Picker

- Ship the restaurant page: budget/cuisine filter and random pick (FR-8).
- Import `restaurants.sql` into the live database.

### v1.3 — Editing and lifecycle

- Edit a saved bill and recompute settlements.
- Delete a bill.
- Apply `discount_amount` in the calculation.

### Backlog (unscheduled)

- Weighted portions via `item_shares.units`.
- Real authentication.
- Export to image/PDF for sharing.
- Referral rewards using the existing `referrals` table.

---

## 14. Glossary

| Term | Meaning |
|---|---|
| **Bill** | One dining event being split |
| **Participant** | A person on a bill; may or may not have an account |
| **Payer** | The participant who paid the restaurant upfront |
| **Settlement** | A debt from one participant to the payer |
| **Share code** | 6-character uppercase alphanumeric bill identifier, also used to join a bill |
| **Bagi per Item** | Split mode where each item is divided among its sharers |
| **Bagi Rata** | Split mode where the grand total is divided equally |
| **PB1** | Indonesian restaurant tax, entered as a percentage |
| **Service charge** | Restaurant service fee, entered as a percentage |
| **Grand total** | Bill total including service and tax |
| **Ledger** | The Bills page list of the user's own bills |
| **Join** | Redeeming a share code to become a participant on someone else's bill |

---

## 15. Open questions

| # | Question | Blocks |
|---|---|---|
| Q-1 | Should a guest be able to open a bill by share code without an account? | v1.2 scope (current: an account is required) |
| Q-2 | Should the payer's own share be excluded from settlements, or should the payer also "pay themselves"? | FR-6.1 (current: excluded) |
| Q-3 | Should equal-split remainder go to the first participants or be randomized? | BR-4 (current: first) |
| Q-4 | Is `discount_amount` intended to be a percentage or an absolute rupiah value? | v1.3 |
| Q-5 | Should the canteen picker be a separate page or a section of Bills? | FR-8 |
| Q-6 | When the bill-level total and the per-person sum disagree by 1 rupiah, should the extra rupiah go to the payer, the largest share, or the first participant? | D-11 fix |
| Q-7 | When a friend joins by code, should their share be recomputed (changing everyone's debt) or should joining stay tracking-only? | D-22 |
| Q-8 | Are `referral_codes` / `referrals` part of the product, or leftovers to delete? | D-23 |

---

## 16. Change log

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-06 | Initial PRD: Split Bill + Canteen Picker, two-page navigation. |
| 1.1 | 2026-12-10 | Re-baselined against the shipped app. Navigation is now Bills / Record Bill / Settlements / Referral. Added FR-9 (Settlements tracker) and FR-10 (Referral join-by-code); deferred FR-8 (Canteen Picker). Corrected FR-3.2 (participants are added one at a time, not comma-separated) and FR-7 (ledger, not history tab). Re-measured D-11 at 15.9% over 20 000 bills and confirmed the staged fix reconciles 20 000/20 000. Removed stale defects D-1, D-3, D-4, D-5, D-6, D-8, D-9; added D-20–D-27. Corrected NFR-4 to Python 3.11+ and NFR-9 to `web_UI/requirements.txt`. |
