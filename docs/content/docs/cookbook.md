---
title: Cookbook
description: Recipes for a count with its plural word, money from minor units, a timestamp in an IANA time zone, today and yesterday labels, reusable formatter structs, and testing formatted text.
group: Guides
order: 60
---

Self-contained Blood recipes for common internationalization tasks using `bintl` and `bintl.tz`.

## Count with a plural word

"1 item", "1.0 items", "2.5 items". The number on screen decides the plural form, so resolve first, pick the category from `numbers.resolve(count)`, and format the number with the same `NumberFormatter`:

```blood
pub fn count_label(
    locale: bintl.Locale,
    forms: [(bintl.PluralCategory, str)],
    count: bintl.Number,
    fraction_digits: u8,
) -> str fails { bintl.IntlError } {
    let options: bintl.NumberOptions = bintl.NumberOptions.default().with_fraction_digits(fraction_digits)
    let numbers: bintl.NumberFormatter = bintl.NumberFormatter.new(locale, options)?
    let plurals: bintl.PluralRules = bintl.PluralRules.new(locale, .Cardinal)

    let cat: bintl.PluralCategory = plurals.category(numbers.resolve(count))
    let word: str = ""
    let found: bool = false
    for entry in forms {
        if entry.0 == cat {
            word = entry.1.clone()
            found = true
            break
        }
    }
    if !found {
        for entry in forms {
            if entry.0 == .Other {
                word = entry.1.clone()
                break
            }
        }
    }
    "${numbers.format(count)} $word"
}
```

Because `numbers.resolve(count)` returns the exact rounded and padded `Number` (including for currencies in `bintl`), the word and the displayed digits cannot disagree.

## Format money from minor units

Prices are usually stored as whole minor units (cents). Avoid dividing by `100` in binary floating point; build an exact `Number` directly with `multiply_pow10`:

```blood
pub fn from_minor_units(minor: i64, exponent: i32) -> bintl.Number {
    let n: bintl.Number = bintl.Number.from_i64(minor)
    n.multiply_pow10(-exponent)
    n
}

let eur: bintl.NumberFormatter = bintl.NumberFormatter.new(
    bintl.parse_locale("de-DE")?,
    bintl.NumberOptions.currency("EUR"),
)?
assert eur.format(from_minor_units(123456i64, 2i32)) == "1.234,56\u{a0}€"
assert eur.format(from_minor_units(5i64, 2i32)) == "0,05\u{a0}€"
assert eur.format(from_minor_units(-199i64, 2i32)) == "-1,99\u{a0}€"

let jpy: bintl.NumberFormatter = bintl.NumberFormatter.new(
    bintl.parse_locale("ja-JP")?,
    bintl.NumberOptions.currency("JPY"),
)?
assert jpy.format(from_minor_units(1500i64, 0i32)) == "￥1,500"
```

`multiply_pow10` shifts the base-10 decimal scale exactly with zero floating-point rounding.

## Format a timestamp for an IANA zone

Add the companion package `bintl.tz` (`pkg/bintl_tz`) to convert Unix milliseconds or RFC 3339 instants into wall times for any of the 16 embedded TZif v2 zones:

```blood
pub fn format_instant(millis: i64, zone: str, tag: str) -> str needs { bintl.CalendarSystem } fails { bintl.IntlError } {
    let wall: bintl.DateTime = bintl_tz.from_unix_millis_in(millis, zone)?
    let formatter: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(
        bintl.parse_locale(tag)?,
        bintl.DateTimeOptions.date_time(.Medium),
    )?
    formatter.format(wall)?
}

provide { bintl.GregorianCalendar } {
    // 2026-11-02T09:30:00Z -> Zagreb is on CET (UTC+1).
    let local: bintl.DateTime = bintl_tz.from_instant("2026-11-02T09:30:00Z", "Europe/Zagreb")?
    let hr: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(
        bintl.parse_locale("hr")?,
        bintl.DateTimeOptions.time(.Short).with_hour_cycle(.H23),
    )?
    assert hr.format(local)? == "10:30"
}
```

