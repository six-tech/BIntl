# BIntl — Agent Rules & Architecture

Pure-Blood port of [dXn.Intl v0.1.2](https://github.com/dXnSix/dXn.Intl) (CLDR/UCA locale negotiation, exact decimal numbers, plurals, compact notation, 96 units, relative time, lists, display names, collation, Gregorian datetime/ranges, opt-in non-Gregorian calendars, and opt-in IANA time zones).

## Mandatory Blood Skill Rule

**ALWAYS load and follow the Blood and BloodPort skills before writing, editing, or debugging ANY `.blood` or `package.blood` file:**
- Load the installed `blood` skill (`blood/SKILL.md`) and `bloodport` skill (`bloodport/SKILL.md`).
- Consult `blood/references/language.md`, `errors.md`, and `traps.md` when hitting syntax, ownership, or diagnostic questions.
- Use the native `blood` CLI:
  - `blood guide <topic>` (`std`, `language`, `ownership`, `effects`, `packages`, `traps`)
  - `blood map --sig pkg/bintl/src/` / `blood show --docs <sym>`
  - Inner loop: `blood --db .blood/worker-<name> test -k '<pat>' <file>` (always use an isolated `--db` per parallel worker; default `.blood/store` for final verification)
  - Finish gate: `blood check` and `blood lint` must pass with **0 errors / 0 findings** and **0 failing tests**.

## Blood Language Rules (Never Violate)

- **Visibility:** Always write explicit `pub` on exported items/fields and `priv` on internal items/fields. Never leave new definitions bare.
- **Idiomatic Blood:**
  - `let i: u64 = 0; i += 1` (never `let mut`).
  - `@derive(Copy, Eq)` on plain value structs/enums (never `copy struct`).
  - `f(mut x)` / `f(move x)` explicit at call sites (dot-call `mut` is automatic).
  - Trailing `needs { ... } fails { ... }` AFTER `-> ReturnType`.
  - `.Some(x)`, `.None`, `.Ok(x)`, `.Err(e)` (never `Option.Some { value: x }`).
  - `//` and `///` comments ONLY (`/* */` is a syntax error).
  - No `as` casts — use `.to_u64()`, `.to_i64()`, `.to_u32()`, `.to_u8()`, `.to_f64()`, etc.
  - No `unsafe` anywhere in `.blood`.
  - No operator overloading on structs — use `.add()`, `.sub()`, `.mul()`, etc.
  - No associated types on traits — use concrete types or `service` seams.
  - No unrefined `type` aliases.
  - Second-class closures only (pass inline as call args, never store in locals/fields).
  - Omit trailing `;` unless separating two statements on one line.
  - Reserved keywords: never name fields, params, or methods `region` or `recur` (use `territory` and `loop (..)`).
  - Never call `str.clear()` in pure code/tests (use `let s: str = ""` or `std.bytes.Bytes`).
  - Always decode UTF-8 via `std.text.decode_char` (never slice `s[a..b]` across char boundaries).
  - Preserve exact CLDR NBSP (`\u{a0}`) and NNBSP (`\u{202f}`).
  - In `tests/`, use `provide { std.sys.SystemFs, std.sys.SystemStdio }` (or `std.sys.Host`) when reading fixtures from disk.
  - Use `std.mem.take` / `std.mem.replace` / `Vec.replace` / `Vec.take` instead of moving out of index places.
  - Keep `bintl`, `bintl.calendars`, `bintl.locales_full`, and `bintl.ecma402` strictly `caps: []` (zero runtime host effects in `src/`; `bintl.ecma402` keeps runtime `deps: [bintl, nfd]` only and isolates addons in `test_deps` with `test_caps: [.Fs, .Env, .Stdio]`). `bintl.tz` allows `caps: [.Fs]` and `bintl.tz_full` allows `caps: [.Fs, .Env]`.
  - **Core provider rule:** Core `pkg/bintl` constructors/lookups route through `LocaleDataProvider` (keeping `NumberFormatter.format` `needs {}`), `DateTime.from_{unix_millis,instant}_in_zone` route through `TimeZoneProvider`, and tests wire `provide { BIntlCore }` (or addon layers). Keep `pkg/bintl` free of `pkg/time` and addon dependencies.
  - Run `blood --db .blood/worker-<name> ...` from the dev-only parent `../workspace.blood` when working across `BIntl` + `Bi18n`, or standalone inside `BIntl` (default batch discovery is used — omit `batches:` from member `package.blood` manifests).
  - Prefix cross-file test assertion helpers with `assert_`, `expect_`, `check_`, or `verify_`.

## Workspace & Module Map

- `workspace.blood` — groups 6 Blood `0.0.22+` packages: `pkg/bintl`, `pkg/bintl_calendars`, `pkg/bintl_tz`, `pkg/bintl_tz_full`, `pkg/bintl_locales_full`, `pkg/bintl_ecma402`.
- Offline generators (`tools/gen_*.py`):
  - `tools/gen_data.py` — Core30 CLDR/UCA/calendar/NFC tables (`pkg/bintl/src/data_*.blood`, `pkg/bintl_calendars/src/data_calendars.blood`, `../Bi18n/pkg/bi18n_nfc/src/data_nfc.blood`).
  - `tools/gen_calendars.py` — Umm al-Qura + Chinese/Dangi bit-packed tables.
  - `tools/gen_tz.py` — Zstd L19 IANA TZDB + `windowsZones`.
  - `tools/gen_cldr.py` — 152-locale 2-stream Zstd TLV + `--emit-pack`. *(Node 24 V8 probing rules: probe base currency patterns with `currencyDisplay: 'narrowSymbol'` to avoid baking letter-`currencySpacing` NBSP; extract singular `one` currency names with `minimumFractionDigits: 0, maximumFractionDigits: 0`; avoid `Intl.DateTimeFormat('gd-u-nu-latn', ...).formatToParts()` on Node 24.9.0 which crashes V8 — use `.format()`.)*
  - `tools/gen_ecma402.py` — Zstd `likelySubtags` + UAX #29 Word/Sentence tries.
- `pkg/bintl` (`namespace bintl`, `caps: []`, `deps: []`): Core30 data + `LocaleDataProvider`, `TimeZoneProvider` (`ZoneOffsetInfo`), `shareable CalendarSystem`, `pub bundle BIntlCore`, `Locale.base_tag()`, and `error`, `locale`, `number`, `plural`, `compact`, `unit`, `relative`, `list`, `display_names`, `collation`, `datetime`.
- `pkg/bintl_calendars` (`namespace bintl_calendars`, `caps: []`): 16 ECMA-402 calendars (`layer NonGregorianCalendars: bintl.CalendarSystem`).
- `pkg/bintl_tz` (`namespace bintl_tz`, `caps: [.Fs]`, dep `time` `.Blood`): 16 core IANA zones + `Core16`/`FromBlobs`/fixed-offset (`U+2212`)/POSIX-inverted `Etc/GMT±*`.
- `pkg/bintl_tz_full` (`namespace bintl_tz_full`, `caps: [.Fs, .Env]`): chunked Zstd L19 full IANA TZDB (`IanaFull`), `supported_time_zones()`, `windows_tz_to_iana()`, `detect_system_time_zone()` + `SystemWithFallback`.
- `pkg/bintl_locales_full` (`namespace bintl_locales_full`, `caps: []`): 152 CLDR 49 locales in 2 Zstd L19 parent-delta TLV streams + 109-unit union (`Full`, `FromPack`).
- `pkg/bintl_ecma402` (`namespace bintl_ecma402`, `caps: []`, runtime `deps: [bintl, nfd]` via pinned `tedin7/blood-nfd@v0.3.0`, addons in `test_deps`): full 10-API ECMA-402 `Intl.*` parity.

## Verification Standard

- Upstream reference: `dXn.Intl v0.1.2` (commit `2f62d6bd`) + Node 24 V8 `Intl.*` differential parity.
- Gate: `blood check`, `blood lint --json` (`0` findings), `blood test --release --all-reaching` (`140/140` passing), and `python tools/check_core_size.py` (verifies `caps: []`, zero `allow_ffi`/`unsafe`/`nsh`/`btinto`, and `pkg/bintl` native + `wasm32` core DCE size delta with `0 B` addon linkage).
- Never weaken assertions, skip failing cases, or hardcode test answers.

## Releases (BloodyRelease)

`BloodyRelease` is in effect for releases, configured by `bloody-release.toml` (all 6 packages share `version_group = "bintl"` and a single `vX.Y.Z` tag owned by `bintl`; existing `.github/workflows/release.yml` publishes GitHub Releases, so `git_release_enable = false`).

- **Use Conventional Commits** (`feat:`, `fix:`, `perf:`, `feat!:`). **Do not manually bump `package.blood` versions, edit `CHANGELOG.md` release headers, or push `v*.*.*` tags by hand** — let `bloody-release` drive them.
- **Install CLI:** download `bloody-release-{linux-x86_64,macos-arm64,windows-x86_64.exe}` from https://github.com/six-tech/BloodyRelease/releases/latest (or build from `../BloodyRelease` via `blood build --opt 3 pkg/bloody_cli -o target/bloody-release`).
- **Standard commands (run from repo root):**
  - Preview next bump & tags: `bloody-release update --manifest-path workspace.blood --dry-run -o json`
  - Apply version bumps & `CHANGELOG.md`: `bloody-release update --manifest-path workspace.blood`
  - Open/update Release PR: `bloody-release release-pr --manifest-path workspace.blood --git-token "$GIT_TOKEN"`
  - Preview/create release tag (`verify_check`, `verify_lint`, `verify_test` enabled): `bloody-release release --manifest-path workspace.blood --dry-run` (drop `--dry-run` and pass `--git-token "$GIT_TOKEN"` to tag & push)
  - Explicit version override across all 6 packages: `bloody-release set-version <version> --manifest-path workspace.blood`
  - Note: a tag pushed with default `GITHUB_TOKEN` will not trigger downstream `.github/workflows/release.yml`; use a PAT or GitHub App token when automating CI tag pushes.
