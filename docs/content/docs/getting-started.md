---
title: Get started
description: Add bintl and its optional companion packages as Blood git dependencies, learn how the pieces fit together, and format a first plural, price and date.
group: Start
order: 10
---

`bintl` formats the things apps localize most: plural forms, numbers (decimal, percent, currency, compact, units), relative times, lists, display names, collation, and dates and times. You reach for it when text has to follow the user's language ("1 file", "2 files", "5 datoteka") with deterministic compiled-in tables and zero host capabilities (`caps: []`).

## Install

Releases are git tags (`vX.Y.Z`) on GitHub. Add the core package with `blood pkg add`:

```bash
blood pkg add github:six-tech/BIntl@v0.1.2 --path pkg/bintl
```

Or declare it in `package.blood`:

```blood
Package {
    name: "my_app"
    version: "0.1.0"
    caps: []
    deps: [
        Dep {
            name: "bintl"
            source: .Git { url: "https://github.com/six-tech/BIntl", tag: "v0.1.2", path: "pkg/bintl" }
        }
    ]
}
```

### Companion packages

Instead of feature flags, optional functionality lives in workspace companion packages:

| Package | Namespace | Path | Capabilities | Role |
|---|---|---|---|---|
| `bintl` | `bintl` | `pkg/bintl` | `caps: []` | Core locales, exact `Number`, plurals, compact, 96 units, relative time, lists, display names, collation, Gregorian dates & ranges |
| `bintl.calendars` | `bintl_calendars` | `pkg/bintl_calendars` | `caps: []` | Opt-in Buddhist, Japanese imperial era, Hebrew and Persian calendars via `layer NonGregorianCalendars` |
| `bintl.tz` | `bintl_tz` | `pkg/bintl_tz` | `caps: [.Fs]` | Opt-in IANA time zone conversion (`from_instant`, `from_unix_millis_in`) using Blood's `time` package over 16 embedded TZif v2 blobs |

Add `bintl.calendars` or `bintl.tz` the same way with `--path pkg/bintl_calendars` or `--path pkg/bintl_tz`. Static tables are compiled directly into the package source, so nothing needs to be downloaded or shipped alongside your binary. See [Releases](./releasing.md) for upgrading tags.

## A first program

Every formatter is built from a `Locale`, which `parse_locale` reads from a language tag, plus the options for what it shows. Date formatting declares `needs { bintl.CalendarSystem }`, fulfilled by `provide { bintl.GregorianCalendar }` or `provide { bintl_calendars.NonGregorianCalendars }`.

```blood
namespace app

pub fn first_steps() -> () fails { bintl.IntlError } {
    let locale: bintl.Locale = bintl.parse_locale("hr-HR")?

    let plurals: bintl.PluralRules = bintl.PluralRules.new(locale, .Cardinal)
    assert plurals.category(bintl.Number.from_i64(23i64)).as_str() == "few"

    let money: bintl.NumberFormatter = bintl.NumberFormatter.new(locale, bintl.NumberOptions.currency("EUR"))?
    assert money.format(bintl.Number.from_f64(1234.5)?) == "1.234,50\u{a0}€"

    provide { bintl.GregorianCalendar } {
        let dates: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(locale, bintl.DateTimeOptions.date(.Long))?
        let day: bintl.DateTime = bintl.DateTime.date(2026i32, 10u8, 27u8)?
        assert dates.format(day)? == "27. listopada 2026."
    }
}
```

:::warning The spaces are not ASCII spaces
CLDR separates a currency symbol, a percent sign or a thousands group with a non-breaking space (`\u{a0}`) or a narrow no-break space (`\u{202f}`), and `en-US` times read `3:45 PM` with `\u{202f}` before `PM`. Compare formatted text against `"1.234,50\u{a0}€"`, not `"1.234,50 €"`. [Testing your output](./cookbook.md#test-formatted-text) shows a helper.
:::

Remember that `$` triggers interpolation inside Blood string literals, so a literal dollar sign is written `$$` (for example `"$$1,234.50"`).

## How the pieces fit

```mermaid
flowchart TB
    tag["language tag: en-US, pt_BR.UTF-8"] -->|parse_locale| locale[Locale]
    list["user's preferred list"] -->|negotiate| locale
    locale --> plurals[PluralRules]
    locale --> numbers[NumberFormatter]
    locale --> dates[DateTimeFormatter]
    cal["CalendarSystem layer"] -.-> dates
    value[Number] --> plurals
    value --> numbers
    wall[DateTime] --> dates
```

A formatter is built once for a locale and reused. `Number` and `DateTime` are plain values: a `Number` goes to plural rules, number, compact, unit and relative-time formatters; a `DateTime` goes to date and range formatters.

## What to reach for

| You need | Use | Page |
|---|---|---|
| A locale from a tag, `LANG` or `Accept-Language` | `parse_locale`, `negotiate` | [Locales](./locales.md) |
| "1 item" or "2 items" | `PluralRules.category` | [Plurals](./plurals.md) |
| "1st", "2nd", "3rd" | `PluralRules` with `.Ordinal` | [Plurals](./plurals.md#ordinals) |
| `1,234.5`, `25%`, `$1,234.50` | `NumberFormatter` with `NumberOptions` | [Numbers](./numbers.md) |
| The number as it will be shown | `NumberFormatter.resolve` | [Numbers](./numbers.md#resolve) |
| `1.2K`, `3.4 million`, `5 km` | `CompactNumberFormatter`, `UnitFormatter` | [Compact numbers and units](./compact-and-units.md) |
| `in 3 days`, `yesterday` | `RelativeTimeFormatter` | [Relative times](./relative-times.md) |
| `Ana, Iva, and Marko`, `Croatia` | `ListFormatter`, `DisplayNames` | [Lists and names](./lists-and-names.md) |
| `Oct 27, 2026`, `15:45` | `DateTimeFormatter` with `DateTimeOptions` | [Dates and times](./dates-and-times.md) |
| Locale alphabetical sorting | `Collator` | [Sorting](./collation.md) |
| Wall time of a Unix timestamp or RFC 3339 instant | `DateTime.from_unix_millis`, `bintl_tz.from_instant` | [Dates and times](./dates-and-times.md#from-an-instant-to-a-wall-time) |
| Left to right or right to left | `direction` | [Locales](./locales.md#writing-direction) |

## Things to know early

- **Zero host capabilities in core.** `bintl` and `bintl.calendars` declare `caps: []` and have no `unsafe` code. Every formatter is a pure value you can pass freely across code.
- **Floats lose trailing zeros.** `Number.from_f64(1.0)` becomes `1`. Parse text (`Number.parse("1.0")?`) or format with fixed fraction digits when trailing zeros matter. See [Numbers](./numbers.md#number).
- **Non-Gregorian calendars and time zones are opt-in.** Core `bintl` defaults to `GregorianCalendar` and offset-based wall times; add `bintl.calendars` or `bintl.tz` only when you need them.
- **It is a 0.x library.** A minor release can break the API; check release notes before bumping.

## Next

[Locales](./locales.md) covers reading tags and choosing the locale to format for. [Plurals](./plurals.md) is the page to read if you only need "1 item, 2 items".
