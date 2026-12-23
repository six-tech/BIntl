---
title: Dates and times
description: DateTime wall times on the ISO calendar, DateTimeFormatter and DateTimeOptions, service CalendarSystem, opt-in non-Gregorian calendars, IANA time zones via bintl.tz, and DateRangeFormatter.
group: Formatting
order: 50
---

`DateTimeFormatter` writes a date, a time of day, or both, in a locale's words, field order, calendar and clock. You give it a `DateTime`, which is a wall time: the year, month, day and time a clock on the wall shows, with no time zone.

```blood
provide { bintl.GregorianCalendar } {
    let moment: bintl.DateTime = bintl.DateTime.new(2026i32, 10u8, 27u8, 15u8, 45u8, 0u8)?

    let en: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(
        bintl.parse_locale("en-US")?,
        bintl.DateTimeOptions.date(.Long),
    )?
    assert en.format(moment)? == "October 27, 2026"

    let de: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(
        bintl.parse_locale("de-DE")?,
        bintl.DateTimeOptions.date(.Long),
    )?
    assert de.format(moment)? == "27. Oktober 2026"

    let clock: bintl.DateTimeOptions = bintl.DateTimeOptions.time(.Short).with_hour_cycle(.H23)
    let en_24: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(
        bintl.parse_locale("en-US")?,
        clock,
    )?
    assert en_24.format(moment)? == "15:45"
}
```

Formatting declares `needs { bintl.CalendarSystem } fails { bintl.IntlError }`. Core `bintl` defaults to `GregorianCalendar`; provide `bintl_calendars.NonGregorianCalendars` from the `bintl.calendars` package to enable Buddhist, Japanese imperial era, Hebrew and Persian calendars.

## DateTime

`DateTime` derives `Copy` and `Eq`, implements `std.Show`, and exposes public fields (`year: i32`, `month: u8`, `day: u8`, `hour: u8`, `minute: u8`, `second: u8`, `nanosecond: u32`). Months and days start at `1`; year `0` is 1 BCE.

