---
title: BIntl
description: Pure-Blood CLDR and UCA internationalization library with locale negotiation, exact decimal numbers, plurals, compact notation, 96 units, relative times, lists, display names, collation, and Gregorian dates with opt-in non-Gregorian calendars and IANA time zones.
eyebrow: Locale-aware formatting for Blood
headline: Plurals, numbers and dates, the same everywhere.
lede: >-
  bintl formats the things an app shows in the user's language: plural forms from CLDR, exact
  decimal, percent, currency, compact and unit numbers, relative times, lists, display names,
  UCA collation, and dates and times in the locale's calendar and clock. Compiled-in tables keep
  core bintl at caps: [] with zero host dependencies and zero unsafe code.
install: |-
  blood pkg add github:six-tech/BIntl@v0.1.2 --path pkg/bintl
facts:
  - { label: Data, value: "CLDR / UCA / TZif tables generated offline" }
  - { label: Blood, value: "v0.0.19 (workspace with 3 packages)" }
  - { label: Capabilities, value: "caps: [] on bintl & bintl.calendars" }
  - { label: Companion packages, value: "bintl.calendars, bintl.tz" }
  - { label: Unsafe code, value: "none" }
  - { label: Repository, value: "six-tech/BIntl" }
heroTitle: main.blood
heroLang: blood
heroCode: |
  namespace demo

  pub fn example() -> () needs { bintl.CalendarSystem } fails { bintl.IntlError } {
      // Pick the best available locale for what the user prefers.
      let available: [bintl.Locale; 3] = [
          bintl.parse_locale("en")?,
          bintl.parse_locale("de")?,
          bintl.parse_locale("hr")?,
      ]
      let requested: [bintl.Locale; 1] = [bintl.parse_locale("de-AT")?]
      let locale: bintl.Locale = bintl.negotiate(requested, available, available[0u64])
      assert locale.to_str() == "de"

      let plurals: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("hr")?, .Cardinal)
      assert plurals.category(bintl.Number.from_i64(23i64)) == .Few

      let money: bintl.NumberFormatter = bintl.NumberFormatter.new(locale, bintl.NumberOptions.currency("EUR"))?
      assert money.format(bintl.Number.from_f64(1234.5)?) == "1.234,50\u{a0}€"

      let dates: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(locale, bintl.DateTimeOptions.date(.Long))?
      assert dates.format(bintl.DateTime.date(2026i32, 10u8, 27u8)?)? == "27. Oktober 2026"
  }
features:
  - title: Plural categories for CLDR languages
    text: Cardinal and ordinal categories from English's two to Arabic's six. The rules read visible fraction digits, so "1.0" is not "1".
    link: ./docs/plurals.md
  - title: Numbers as exact decimals
    text: Number keeps "1.50" as written and reads floats via shortest round-trip decimal text, so what the plural rules see is what the user sees.
    link: ./docs/numbers.md
  - title: Decimal, percent, currency, compact and units
    text: Locale digits, separators and patterns, currency minor digits and symbols, compact notation, and 96 CLDR units of length, area, volume, mass and duration.
    link: ./docs/numbers.md#currency
  - title: Dates, ranges and opt-in calendars
    text: Gregorian formatting by default via service CalendarSystem, plus opt-in Buddhist, Japanese imperial era, Hebrew and Persian calendars in bintl.calendars.
    link: ./docs/dates-and-times.md
  - title: Locales, lists, names and sorting
    text: Parse BCP 47 and POSIX tags (pt_BR.UTF-8), negotiate with CLDR fallback, check writing direction, format lists, look up display names and sort with UCA tailorings.
    link: ./docs/locales.md
  - title: Pure core with explicit capabilities
    text: "bintl and bintl.calendars declare caps: [] with zero files, clock or env access. Opt-in bintl.tz converts instants over 16 embedded TZif v2 zones."
    link: ./docs/platforms.md
