---
title: Errors
description: The IntlError variants, which call fails with which error, their exact messages, and how to handle invalid user input cleanly in Blood.
group: Reference
order: 70
---

Fallible calls in `bintl`, `bintl.calendars`, and `bintl.tz` declare `fails { IntlError }` (or `fails { bintl.IntlError }`). `IntlError` derives `Eq`, implements `std.Show`, and exposes `.to_str() -> str`. Pure lookups and formatters such as `PluralRules.category`, `NumberFormatter.format`, `ListFormatter.format`, `DisplayNames`, and `Collator` are infallible.

```blood
pub fn price(tag: str, code: str, amount: bintl.Number) -> str fails { bintl.IntlError } {
    let formatter: bintl.NumberFormatter = bintl.NumberFormatter.new(
        bintl.parse_locale(tag)?,
        bintl.NumberOptions.currency(code),
    )?
    formatter.format(amount)
}

assert price("en-US", "USD", bintl.Number.from_i64(5i64))? == "$$5.00"
assert (try price("en-US", "EURO", bintl.Number.from_i64(5i64))) is .Err(.InvalidCurrency(_))
assert (try price("not a tag", "USD", bintl.Number.from_i64(5i64))) is .Err(.InvalidLocale(_))
assert (try bintl.Number.from_f64(std.f64.NAN)) is .Err(.InvalidNumber(_))
```

## Variants

Every variant carries a `str`: the offending input or a reason.

| Variant | Meaning | Message (`to_str()`) |
|---|---|---|
| `.InvalidLocale(tag)` | Text is not a BCP 47 (or POSIX) language tag | `` `$tag` is not a valid language tag `` |
| `.InvalidNumber(text)` | Malformed ASCII number text, `NaN`, or infinity | `` `$text` is not a number that can be formatted `` |
| `.InvalidOptions(reason)` | Invalid option combination, unknown unit, hour cycle, or plural keyword | `invalid options: $reason` |
| `.InvalidDateTime(reason)` | Date or wall time outside calendar ranges, bad ISO local string, or unknown TZ | `invalid date or time: $reason` |
| `.InvalidCurrency(code)` | Not three ASCII letters | `` `$code` is not an ISO 4217 currency code `` |
| `.Data(reason)` | Locale data error | `locale data: $reason` |

Match on the variant when presenting user-facing messages, and log `.to_str()` for diagnostics.

## Which call returns what

| Call | Error variants |
|---|---|
| `parse_locale` | `.InvalidLocale` |
| `Number.parse`, `Number.from_f64`, `Number.from_f32` | `.InvalidNumber` |
| `NumberFormatter.new` | `.InvalidOptions` (min > max, > 100 digits), `.InvalidCurrency` |
| `CompactNumberFormatter.new` | `.InvalidOptions` (from internal `NumberFormatter.new`) |
| `UnitFormatter.new` | `.InvalidOptions` (fraction digits or unknown unit id) |
| `RelativeTimeFormatter.new` | `.InvalidOptions` (from internal `NumberFormatter.new`) |
| `PluralCategory.parse` | `.InvalidOptions` |
| `DateTime.date`, `new`, `from_unix_millis`, `parse_iso_local`, `validate` | `.InvalidDateTime` |
| `HourCycle.parse` | `.InvalidOptions` |
| `DateTimeFormatter.new`, `DateRangeFormatter.new` | `.InvalidOptions` (neither `date_fields` nor `time_precision` set) |
| `DateTimeFormatter.format`, `DateRangeFormatter.format` | `.InvalidDateTime` (invalid field values on a constructed struct) |
| `bintl_tz.from_instant`, `from_unix_millis_in` | `.InvalidDateTime` (bad RFC 3339 instant, range overflow, or unknown IANA zone) |

## Handling them

Use `try` to turn any `fails { IntlError }` call into a `Result<T, IntlError>` at the boundary where user input enters:

```blood
pub fn locale_or(default_loc: bintl.Locale, tag: str) -> bintl.Locale {
    match (try bintl.parse_locale(tag)) {
        .Ok(loc) => loc
        .Err(_) => default_loc.clone()
    }
}

pub fn parse_amount(input: str) -> Result<Option<bintl.Number>, str> {
    if input.trim().is_empty() {
        return .Ok(.None)
    }
    match (try bintl.Number.parse(input)) {
        .Ok(n) => .Ok(.Some(n))
        .Err(.InvalidNumber(text)) => .Err("`$text` is not a number")
        .Err(other) => .Err(other.to_str())
    }
}
```

:::warning Localized input is not parsed
`Number.parse` reads ASCII digits and `.` only, so `"12,50"` fails with `.InvalidNumber`. `bintl` formats locale-specific output and does not parse localized input back. Normalize user input before calling `Number.parse`.
:::

## Next

[Limitations](./limitations.md) lists what `bintl` leaves out. [Cookbook](./cookbook.md) shows complete edge-to-edge recipes.