| Constructor | Result |
|---|---|
| `DateTime.date(2026i32, 10u8, 27u8)` | Midnight at the start of the day |
| `DateTime.new(2026i32, 10u8, 27u8, 15u8, 45u8, 30u8)` | Date and wall time, `nanosecond: 0u32` |
| `DateTime.from_unix_millis(millis, utc_offset_seconds)` | Wall time of an instant; see [below](#from-an-instant-to-a-wall-time) |
| `DateTime.parse_iso_local(text)` | ISO 8601 local date (`2026-10-27`) or date-time (`2026-10-27T15:45:30.25`); rejects `Z` and offsets |

Constructors call `.validate()` and fail with `IntlError.InvalidDateTime` for impossible dates or out-of-range fields (February 30th, month 13, hour 24, second 60, nanosecond >= 1,000,000,000). Because fields are public, `DateTimeFormatter.format` validates again before formatting.

```blood
assert (try bintl.DateTime.date(2024i32, 2u8, 29u8)).is_ok()  // leap year
assert (try bintl.DateTime.date(2026i32, 2u8, 30u8)).is_err()
assert (try bintl.DateTime.new(2026i32, 1u8, 1u8, 24u8, 0u8, 0u8)).is_err()

let parsed: bintl.DateTime = bintl.DateTime.parse_iso_local("2026-10-27T15:45:30.25")?
assert parsed.nanosecond == 250000000u32
assert (try bintl.DateTime.parse_iso_local("2026-10-27T15:45:30Z")).is_err()
```

`DateTime.parse_iso_local` is the single source of truth shared with `bi18n`.

## DateTimeOptions

`DateTimeOptions` derives `Copy` and `Eq` and has four public fields:

| Field | Type | Meaning |
|---|---|---|
| `date_fields` | `Option<DateFields>` | Which parts of the date; `.None` shows no date |
| `time_precision` | `Option<TimePrecision>` | `.Hour`, `.Minute` or `.Second`; `.None` shows no time |
| `length` | `Length` | `.Short`, `.Medium` (default) or `.Long` |
| `hour_cycle` | `Option<HourCycle>` | Overrides the locale's clock and `-u-hc-` extension |

| Constructor | Shows |
|---|---|
| `DateTimeOptions.date(length)` | Year, month and day |
| `DateTimeOptions.time(length)` | Hours and minutes |
| `DateTimeOptions.date_time(length)` | Both |
| `DateTimeOptions.default()` | `date(.Medium)` |
| `.with_hour_cycle(cycle)` | Copies the options with `hour_cycle` set |

`DateTimeFormatter.new` fails with `IntlError.InvalidOptions` when both `date_fields` and `time_precision` are `.None`.

### Length

`Length` sets `.Short`, `.Medium`, or `.Long` patterns. For `2026-10-27`:

- `en-US`: `10/27/26` (`.Short`), `Oct 27, 2026` (`.Medium`), `October 27, 2026` (`.Long`).
- `de-DE`: `27. Oktober 2026` (`.Long`).
- `hr-HR`: `27. 10. 2026.` (`.Short`), `27. listopada 2026.` (`.Long`).
- `ja-JP`: `2026年10月27日` (`.Long`).

Combine date and time and the locale adds its glue pattern (`Oct 27, 2026, 3:45\u{202f}PM` in `en-US`).

### Date fields

`DateFields` has ten variants: `.Day`, `.MonthDay`, `.YearMonthDay`, `.DayWeekday`, `.MonthDayWeekday`, `.YearMonthDayWeekday`, `.Weekday`, `.Month`, `.YearMonth`, and `.Year`.

```blood
provide { bintl.GregorianCalendar } {
    let m: bintl.DateTime = bintl.DateTime.date(2026i32, 10u8, 27u8)?
    let weekday: bintl.DateTimeOptions = bintl.DateTimeOptions {
        date_fields: .Some(.YearMonthDayWeekday)
        time_precision: .None
        length: .Long
        hour_cycle: .None
    }
    let en: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(bintl.parse_locale("en-US")?, weekday)?
    assert en.format(m)? == "Tuesday, October 27, 2026"

    let year_month: bintl.DateTimeOptions = bintl.DateTimeOptions {
        date_fields: .Some(.YearMonth)
        time_precision: .None
        length: .Long
        hour_cycle: .None
    }
    let ym_fmt: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(bintl.parse_locale("en-US")?, year_month)?
    assert ym_fmt.format(m)? == "October 2026"
}
```

### Time of day

`TimePrecision` is `.Hour` (`3 PM`), `.Minute` (`3:45 PM`), or `.Second` (`3:45:30 PM`).

```blood
provide { bintl.GregorianCalendar } {
    let m: bintl.DateTime = bintl.DateTime.new(2026i32, 10u8, 27u8, 15u8, 45u8, 30u8)?
    let seconds: bintl.DateTimeOptions = bintl.DateTimeOptions {
        date_fields: .None
        time_precision: .Some(.Second)
        length: .Short
        hour_cycle: .None
    }
    let de: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(bintl.parse_locale("de-DE")?, seconds)?
    assert de.format(m)? == "15:45:30"
}
```

Sub-second precision is not rendered, so `nanosecond` does not affect formatted text.

## Hour cycles

The clock comes from the locale (`en-US` uses 12-hour, `de-DE` uses 24-hour), overridden by `-u-hc-` or `.with_hour_cycle(...)` (which wins over the tag):

| `HourCycle` | Clock |
|---|---|
| `.H11` | `0` to `11` with AM/PM (`h11`) |
| `.H12` | `1` to `12` with AM/PM (`h12`) |
| `.H23` | `0` to `23` (`h23`, or `h24` mapped to `.H23`) |

```blood
provide { bintl.GregorianCalendar } {
    let m: bintl.DateTime = bintl.DateTime.new(2026i32, 10u8, 27u8, 15u8, 45u8, 0u8)?
    let en_24: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(
        bintl.parse_locale("en-US")?,
        bintl.DateTimeOptions.time(.Short).with_hour_cycle(.H23),
    )?
    assert en_24.format(m)? == "15:45"

    let de_12: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(
        bintl.parse_locale("de-DE")?,
        bintl.DateTimeOptions.time(.Short).with_hour_cycle(.H12),
    )?
    assert de_12.format(m)? == "3:45\u{202f}PM"
    assert bintl.HourCycle.parse("h24")? == .H23
}
```

`HourCycle.parse` trims and lowercases `"h11"`, `"h12"`, `"h23"`, and `"h24"` (mapping `"h24"` to `.H23`); anything else fails with `IntlError.InvalidOptions`.

## Calendars

Core `bintl` defines `service CalendarSystem default GregorianCalendar`, which formats dates on the Gregorian calendar even for `th-TH` or `fa`. To enable non-Gregorian calendars, add the pure companion package `bintl.calendars` (`caps: []`) and provide `bintl_calendars.NonGregorianCalendars`:

```blood
provide { bintl_calendars.NonGregorianCalendars } {
    let m: bintl.DateTime = bintl.DateTime.new(2026i32, 10u8, 27u8, 15u8, 45u8, 30u8)?

    // Thai defaults to the Buddhist era (2026 + 543 = 2569).
    let th: str = bintl.DateTimeFormatter.new(
        bintl.parse_locale("th-TH")?,
        bintl.DateTimeOptions.date(.Long),
    )?.format(m)?
    assert th.contains("2569")

    // Opt back into Gregorian via -u-ca-gregory.
    let th_greg: str = bintl.DateTimeFormatter.new(
        bintl.parse_locale("th-TH-u-ca-gregory")?,
        bintl.DateTimeOptions.date(.Long),
    )?.format(m)?
    assert th_greg.contains("2026")

    // Explicit Japanese imperial era (令和元 for 2019-05-01).
    let jp: str = bintl.DateTimeFormatter.new(
        bintl.parse_locale("ja-JP-u-ca-japanese")?,
        bintl.DateTimeOptions.date(.Long),
    )?.format(m)?
    assert jp.contains("令和")

    // Explicit Hebrew calendar (Oct 27, 2026 falls in Hebrew year 5787).
    let he: str = bintl.DateTimeFormatter.new(
        bintl.parse_locale("en-US-u-ca-hebrew")?,
        bintl.DateTimeOptions.date(.Long),
    )?.format(m)?
    assert he.contains("5787")
}
```

Supported calendars in `bintl.calendars`:

| Calendar | Default for | `-u-ca-` tag | Helper function |
|---|---|---|---|
| Buddhist | `th` / territory `TH` | `buddhist` | `BUDDHIST_YEAR_OFFSET` (`543i32`) |
| Persian (Solar Hijri) | `fa` / territory `IR` | `persian` | `bintl_calendars.to_persian(y, m, d)` |
| Japanese imperial era | explicit tag | `japanese` | `bintl_calendars.japanese_era(y, m, d)` |
| Hebrew | explicit tag | `hebrew` | `bintl_calendars.to_hebrew(y, m, d)` |

Passing `-u-ca-gregory` or `-u-ca-iso8601` falls straight back to Gregorian formatting.

## From an instant to a wall time

Use `DateTime.from_unix_millis(millis, utc_offset_seconds)` when you already know the UTC offset in seconds east of UTC (`3600i32` for UTC+1):

```blood
let millis: i64 = 1793112330000i64 // 2026-10-27T14:45:30Z
let wall: bintl.DateTime = bintl.DateTime.from_unix_millis(millis, 3600i32)? // UTC+1
assert wall == bintl.DateTime.new(2026i32, 10u8, 27u8, 15u8, 45u8, 30u8)?
assert bintl.DateTime.from_unix_millis(0i64, 0i32)? == bintl.DateTime.date(1970i32, 1u8, 1u8)?
```

Negative timestamps work and preserve millisecond precision in `nanosecond`.

### Time zones

Core `bintl` contains no time zone database (`caps: []`). For IANA zone conversion, add the companion package **`bintl.tz`** (`namespace bintl_tz`, `pkg/bintl_tz`):

```blood
let winter: bintl.DateTime = bintl_tz.from_instant("2026-11-02T09:30:00Z", "Europe/Zagreb")?
assert (winter.hour, winter.minute) == (10u8, 30u8) // CET (UTC+1)

let summer: bintl.DateTime = bintl_tz.from_instant("2026-07-01T09:30:00Z", "Europe/Zagreb")?
assert (summer.hour, summer.minute) == (11u8, 30u8) // CEST (UTC+2)

let tokyo: bintl.DateTime = bintl_tz.from_unix_millis_in(0i64, "Asia/Tokyo")?
assert (tokyo.hour, tokyo.minute) == (9u8, 0u8)
```

`bintl.tz` embeds 16 RFC 8536 TZif v2 blobs in `data_tzif.blood` (`America/Chicago`, `America/Denver`, `America/Los_Angeles`, `America/New_York`, `Asia/Kolkata`, `Asia/Shanghai`, `Asia/Tokyo`, `Australia/Sydney`, `Etc/UTC`, `Europe/Berlin`, `Europe/London`, `Europe/Paris`, `Europe/Vienna`, `Europe/Zagreb`, `Europe/Zurich`, `UTC`). It declares `caps: [.Fs]` in `package.blood` because Blood's `time` package manifest requires it, while `from_instant` and `from_unix_millis_in` stay pure over the embedded blobs (no disk reads).

:::warning Offset at the instant, not offset now
Always pass the instant to `bintl_tz.from_instant` or `bintl_tz.from_unix_millis_in` (or compute the offset for that specific instant) so daylight saving transitions shift accurately.
:::

## Ranges

`DateRangeFormatter` formats both ends using `DateTimeFormatter` and joins them with the locale's range separator. When both ends format identically, it returns just one copy:

```blood
provide { bintl.GregorianCalendar } {
    let start: bintl.DateTime = bintl.DateTime.date(2026i32, 10u8, 27u8)?
    let end: bintl.DateTime = bintl.DateTime.date(2026i32, 10u8, 30u8)?

    let en: bintl.DateRangeFormatter = bintl.DateRangeFormatter.new(
        bintl.parse_locale("en-US")?,
        bintl.DateTimeOptions.date(.Medium),
    )?
    assert en.format(start, end)? == "Oct 27, 2026\u{2009}–\u{2009}Oct 30, 2026"

    let ja: bintl.DateRangeFormatter = bintl.DateRangeFormatter.new(
        bintl.parse_locale("ja")?,
        bintl.DateTimeOptions.date(.Medium),
    )?
    assert ja.format(start, end)? == "2026/10/27～2026/10/30"

    // Identical formatted ends collapse to one value.
    assert en.format(start, bintl.DateTime.new(2026i32, 10u8, 27u8, 18u8, 0u8, 0u8)?)? == "Oct 27, 2026"
}
```

Separators come from `data_datetime.blood`: `～` (`ja`), `—` (`ru`), `至` (`zh`), and `\u{2009}–\u{2009}` by default.

## Reference

| Item | Description |
|---|---|
| `DateTimeFormatter.new(locale, options) -> DateTimeFormatter fails { IntlError }` | Rejects empty options (`date_fields` and `time_precision` both `.None`). |
| `DateTimeFormatter.format(value) -> str needs { CalendarSystem } fails { IntlError }` | Validates `value` and formats with the provided `CalendarSystem` layer. |
| `DateRangeFormatter.new(locale, options)`, `.format(start, end)` | Formats both ends whole with the locale's separator. |
| `service CalendarSystem default GregorianCalendar` | Pluggable calendar seam (`GregorianCalendar` or `bintl_calendars.NonGregorianCalendars`). |
| `DateFields` | `.Day`, `.MonthDay`, `.YearMonthDay`, `.DayWeekday`, `.MonthDayWeekday`, `.YearMonthDayWeekday`, `.Weekday`, `.Month`, `.YearMonth`, `.Year`. |
| `Length` | `.Short`, `.Medium`, `.Long`. |
| `TimePrecision` | `.Hour`, `.Minute`, `.Second`. |
| `HourCycle` | `.H11`, `.H12`, `.H23` (`HourCycle.parse` maps `"h24"` to `.H23`). |
| `bintl_tz.from_instant`, `from_unix_millis_in` | Converts RFC 3339 instants or Unix millis using the 16 embedded TZif v2 zones. |

## Next

[Sorting](./collation.md) covers UCA collation, and [Cookbook](./cookbook.md) puts numbers, plurals, dates and time zones together.