next:
  - { title: Get started, text: "Add the package and format a plural, a price and a date.", link: ./docs/getting-started.md }
  - { title: Plurals, text: "Categories, ordinals and why 1.0 is not 1.", link: ./docs/plurals.md }
  - { title: Cookbook, text: "Localized prices, a timestamp in an IANA zone, 1.0 items.", link: ./docs/cookbook.md }
  - { title: Limitations, text: "What is left out and what to do instead.", link: ./docs/limitations.md }
---

## Plural forms that follow the visible digits

A plural category is a property of how the number is shown. In English "1 item" takes `one` and "1.0 items" takes `other`, so `Number` keeps the digits you give it.

```blood
let en: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("en")?, .Cardinal)
assert en.category(bintl.Number.from_i64(1i64)) == .One
assert en.category(bintl.Number.parse("1.0")?) == .Other

let pl: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("pl")?, .Cardinal)
assert pl.category(bintl.Number.from_i64(3i64)) == .Few
assert pl.category(bintl.Number.from_i64(5i64)) == .Many
```

[Plurals](./docs/plurals.md) covers ordinals, the categories each language uses and how to pick a word from a category.

## Money in the user's locale

The same amount reads differently per locale: symbol position, separators, spacing and the currency's own number of digits.

```blood
let de: bintl.NumberFormatter = bintl.NumberFormatter.new(
    bintl.parse_locale("de-DE")?,
    bintl.NumberOptions.currency("EUR"),
)?
assert de.format(bintl.Number.from_f64(1234.5)?) == "1.234,50\u{a0}€" // non-breaking space before €

let us: bintl.NumberFormatter = bintl.NumberFormatter.new(
    bintl.parse_locale("en-US")?,
    bintl.NumberOptions.currency("USD"),
)?
assert us.format(bintl.Number.from_f64(1234.5)?) == "$$1,234.50"
```

[Numbers](./docs/numbers.md) covers percent, fraction digits, grouping, sign display and `resolve`.

## A timestamp in the user's zone

Dates in `bintl` are wall times on the ISO (Gregorian) calendar. Pass a Unix timestamp and UTC offset to `DateTime.from_unix_millis`, or add the companion package `bintl.tz` to convert RFC 3339 instants and Unix milliseconds over embedded IANA TZif v2 zones.

```blood
let millis: i64 = 1793112330000i64 // 2026-10-27T14:45:30Z
let wall: bintl.DateTime = bintl.DateTime.from_unix_millis(millis, 3600i32)? // UTC+1
let options: bintl.DateTimeOptions = bintl.DateTimeOptions.date_time(.Medium)

provide { bintl.GregorianCalendar } {
    let de: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(bintl.parse_locale("de")?, options)?
    assert de.format(wall)? == "27.10.2026, 15:45"
    let en: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(bintl.parse_locale("en-US")?, options)?
    assert en.format(wall)? == "Oct 27, 2026, 3:45\u{202f}PM"
}
```

[Dates and times](./docs/dates-and-times.md) explains the options, hour cycles, `service CalendarSystem` and `bintl.tz`.

## Pick the locale the user asked for

`negotiate` walks the user's list in order, trying each entry's CLDR fallback chain (`de-AT` then `de`) before the next entry, and keeps the user's Unicode extensions such as `-u-hc-h12`.

```blood
let available: [bintl.Locale; 3] = [
    bintl.parse_locale("en")?,
    bintl.parse_locale("de")?,
    bintl.parse_locale("ar")?,
]
let requested: [bintl.Locale; 2] = [
    bintl.parse_locale("de-CH-u-hc-h12")?,
    bintl.parse_locale("fr")?,
]
let locale: bintl.Locale = bintl.negotiate(requested, available, available[0u64])
assert locale.to_str() == "de-u-hc-h12"

assert bintl.direction(bintl.parse_locale("ar")?).as_str() == "rtl"
```

[Locales](./docs/locales.md) covers POSIX tags, script matching and writing direction.
