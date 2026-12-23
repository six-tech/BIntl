# BIntl

[![CI](https://github.com/six-tech/BIntl/actions/workflows/ci.yml/badge.svg)](https://github.com/six-tech/BIntl/actions/workflows/ci.yml)

Pure-Blood CLDR/UCA internationalization workspace, ported from `dXn.Intl v0.1.2` (`2f62d6bd`) with zero `unsafe` and zero runtime host capabilities (`caps: []`).

Documentation: https://six-tech.github.io/BIntl/

## Workspace Packages

| Package | Path | Role |
| --- | --- | --- |
| `bintl` | `pkg/bintl` | Core locale, exact decimal `Number`, plurals, compact, 96 units, relative time, lists, display names, collation, Gregorian datetime & ranges (`caps: []`) |
| `bintl.calendars` | `pkg/bintl_calendars` | Opt-in non-Gregorian CLDR calendars (`layer NonGregorianCalendars: bintl.CalendarSystem`) |
| `bintl.tz` | `pkg/bintl_tz` | Opt-in IANA time zone conversion (`from_instant`, `from_unix_millis_in`) via Blood `time` (`caps: [.Fs]` per `time` manifest; pure `TimeZone.parse` over embedded `data_tzif.blood`) |

## Data Generation

Static CLDR/UCA/calendar tables (and sibling `Bi18n`'s NFC tables) are generated deterministically offline by:

```sh
python tools/gen_data.py
```

## Verification

```sh
blood check
blood lint
blood test --release --all-reaching
```

## Release Dependency Example

```blood
Dep {
    name: "bintl"
    source: .Git { url: "https://github.com/six-tech/BIntl", tag: "v0.1.2", path: "pkg/bintl" }
}
```