If you already have a civil date and wall clock time, build `DateTime` directly with `DateTime.new` or `DateTime.parse_iso_local` and skip `bintl.tz`.

## Today and yesterday

Compute the day-number difference between two timestamps and pass it to `RelativeTimeFormatter` with `.Auto`:

```blood
pub fn day_number(millis: i64, offset_seconds: i32) -> i64 {
    let local: i64 = millis + offset_seconds.to_i64() * 1000i64
    let q: i64 = local / 86400000i64
    let r: i64 = local % 86400000i64
    if r < 0i64 { q - 1i64 } else { q }
}

let days: bintl.RelativeTimeFormatter = bintl.RelativeTimeFormatter.new(
    bintl.parse_locale("en-US")?,
    .Day,
    bintl.RelativeTimeOptions.auto(.Long),
)?
let now: i64 = 1793112330000i64 // 2026-10-27T14:45:30Z
let hour: i64 = 3600000i64
let today_diff: i64 = day_number(now - hour, 3600i32) - day_number(now, 3600i32)
let yest_diff: i64 = day_number(now - 24i64 * hour, 3600i32) - day_number(now, 3600i32)
assert days.format(bintl.Number.from_i64(today_diff)) == "today"
assert days.format(bintl.Number.from_i64(yest_diff)) == "yesterday"
```

Across daylight-saving transitions, convert each instant with `bintl_tz.from_unix_millis_in` and compare `bintl.days_from_civil(dt.year, dt.month, dt.day)`.

## One set of formatters per locale

Because every formatter in `bintl` is a pure value with zero host capabilities (`caps: []`), group the formatters your UI needs in a plain struct and rebuild only when the locale changes:

```blood
pub struct Formatters {
    pub locale: bintl.Locale
    pub count: bintl.PluralRules
    pub price: bintl.NumberFormatter
    pub date: bintl.DateTimeFormatter
}

pub fn Formatters.new(locale: bintl.Locale, currency: str) -> Formatters fails { bintl.IntlError } {
    Formatters {
        locale: locale.clone()
        count: bintl.PluralRules.new(locale, .Cardinal)
        price: bintl.NumberFormatter.new(locale, bintl.NumberOptions.currency(currency))?
        date: bintl.DateTimeFormatter.new(locale, bintl.DateTimeOptions.date(.Long))?
    }
}
```

Pass the `Formatters` value anywhere your app renders UI or formats responses.

## Test formatted text

CLDR output contains non-breaking spaces (`\u{a0}`) and narrow no-break spaces (`\u{202f}`) that compare unequal to ASCII space `" "`. Either write the exact escape sequences, or normalize whitespace in a test helper:

```blood
pub fn plain_spaces(text: str) -> str {
    text.replace("\u{a0}", " ").replace("\u{202f}", " ")
}

let fr: bintl.NumberFormatter = bintl.NumberFormatter.new(
    bintl.parse_locale("fr-FR")?,
    bintl.NumberOptions.currency("EUR"),
)?
let text: str = fr.format(bintl.Number.from_f64(1234.5)?)
assert text != "1 234,50 €"
assert plain_spaces(text) == "1 234,50 €"
assert text == "1\u{202f}234,50\u{a0}€"
```

## Set the page direction

For HTML or UI layout direction, query `bintl.direction(locale).as_str()`:

```blood
let locale: bintl.Locale = bintl.parse_locale("ar-EG")?
let html: str = "<html lang=\"${locale.to_str()}\" dir=\"${bintl.direction(locale).as_str()}\">"
assert html == "<html lang=\"ar-EG\" dir=\"rtl\">"
```

## Next

[Errors](./errors.md) lists every `IntlError` variant and which calls can fail. [Limitations](./limitations.md) covers what is intentionally outside `bintl`.
