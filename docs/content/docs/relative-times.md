---
title: Relative times
description: RelativeTimeFormatter for "in 3 days", "2 hours ago" and "yesterday", in every unit from seconds to years, with long, short and narrow styles.
group: Formatting
order: 55
---

`RelativeTimeFormatter` writes a time relative to now in one unit. A non-negative value is in the future; a negative value (including `-0`) is in the past.

```blood
let en: bintl.Locale = bintl.parse_locale("en")?
let days: bintl.RelativeTimeFormatter = bintl.RelativeTimeFormatter.new(
    en,
    .Day,
    bintl.RelativeTimeOptions.default(),
)?
assert days.format(bintl.Number.from_i64(3i64)) == "in 3 days"
assert days.format(bintl.Number.from_i64(-1i64)) == "1 day ago"

let words: bintl.RelativeTimeFormatter = bintl.RelativeTimeFormatter.new(
    en,
    .Day,
    bintl.RelativeTimeOptions.auto(.Long),
)?
assert words.format(bintl.Number.from_i64(-1i64)) == "yesterday"
assert words.format(bintl.Number.from_i64(0i64)) == "today"
assert words.format(bintl.Number.from_i64(2i64)) == "in 2 days"
```

| Option | Does |
|---|---|
| `style` | `.Long` ("in 3 months", default), `.Short` ("in 3 mo."), or `.Narrow`. |
| `numeric` | `.Always` ("in 1 day", default) or `.Auto`: uses nearby words where the locale has one (`"tomorrow"`, `"yesterday"`, `"now"`, German `"vorgestern"`). |

The units are `.Second`, `.Minute`, `.Hour`, `.Day`, `.Week`, `.Month`, `.Quarter` and `.Year`. Picking the unit for a difference is up to your app: compare day numbers for days (see [Cookbook](./cookbook.md#today-and-yesterday)). Because the input is a `Number`, fractional values like `1.5` work and drive the locale's plural category, and `-u-nu-` numbering systems are honored.

Next: [Lists and names](./lists-and-names.md).
