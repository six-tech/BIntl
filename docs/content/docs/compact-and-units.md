---
title: Compact numbers and units
description: CompactNumberFormatter for "1.2K" and "3.4 million", and UnitFormatter for amounts of CLDR's 96 units of length, area, volume, mass and duration.
group: Formatting
order: 45
---

## Compact numbers

`CompactNumberFormatter` writes a number with its magnitude as an abbreviation or a word, following CLDR compact patterns for the locale:

```blood
let short_en: bintl.CompactNumberFormatter = bintl.CompactNumberFormatter.new(
    bintl.parse_locale("en")?,
    .Short,
)?
assert short_en.format(bintl.Number.from_i64(1234i64)) == "1.2K"
assert short_en.format(bintl.Number.from_i64(1250000i64)) == "1.3M"
assert short_en.format(bintl.Number.from_i64(999950i64)) == "1M"

let long_de: bintl.CompactNumberFormatter = bintl.CompactNumberFormatter.new(
    bintl.parse_locale("de")?,
    .Long,
)?
assert long_de.format(bintl.Number.from_i64(3400000i64)) == "3,4 Millionen"
```

- Magnitudes follow the locale: German abbreviates from a million (`1234`, `2,5\u{a0}Mio.`), Japanese groups by ten thousands (`1.2万`), Indian English uses lakh and crore (`15L`).
- Numbers round half away from zero to whole units of the magnitude from two digits on (`15K`), else to two significant digits (`1.3M`, `0.012`). Carrying across a threshold re-evaluates the magnitude (`999950` becomes `1M`).
- Uncompacted 4-digit numbers suppress grouping (`Grouping.Min2`).
- A `-u-nu-` numbering system extension in the locale is honored (for example `ar-u-nu-arab`).

## Units

`UnitFormatter` writes amounts of a unit of measure named by its CLDR id:

```blood
let en: bintl.Locale = bintl.parse_locale("en")?
let km: bintl.UnitFormatter = bintl.UnitFormatter.new(en, "kilometer", bintl.UnitOptions.default())?
assert km.format(bintl.Number.from_f64(5.25)?) == "5.25 km"

let miles: bintl.UnitFormatter = bintl.UnitFormatter.new(en, "mile", bintl.UnitOptions.new(.Long))?
assert miles.format(bintl.Number.from_i64(1i64)) == "1 mile"
assert miles.format(bintl.Number.from_f64(26.2)?) == "26.2 miles"

let liters: bintl.UnitFormatter = bintl.UnitFormatter.new(
    bintl.parse_locale("hr")?,
    "liter",
    bintl.UnitOptions.new(.Long),
)?
assert liters.format(bintl.Number.from_i64(3i64)) == "3 litre"
assert liters.format(bintl.Number.from_i64(5i64)) == "5 litara"
```

| Option | Does |
|---|---|
| `display` | `.Short` (`5 km`, default), `.Long` (`5 kilometers`), or `.Narrow` (`5km`). |
| `minimum_fraction_digits` | Pads the fraction with zeros (`.None` / `0` by default). |
| `maximum_fraction_digits` | Rounds half away from zero (`.None` / `3` by default). |

`UnitFormatter.units()` returns `[str; 96]`, listing all 96 supported CLDR units of length, area, volume, mass and duration (`kilometer`, `foot`, `square-meter`, `hectare`, `liter`, `gallon`, `kilogram`, `pound`, `hour`, `week`, ...). Amounts are never converted. Unknown unit ids (including temperature, speed, or digital storage) fail with `IntlError.InvalidOptions`.

Next: [Relative times](./relative-times.md).
