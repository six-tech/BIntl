---
title: Limitations
description: What bintl leaves out, behavior caveats to know about, and recommended alternatives.
group: Reference
order: 80
---

What `bintl` intentionally leaves out, where behavior differs from full runtime ICU builds, and what to do instead. Current version: `v0.1.2`; check [releases](https://github.com/six-tech/BIntl/releases) for updates.

## Not implemented

| Missing | Instead |
|---|---|
| Full OS zoneinfo loading / arbitrary IANA zones beyond the 16 embedded TZif v2 blobs | Pass an explicit UTC offset to `DateTime.from_unix_millis`, or use one of the 16 embedded zones in `bintl.tz` |
| Units beyond length, area, volume, mass and duration (temperature, speed, digital storage) | Format the number and append the unit from your translations; see [Compact numbers and units](./compact-and-units.md#units) |
| Scientific notation and multi-part durations (`"1 hr, 30 min"`) | Format each part and join with `ListFormatter` using `.Unit` |
| Date range collapsing of shared fields (`"Oct 27 – 30, 2026"`) | `DateRangeFormatter` always shows both ends whole; see [Dates and times](./dates-and-times.md#ranges) |
| Parsing localized numbers or dates (`"1.234,5"`, `"27.10.2026"`) | Normalize user input before calling `Number.parse` or `DateTime.parse_iso_local` |
| Custom date skeletons and format-to-parts | Pick `DateFields`, `TimePrecision`, and `Length` |
| Currency display styles (name, code, narrow symbol) and accounting negatives | Uses the locale's standard symbol and currency pattern |
| Rounding modes other than half away from zero | Round `Number` before calling `format` |
| Message templates with plural/gender selection and catalogs | Use [Bi18n](https://six-tech.github.io/Bi18n/), which builds on `bintl` |

## Behavior with caveats

### Embedded TZif v2 subset

`bintl.tz` embeds 16 RFC 8536 TZif v2 blobs (`America/Chicago`, `America/Denver`, `America/Los_Angeles`, `America/New_York`, `Asia/Kolkata`, `Asia/Shanghai`, `Asia/Tokyo`, `Australia/Sydney`, `Etc/UTC`, `Europe/Berlin`, `Europe/London`, `Europe/Paris`, `Europe/Vienna`, `Europe/Zagreb`, `Europe/Zurich`, `UTC`). Any other zone name fails with `IntlError.InvalidDateTime`.

### Collation tailoring coverage

`Collator` uses base UCA weights derived from Unicode 15.1.0 NFD with dedicated tailorings for `hr`, `de`, `de-u-co-phonebk`, and `sv` (plus root/default ordering for `en` and other languages).

### Floats lose trailing zeros

`Number.from_f64(1.0)?` produces `1`, so plural rules read it as `1` rather than `1.0`. Parse text (`Number.parse("1.0")?`) or feed `numbers.resolve(value)` into `PluralRules.category`.

### Currency fraction digits are fixed to ISO 4217

A currency formatter always rounds and pads to the currency's ISO 4217 minor unit count (`0` for `JPY`, `3` for `BHD`, `4` for `CLF`, `2` by default), ignoring `minimum_fraction_digits` and `maximum_fraction_digits`. Unknown 3-letter currency codes display as the uppercase code itself.

### POSIX modifiers are dropped

`sr_RS@latin` parses as `sr-RS` (Cyrillic), not `sr-Latn-RS`, and `C` and `POSIX` fail with `IntlError.InvalidLocale`. See [Locales](./locales.md#posix-tags).

### Negotiation drops the territory

`negotiate` returns a locale from `available` with the requested locale's `-u-` extensions copied onto it. A user's `de-CH` becomes `de`, losing Swiss formatting conventions. Keep the parsed user locale for formatting numbers and currencies, and use `negotiate` to pick translations.

### Non-Gregorian calendars require bintl.calendars

Core `bintl` defaults `service CalendarSystem` to `GregorianCalendar`. Even `th-TH` and `fa` format as Gregorian until you provide `bintl_calendars.NonGregorianCalendars`.

### Exact strings follow the generated tables

Compiled-in CLDR/UCA strings (including `\u{a0}` and `\u{202f}` spacing) come from `tools/gen_data.py`. Pin a release tag and rerun tests when upgrading.

### It is a 0.x library

While `bintl` is `0.x`, minor versions can break the API. Check release notes before bumping tags.

## Next

[Platforms](./platforms.md) covers capabilities, CI, and table generation. [Releases](./releasing.md) explains versioning and upgrades.
