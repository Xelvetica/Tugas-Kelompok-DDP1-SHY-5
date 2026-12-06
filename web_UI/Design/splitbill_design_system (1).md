---
name: "SplitBill - Tropical Olive & Ocean Teal"
description: "A crisp, calm light-mode utility design system aligning deep ocean teal, bright aqua, olive green, citron accents, and forest olive ink with red warning and error states."
---

## Overview

SplitBill is a focused, calm utility for groups eating together at restaurants in Indonesia. In light mode, the visual language pairs a whisper-soft botanical surface with a subtle aqua-teal dot-grid, crisp white elevated cards framed by deep ocean teal borders, and deep forest-olive typography, while keeping warning and error states in crisp red.

## Colors

The palette is aligned to the five-swatch reference combination: deep ocean teal (`#1B4E58`), bright aqua (`#54C8CC`), olive green (`#75A00E`), soft citron (`#DCD964`), and deep forest olive (`#213702`). Contrast-safe derivations ensure all text and badges clear WCAG AA on light surfaces, while `warning` and `error` remain in red.

- **Primary (`#1B4E58`):** Deep ocean teal for the brand wordmark, active tab indicators, key Rupiah totals, and primary borders, accented by bright aqua (`#54C8CC`).
- **Secondary & Ink (`#213702`):** Deep forest olive for high-contrast body text and structural labels, paired with olive-tinted secondary text (`#3D5524`).
- **Success (`#4A6B06`):** Olive-derived green for settled and paid states.
- **Warning (`#BE123C`) & Error (`#B91C1C`):** Kept in crisp red for unpaid and error states.

```yaml
colors:
  primary: "#1B4E58"
  on-primary: "#FFFFFF"
  primary-bright: "#54C8CC"
  primary-soft: "#D7F4F5"
  secondary: "#213702"
  on-secondary: "#FFFFFF"
  accent: "#75A00E"
  citron: "#DCD964"
  surface: "#F6F9EF"
  on-surface: "#213702"
  surface-container-low: "#EDF4E3"
  surface-container: "#FFFFFF"
  surface-container-high: "#E2ECCF"
  on-surface-variant: "#3D5524"
  outline: "#1B4E58"
  outline-variant: "#C2D9D6"
  success: "#3F5D04"
  on-success: "#FFFFFF"
  warning: "#BE123C"
  on-warning: "#FFFFFF"
  error: "#B91C1C"
  on-error: "#FFFFFF"
```

## Typography

**Plus Jakarta Sans** provides a geometric, slightly playful display character for the 44px `SplitBill` wordmark and semibold headings. **Instrument Sans** handles functional body copy, table rows, and small teal input labels with clean open apertures. **Source Code Pro** is available for monospace metadata where needed, while all Rupiah amounts use `tabular-nums` so columns of figures align vertically.

```yaml
typography:
  display-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 44px
    fontWeight: 800
    lineHeight: 48px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 32px
    fontWeight: 800
    lineHeight: 36px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 28px
    fontWeight: 600
    lineHeight: 34px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.15px
  title-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Instrument Sans"
    fontSize: 16px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Instrument Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 18px
    letterSpacing: 0.1px
  label-md:
    fontFamily: "Instrument Sans"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.2px
  label-sm:
    fontFamily: "Instrument Sans"
    fontSize: 11px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.3px
  mono-md:
    fontFamily: "Source Code Pro"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
```

## Layout & Spacing

The layout uses a centered **Fixed-Max-Width Grid** (max 1200px) on desktop (`1280px+`) and collapses cleanly down to tablet (`768px`) and smaller widths. Cards use generous `24px` (`gutter-lg`) to `28px` internal padding, while page sections breathe with `24px`–`32px` gaps on an 8px base scale (with a 4px half-step for tight icon-to-label alignment).

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 48px
  page-margin: 24px
```

## Elevation & Depth

Depth is expressed through subtle surface stepping (`#F3FAF8` canvas to `#FFFFFF` card panels) combined with a crisp `1.5px` deep teal border (`#0F766E` at full or muted opacity) and a soft teal ambient shadow (`0 8px 24px -8px rgba(15, 118, 110, 0.14)`). The background carries a calm 24px teal dot-grid at very low opacity (`rgba(15, 118, 110, 0.14)`). Interactive focus states brighten the border and emit a soft teal focus glow ring.

## Shapes

Panels and cards use a `16px` (`lg`) corner radius. Form inputs, primary buttons, and secondary buttons use a `10px` (`md`) corner radius for a tactile, unified control feel. Badges, pills, and member chips use `full` pill rounding, while inner nested rows step down to `8px` (`DEFAULT`).

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 10px
  lg: 16px
  xl: 20px
  full: 9999px
```

## Motion & Micro-interaction

Motion is crisp and utility-focused. Button hover lifts (`-translate-y-0.5`), tab underline transitions, and input focus rings respond within `120ms` using `ease-out` so the calculator feels immediate. Panels and modal/drawer transitions enter smoothly over `220ms` and exit in `150ms`.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 220ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone of voice:** Direct, calm, and helpful — utility-first without marketing fluff or filler.
- **Language & terminology:** English UI copy throughout, keeping the two Indonesian split-mode names intact: **"Bagi per Item"** and **"Bagi Rata"**.
- **Currency & numbers:** All amounts are Indonesian Rupiah formatted as `Rp 40.425` with dot thousand separators and `tabular-nums`.
- **Action labels:** Concrete verb phrases (`Add Item`, `Save Bill`, `Mark as Paid`, `Split New Bill`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Banner** → `@components/banner.html` — `banner-info`, `banner-with-action`, `banner-dismissible`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
