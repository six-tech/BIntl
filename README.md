# BIntl

[![CI](https://github.com/six-tech/BIntl/actions/workflows/ci.yml/badge.svg)](https://github.com/six-tech/BIntl/actions/workflows/ci.yml)

Pure-Blood CLDR 49, UCA, IANA TZDB, and ECMA-402 internationalization workspace with zero `unsafe`, zero C FFI, and a lean core + modular addon architecture designed for Web/Wasm binary size and desktop/server completeness.

Documentation: https://six-tech.github.io/BIntl/

## Workspace Packages

Apps depend only on `bintl` for lean ~30-locale Web/Wasm builds and opt into heavier addons via Blood's compile-time `service` / `layer` / `provide` seams — unreferenced addons link **0 bytes** into core binaries.

| Package | Path | Capabilities | Role |
| --- | --- | --- | --- |
| `bintl` | `pkg/bintl` | `caps: []` | Lean core locale parsing, exact decimal `Number`, plurals, compact, 96 units, relative time, lists, display names, collation, Gregorian datetime & ranges, and pluggable `LocaleDataProvider` / `TimeZoneProvider` / `CalendarSystem` seams (`BIntlCore`) |
| `bintl.calendars` | `pkg/bintl_calendars` | `caps: []` | All 16 ECMA-402 non-Gregorian calendars (`buddhist`, `japanese`, `hebrew`, `persian`, `iso8601`, `gregory`, `roc`, `coptic`, `ethiopic`, `ethioaa`, `indian`, `islamic-civil`, `islamic-tbla`, `islamic-umalqura`, `chinese`, `dangi`) via `layer NonGregorianCalendars: bintl.CalendarSystem` |
| `bintl.tz` | `pkg/bintl_tz` | `caps: [.Fs]` | Lean 16-zone POSIX time zone addon (`TimeZoneProvider.Core16`, `TimeZoneProvider.FromBlobs`, fixed offsets & `Etc/GMT±*`) |
| `bintl.tz_full` | `pkg/bintl_tz_full` | `caps: [.Fs, .Env]` | Complete chunked-Zstd IANA TZDB (~419 canonical zones + aliases, historical DST), CLDR `windowsZones`, `TimeZoneProvider.IanaFull` (`needs {}`, Wasm32-clean), and `TimeZoneProvider.SystemWithFallback` |
| `bintl.locales_full` | `pkg/bintl_locales_full` | `caps: []` | Compressed ~150-locale CLDR 49 parent-delta TLV data pack in 2 chunked Zstd streams (core formatting + scoped `DisplayNames`), `LocaleDataProvider.Full`, and `LocaleDataProvider.FromPack` for custom app subsets |
| `bintl.ecma402` | `pkg/bintl_ecma402` | `caps: []` | Full ECMA-402 JS `Intl.*` engine (`NumberFormat`, `DateTimeFormat`, `RelativeTimeFormat`, `ListFormat`, `PluralRules`, `DisplayNames`, `Collator`, `IntlLocale`, `DurationFormat`, UAX #29 `Segmenter`, 78 numbering systems) consuming core seams with zero direct dependency on data addons |

## Modular Provider Seams

Core `pkg/bintl` exposes three `pub shareable service` seams and a lean default bundle `BIntlCore`:

- **`bintl.BIntlCore`** = `{ GregorianCalendar, LocaleDataProvider.Core, TimeZoneProvider.Utc }` — default lean bundle for ~30 core locales, Gregorian calendar, and UTC/fixed offsets.
- **`bintl.LocaleDataProvider`** — swap `LocaleDataProvider.Core` (~30 locales) with `bintl_locales_full.LocaleDataProvider.Full` (~150 CLDR 49 locales) or `bintl_locales_full.LocaleDataProvider.FromPack(pack_bytes)`.
- **`bintl.TimeZoneProvider`** — swap `TimeZoneProvider.Utc` with `bintl_tz.TimeZoneProvider.Core16`, `bintl_tz.TimeZoneProvider.FromBlobs(blobs)`, `bintl_tz_full.TimeZoneProvider.IanaFull`, or `bintl_tz_full.TimeZoneProvider.SystemWithFallback(local_zone)`.
- **`bintl.CalendarSystem`** — swap `GregorianCalendar` with `bintl_calendars.NonGregorianCalendars` for all 16 ECMA-402 calendars (`format_calendar_date` and `project_calendar_date`).

```blood
provide {
    bintl_calendars.NonGregorianCalendars,
    bintl_tz_full.TimeZoneProvider.IanaFull,
    bintl_locales_full.LocaleDataProvider.Full,
} {
    let loc = bintl.parse_locale("en-US")?
    let fmt = bintl_ecma402.EcmaDateTimeFormat.new(loc, bintl_ecma402.EcmaDateTimeOptions {
        time_zone: .Some("America/New_York")
        date_style: .Some(.Medium)
        time_style: .Some(.Short)
    })?
    let _ = fmt.format(1_784_125_845_123.0)?
}
```

## Offline Data Generators

All static CLDR, UCA, IANA TZDB, calendar, and UAX #29 tables are generated deterministically offline into `.blood` modules:

| Script | Target Package | Output |
| --- | --- | --- |
| `python tools/gen_data.py` | `pkg/bintl` | Core ~30-locale CLDR/UCA tables |
| `python tools/gen_calendars.py` | `pkg/bintl_calendars` | Bit-packed Umm al-Qura (`1300–1600 AH`) and Chinese/Dangi (`1900–2100`) calendar tables |
| `python tools/gen_tz.py` | `pkg/bintl_tz_full` | Chunked Zstd L19 IANA TZDB (`data_tzdb.blood`) and CLDR `windowsZones` (`data_windows_zones.blood`) |
| `python tools/gen_cldr.py` | `pkg/bintl_locales_full` | ~150-locale CLDR 49 parent-delta TLV Zstd pack (`data_locales_full.blood`) |
| `python tools/gen_ecma402.py` | `pkg/bintl_ecma402` | Zstd-compressed CLDR `likelySubtags`/locale-info (`data_locale_info.blood`) and UAX #29 Word/Sentence tries (`data_segmenter.blood`) |

## Verification

```sh
blood check
blood lint
blood test --release --all-reaching
python tools/check_core_size.py
```

## Release Dependency Example

```blood
Dep {
    name: "bintl"
    source: .Git { url: "https://github.com/six-tech/BIntl", tag: "v0.1.2", path: "pkg/bintl" }
}
```
