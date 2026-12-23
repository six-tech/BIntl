---
title: Numbers
description: Number as an exact decimal, NumberFormatter and NumberOptions for decimal, percent and currency, fraction digits, grouping, sign display, and resolve.
group: Formatting
order: 40
---

`NumberFormatter` writes a number in a locale's digits, separators and patterns: `1,234.5` in English, `1.234,5` in German, `12,34,567` in Indian English. It also formats percentages and ISO 4217 currencies. Make one per locale and options, then call `.format(number)`.

```blood
let de_loc: bintl.Locale = bintl.parse_locale("de-DE")?
let de: bintl.NumberFormatter = bintl.NumberFormatter.new(de_loc, bintl.NumberOptions.default())?
assert de.format(bintl.Number.from_f64(1234.5)?) == "1.234,5"

let percent: bintl.NumberFormatter = bintl.NumberFormatter.new(de_loc, bintl.NumberOptions.percent())?
assert percent.format(bintl.Number.from_f64(0.25)?) == "25\u{a0}%"

let usd: bintl.NumberFormatter = bintl.NumberFormatter.new(
    bintl.parse_locale("en-US")?,
    bintl.NumberOptions.currency("USD"),
)?
assert usd.format(bintl.Number.from_f64(1234.5)?) == "$$1,234.50"
```

`format` takes a `Number` and is infallible. Convert integers via `Number.from_i64` / `from_u64` / `from_i32` / `from_u32`, strings via `Number.parse`, and floats via `Number.from_f64` / `from_f32` (which fail with `IntlError.InvalidNumber` for `NaN` or infinity).

## Locale differences

The same value in six locales with default options:

```blood
let opts: bintl.NumberOptions = bintl.NumberOptions.default()
assert bintl.NumberFormatter.new(bintl.parse_locale("en-US")?, opts)?.format(bintl.Number.from_f64(1234567.891)?) == "1,234,567.891"
assert bintl.NumberFormatter.new(bintl.parse_locale("de-DE")?, opts)?.format(bintl.Number.from_f64(1234567.891)?) == "1.234.567,891"
assert bintl.NumberFormatter.new(bintl.parse_locale("fr-FR")?, opts)?.format(bintl.Number.from_f64(1234.5)?) == "1\u{202f}234,5" // narrow no-break space
assert bintl.NumberFormatter.new(bintl.parse_locale("en-IN")?, opts)?.format(bintl.Number.from_i64(1234567i64)) == "12,34,567"       // lakh grouping
assert bintl.NumberFormatter.new(bintl.parse_locale("ar-EG")?, opts)?.format(bintl.Number.from_i64(12i64)) == "١٢"                 // Arabic-Indic digits
assert bintl.NumberFormatter.new(bintl.parse_locale("ar-EG-u-nu-latn")?, opts)?.format(bintl.Number.from_i64(12i64)) == "12"       // Latin override
```

