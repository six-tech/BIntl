---
title: Platforms
description: Pure-Blood capability isolation, generated CLDR/UCA/TZif data tables, CI targets, and companion package layout.
group: Reference
order: 90
---

`bintl` and `bintl.calendars` are pure Blood (`caps: []`) with zero `unsafe` code, zero host dependencies, and zero external C libraries. They open no files, read no environment variables, query no clock, and spawn no threads. Every static table is generated deterministically offline into `.blood` source files by `tools/gen_data.py`.

## Targets and CI

GitHub Actions (`.github/workflows/ci.yml`) runs on every push and pull request across:

- `ubuntu-24.04`
- `macos-15`

With Blood `v0.0.19`, CI executes:

```bash
blood pkg fetch
blood check
blood lint
blood test --all-reaching
blood test --release --all-reaching
```

## Packages and capabilities

| Package | Path | `caps` | Dependencies |
|---|---|---|---|
| `bintl` | `pkg/bintl` | `[]` | none |
| `bintl.calendars` | `pkg/bintl_calendars` | `[]` | `bintl` |
| `bintl.tz` | `pkg/bintl_tz` | `[.Fs]` | `bintl`, `time` (`source: .Blood`, `caps: [.Fs]`) |

`bintl.tz` declares `caps: [.Fs]` only because Blood's `pkg/time` manifest requires it. At runtime, `from_instant` and `from_unix_millis_in` call `time.TimeZone.parse` exclusively against the 16 embedded RFC 8536 TZif v2 blobs in `data_tzif.blood` — no zoneinfo files are read from disk.

## Data generation

All CLDR, UCA, calendar, and TZif v2 data files (`data_locales.blood`, `data_numbers.blood`, `data_units.blood`, `data_datetime.blood`, `data_collation.blood`, `data_calendars.blood`, `data_tzif.blood`) are generated deterministically offline by:

```bash
python tools/gen_data.py
```

The same generator script also produces the NFC Unicode tables for the sibling [`Bi18n`](https://six-tech.github.io/Bi18n/) repository.

## What the caller supplies

| Input | Where it comes from | See |
|---|---|---|
| User locale tag | App setting, `std.sys.Env.var("LANG")`, HTTP `Accept-Language` | [Locales](./locales.md#accept-language-and-the-system-locale) |
| Current timestamp | Caller clock / network payload | [Dates and times](./dates-and-times.md#from-an-instant-to-a-wall-time) |
| Offset or IANA zone | Fixed offset (`DateTime.from_unix_millis`) or zone name (`bintl_tz.from_instant`) | [Dates and times](./dates-and-times.md#time-zones) |

Because nothing reads global host state, tests run identically across machines with fixed inputs.

## Next

[Limitations](./limitations.md) covers what is left out. [Releases](./releasing.md) explains how git tags are verified and published.