The numbering system comes from the locale, and a `-u-nu-` extension overrides it (`arab`, `arabext`, `beng`, `deva`, `latn`, `thai`, and other CLDR numbering systems in `data_numbers.blood`). See [Locales](./locales.md#unicode-extensions).

## Number

`Number` is an exact signed decimal preserving trailing fraction zeros (`"1.0"` != `"1"`) and the sign bit of `-0`. It exists so plural rules and formatters always agree on visible digits.

| Constructor | Example | Notes |
|---|---|---|
| Integers | `Number.from_i64(42i64)` | Also `from_u64`, `from_i32`, `from_u32` |
| Text | `Number.parse("1.50")?` | Keeps every digit, including trailing zeros |
| `f64` | `Number.from_f64(1.5)?` | Shortest round-trip decimal text via `std.json.put_f64` |
| `f32` | `Number.from_f32(0.1f32)?` | Shortest round-trip decimal text via `std.json.put_f32` |

```blood
let price: bintl.Number = bintl.Number.parse("1.50")?
assert price.to_str() == "1.50"
assert !price.is_integer()
assert bintl.Number.from_i64(3i64).to_str() == "3"

assert bintl.Number.from_f64(0.1)?.to_str() == "0.1"
assert bintl.Number.from_f32(0.1f32)?.to_str() == "0.1"
assert bintl.Number.from_f64(-2.5)?.to_f64() == -2.5
```

`Number.parse` accepts ASCII only: optional `+`/`-` sign, one or more integer digits, optional `.` with one or more fraction digits, and optional `e`/`E` exponent. Surrounding whitespace is trimmed.

| Text | Result |
|---|---|
| `"1.50"`, `" 1.50 "` | `1.50` |
| `"007"` | `007` (leading zeros kept) |
| `"+5"`, `"-0"` | `+5`, `-0` |
| `"1e3"` | `1000` |
| `".5"`, `"5."`, `"1,5"`, `"1_000"`, `""` | error (`InvalidNumber`) |
| `"١٢"` (Arabic-Indic digits) | error: localized input is not parsed |

`Number` also exposes `is_integer()`, `is_zero()`, `is_negative()`, `has_plus_sign()`, `scale()`, `exponent()`, `with_exponent(exp)`, `raw_digits()`, `magnitude()`, `multiply_pow10(exp)`, `pad_start(min_int)`, `apply_sign_display(display)`, `to_str()`, `to_f64()`, and `std.Show`.

:::warning Floats lose trailing zeros
`Number.from_f64(1.0)?` is `1`, and `Number.from_f64(100.0)?` is `100`. If trailing zeros matter (a price, a fixed-precision measurement), store text or whole minor units and let the formatter pad fraction digits.
:::

## NumberOptions

`NumberOptions` is a plain struct with public fields:

| Field | Type | Default | Effect |
|---|---|---|---|
| `style` | `NumberStyle` | `.Decimal` | `.Decimal`, `.Percent` or `.Currency(code)` |
| `minimum_integer_digits` | `u8` | `1u8` | Leading zeros pad the integer part (`007`) |
| `minimum_fraction_digits` | `Option<u8>` | `.None` (0) | Trailing zeros pad the fraction |
| `maximum_fraction_digits` | `Option<u8>` | `.None` (`3`; `0` for percent) | Half-away-from-zero rounding |
| `grouping` | `Grouping` | `.Auto` | When grouping separators appear |
| `sign_display` | `SignDisplay` | `.Auto` | When the sign appears |

Constructors: `NumberOptions.default()`, `NumberOptions.percent()`, `NumberOptions.currency("EUR")`, and `.with_fraction_digits(digits)`.

```blood
let options: bintl.NumberOptions = bintl.NumberOptions {
    style: .Decimal
    minimum_integer_digits: 3u8
    minimum_fraction_digits: .None
    maximum_fraction_digits: .None
    grouping: .Never
    sign_display: .Auto
}
let formatter: bintl.NumberFormatter = bintl.NumberFormatter.new(bintl.parse_locale("en")?, options)?
assert formatter.format(bintl.Number.from_i64(7i64)) == "007"
assert formatter.options().minimum_integer_digits == 3u8
```

Options are validated in `NumberFormatter.new`, not when constructing the struct.

## Fraction digits

The fraction is rounded half away from zero to the maximum, trailing zeros are stripped, and zeros are padded back up to the minimum.

```blood
let en: bintl.Locale = bintl.parse_locale("en")?

let two: bintl.NumberOptions = bintl.NumberOptions.default().with_fraction_digits(2u8)
let fmt_two: bintl.NumberFormatter = bintl.NumberFormatter.new(en, two)?
assert fmt_two.format(bintl.Number.from_f64(2.5)?) == "2.50"
assert fmt_two.format(bintl.Number.from_f64(2.005)?) == "2.01"  // half away from zero
assert fmt_two.format(bintl.Number.from_f64(-1.005)?) == "-1.01"

let fmt_default: bintl.NumberFormatter = bintl.NumberFormatter.new(en, bintl.NumberOptions.default())?
assert fmt_default.format(bintl.Number.from_f64(1.23456)?) == "1.235" // at most 3 by default

let whole: bintl.NumberOptions = bintl.NumberOptions {
    style: .Decimal
    minimum_integer_digits: 1u8
    minimum_fraction_digits: .None
    maximum_fraction_digits: .Some(0u8)
    grouping: .Auto
    sign_display: .Auto
}
assert bintl.NumberFormatter.new(en, whole)?.format(bintl.Number.from_f64(2.5)?) == "3"
```

Rounding operates directly on base-10 ASCII digits, so `2.005` rounds cleanly to `2.01`.

| You set | Result |
|---|---|
| Only a minimum above the default maximum | The maximum rises to the minimum |
| A minimum above the maximum | `IntlError.InvalidOptions` from `new` |
| More than 100 fraction or integer digits | `IntlError.InvalidOptions` from `new` |

## Percent

A percentage multiplies by `10^2` exactly in base 10 and defaults to 0 fraction digits (`0.25` becomes `25%`).

```blood
let en: bintl.Locale = bintl.parse_locale("en")?
let percent: bintl.NumberFormatter = bintl.NumberFormatter.new(en, bintl.NumberOptions.percent())?
assert percent.format(bintl.Number.from_f64(0.25)?) == "25%"
assert percent.format(bintl.Number.from_f64(0.1234)?) == "12%"

let precise: bintl.NumberFormatter = bintl.NumberFormatter.new(
    en,
    bintl.NumberOptions.percent().with_fraction_digits(1u8),
)?
assert precise.format(bintl.Number.from_f64(0.1234)?) == "12.3%"

let turkish: bintl.NumberFormatter = bintl.NumberFormatter.new(
    bintl.parse_locale("tr")?,
    bintl.NumberOptions.percent(),
)?
assert turkish.format(bintl.Number.from_f64(0.256)?) == "%26" // sign goes first in Turkish
```

German writes `25\u{a0}%` with a non-breaking space; Turkish puts `%` in front. Pass the fraction (`0.25`), not `25`.

## Currency

`NumberOptions.currency("EUR")` takes an ISO 4217 code. The symbol, its position and spacing come from the locale, and the fraction digits come from the currency's ISO 4217 minor unit count:

```blood
assert bintl.NumberFormatter.new(bintl.parse_locale("en-US")?, bintl.NumberOptions.currency("USD"))?.format(bintl.Number.from_f64(1234.5)?) == "$$1,234.50"
assert bintl.NumberFormatter.new(bintl.parse_locale("de-DE")?, bintl.NumberOptions.currency("EUR"))?.format(bintl.Number.from_f64(1234.5)?) == "1.234,50\u{a0}€"
assert bintl.NumberFormatter.new(bintl.parse_locale("en")?, bintl.NumberOptions.currency("CAD"))?.format(bintl.Number.from_f64(1234.5)?) == "CA$$1,234.50"
assert bintl.NumberFormatter.new(bintl.parse_locale("en-CA")?, bintl.NumberOptions.currency("CAD"))?.format(bintl.Number.from_f64(1234.5)?) == "$$1,234.50"
assert bintl.NumberFormatter.new(bintl.parse_locale("en-US")?, bintl.NumberOptions.currency("JPY"))?.format(bintl.Number.from_f64(1234.5)?) == "¥1,235"
assert bintl.NumberFormatter.new(bintl.parse_locale("ja-JP")?, bintl.NumberOptions.currency("JPY"))?.format(bintl.Number.from_f64(1234.5)?) == "￥1,235"
```

The code is trimmed and case-insensitive (`" eur "` works). Anything that is not three ASCII letters fails with `IntlError.InvalidCurrency`. Unknown three-letter codes are accepted and display as their uppercase code (such as `ZZZ`).

A currency always rounds and pads to its ISO 4217 minor digits (0 for `JPY`, 3 for `BHD`, 4 for `CLF`, 2 by default), so `minimum_fraction_digits` and `maximum_fraction_digits` do not override it. Unlike ICU4X, `bintl` applies `grouping`, `minimum_integer_digits`, `sign_display`, and `resolve` to currencies as well.

Money should not travel as `f64`. Build a `Number` from text or from whole minor units; [the cookbook](./cookbook.md#format-money-from-minor-units) shows how.

## Grouping

| `Grouping` | Behavior |
|---|---|
| `.Auto` | As the locale does (Spanish, Polish and `pt-PT` start at 5 digits; most start at 4) |
| `.Never` | No separators: `1234567` |
| `.Always` | Always groups once the integer part exceeds the primary group size |
| `.Min2` | Groups only when there are at least two digits in the first group (5+ digits) |

```blood
let en: bintl.Locale = bintl.parse_locale("en")?
let never: bintl.NumberOptions = bintl.NumberOptions {
    style: .Decimal
    minimum_integer_digits: 1u8
    minimum_fraction_digits: .None
    maximum_fraction_digits: .None
    grouping: .Never
    sign_display: .Auto
}
assert bintl.NumberFormatter.new(en, never)?.format(bintl.Number.from_i64(1234567i64)) == "1234567"

let min2: bintl.NumberOptions = bintl.NumberOptions {
    style: .Decimal
    minimum_integer_digits: 1u8
    minimum_fraction_digits: .None
    maximum_fraction_digits: .None
    grouping: .Min2
    sign_display: .Auto
}
assert bintl.NumberFormatter.new(en, min2)?.format(bintl.Number.from_i64(1234i64)) == "1234"
assert bintl.NumberFormatter.new(en, min2)?.format(bintl.Number.from_i64(12345i64)) == "12,345"

let always: bintl.NumberOptions = bintl.NumberOptions {
    style: .Decimal
    minimum_integer_digits: 1u8
    minimum_fraction_digits: .None
    maximum_fraction_digits: .None
    grouping: .Always
    sign_display: .Auto
}
assert bintl.NumberFormatter.new(bintl.parse_locale("es")?, always)?.format(bintl.Number.from_i64(1234i64)) == "1.234"
```

## Sign display

| `SignDisplay` | `-5` | `5` | `0` | `-0` | `-0.0001` |
|---|---|---|---|---|---|
| `.Auto` | `-5` | `5` | `0` | `-0` | `-0` |
| `.Never` | `5` | `5` | `0` | `0` | `0` |
| `.Always` | `-5` | `+5` | `+0` | `-0` | `-0` |
| `.ExceptZero` | `-5` | `+5` | `0` | `0` | `0` |
| `.Negative` | `-5` | `5` | `0` | `0` | `0` |

```blood
let change: bintl.NumberOptions = bintl.NumberOptions {
    style: .Percent
    minimum_integer_digits: 1u8
    minimum_fraction_digits: .Some(1u8)
    maximum_fraction_digits: .Some(1u8)
    grouping: .Auto
    sign_display: .ExceptZero
}
let formatter: bintl.NumberFormatter = bintl.NumberFormatter.new(bintl.parse_locale("en")?, change)?
assert formatter.format(bintl.Number.from_f64(0.125)?) == "+12.5%"
assert formatter.format(bintl.Number.from_f64(-0.125)?) == "-12.5%"
assert formatter.format(bintl.Number.from_i64(0i64)) == "0.0%"
```

## resolve

`NumberFormatter.resolve` returns the `Number` the formatter will print, before localization: scaled for percentages, rounded and padded to fraction digits (including currency minor digits), padded to `minimum_integer_digits`, with `sign_display` applied.

```blood
let en: bintl.Locale = bintl.parse_locale("en")?

let one_decimal: bintl.NumberFormatter = bintl.NumberFormatter.new(
    en,
    bintl.NumberOptions.default().with_fraction_digits(1u8),
)?
assert one_decimal.resolve(bintl.Number.from_i64(1i64)).to_str() == "1.0"
assert one_decimal.resolve(bintl.Number.from_f64(2.449)?).to_str() == "2.4"

let percent: bintl.NumberFormatter = bintl.NumberFormatter.new(en, bintl.NumberOptions.percent())?
assert percent.resolve(bintl.Number.from_f64(0.256)?).to_str() == "26"
```

Feed `resolve` into `PluralRules.category` so the plural matches what the user reads:

```blood
let en: bintl.Locale = bintl.parse_locale("en")?
let numbers: bintl.NumberFormatter = bintl.NumberFormatter.new(
    en,
    bintl.NumberOptions.default().with_fraction_digits(1u8),
)?
let plurals: bintl.PluralRules = bintl.PluralRules.new(en, .Cardinal)

let one: bintl.Number = bintl.Number.from_i64(1i64)
assert plurals.category(one) == .One
assert plurals.category(numbers.resolve(one)) == .Other
```

## Reference

| Item | Description |
|---|---|
| `NumberFormatter.new(locale, options) -> NumberFormatter fails { IntlError }` | Validates options and currency code, loads symbols. |
| `format(number: Number) -> str` | Localized text (infallible). |
| `resolve(number: Number) -> Number` | Resolved value before localization (infallible). |
| `options() -> NumberOptions` | Returns a copy of the options. |
| `NumberStyle` | `.Decimal`, `.Percent`, `.Currency(str)`. |
| `Grouping` | `.Auto`, `.Never`, `.Always`, `.Min2`. |
| `SignDisplay` | `.Auto`, `.Never`, `.Always`, `.ExceptZero`, `.Negative`. |

## Next

[Compact numbers and units](./compact-and-units.md) and [Dates and times](./dates-and-times.md) cover the remaining number and calendar formatters.
