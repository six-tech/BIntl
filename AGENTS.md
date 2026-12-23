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
  - Keep `bintl` and `bintl.calendars` strictly `caps: []` (zero host effects in `src/`). `bintl.tz` allows `caps: [.Fs]` (required by Blood's `time` `0.1.0` manifest; `TimeZone.parse` queries stay pure and use embedded `data_tzif.blood` on Windows/offline).
  - Run `blood --db .blood/worker-<name> ...` from the dev-only parent `../workspace.blood` when working across `BIntl` + `Bi18n`, or standalone inside `BIntl` (default batch discovery is used — omit `batches:` from member `package.blood` manifests).
  - Prefix cross-file test assertion helpers with `assert_`, `expect_`, `check_`, or `verify_`.

## Workspace & Module Map

- `workspace.blood` — groups `pkg/bintl`, `pkg/bintl_calendars`, `pkg/bintl_tz`.
- `tools/gen_data.py` — deterministic offline generator emitting pure-Blood CLDR/UCA/calendar/NFC tables (`pkg/bintl/src/data_*.blood`, `pkg/bintl_calendars/src/data_calendars.blood`, and `../Bi18n/pkg/bi18n_nfc/src/data_nfc.blood`).
- `pkg/bintl` (`namespace bintl`, `caps: []`):
  - `src/data_locales.blood` — likely subtags, RTL scripts, parent fallbacks (generated)
  - `src/data_numbers.blood` — decimal/percent/currency patterns, numbering system digits, ISO 4217 metadata, compact patterns (generated)
  - `src/data_units.blood` — all 96 CLDR unit IDs × 3 widths × plural forms across major locales (generated)
  - `src/data_datetime.blood` — Gregorian month/weekday/day-period/skeleton/glue/range patterns, relative time, lists, display names (generated)
  - `src/data_collation.blood` — UCA base weights + `hr`, `de`, `de-u-co-phonebk`, `sv`, `en` tailorings (generated)
  - Planned Wave 1–2 modules: `error`, `locale`, `number`, `plural`, `compact`, `unit`, `relative`, `list`, `display_names`, `collation`, `datetime`
- `pkg/bintl_calendars` (`namespace bintl_calendars`, `caps: []`):
  - `src/data_calendars.blood` — Buddhist, Japanese eras (incl. Reiwa), Hebrew calendar names & data (generated)
  - Planned Wave 2 module: `calendars` (`layer NonGregorianCalendars: bintl.CalendarSystem`)
- `pkg/bintl_tz` (`namespace bintl_tz`, `caps: [.Fs]`, dep `time` `.Blood`):
  - `src/data_tzif.blood` — embedded RFC 8536 TZif v2 blobs with POSIX TZ footers for 16 core IANA zones (generated)
  - Planned Wave 2 module: `tz` (`from_instant`, `from_unix_millis_in`)

## Verification Standard

- Upstream reference: `dXn.Intl v0.1.2` (commit `2f62d6bd`).
- Every upstream test (63 tests across 12 files + 13 doctests) must pass 100% under `blood test --release --all-reaching`.
- Never weaken assertions, skip failing cases, or hardcode test answers.

## Releases (BloodyRelease)

`BloodyRelease` is in effect for releases, configured by `bloody-release.toml` (all 3 packages share `version_group = "bintl"` and a single `vX.Y.Z` tag owned by `bintl`; existing `.github/workflows/release.yml` publishes GitHub Releases, so `git_release_enable = false`).

- **Use Conventional Commits** (`feat:`, `fix:`, `perf:`, `feat!:`). **Do not manually bump `package.blood` versions, edit `CHANGELOG.md` release headers, or push `v*.*.*` tags by hand** — let `bloody-release` drive them.
- **Install CLI:** download `bloody-release-{linux-x86_64,macos-arm64,windows-x86_64.exe}` from https://github.com/six-tech/BloodyRelease/releases/latest (or build from `../BloodyRelease` via `blood build --opt 3 pkg/bloody_cli -o target/bloody-release`).
- **Standard commands (run from repo root):**
  - Preview next bump & tags: `bloody-release update --manifest-path workspace.blood --dry-run -o json`
  - Apply version bumps & `CHANGELOG.md`: `bloody-release update --manifest-path workspace.blood`
  - Open/update Release PR: `bloody-release release-pr --manifest-path workspace.blood --git-token "$GIT_TOKEN"`
  - Preview/create release tag (`verify_check`, `verify_lint`, `verify_test` enabled): `bloody-release release --manifest-path workspace.blood --dry-run` (drop `--dry-run` and pass `--git-token "$GIT_TOKEN"` to tag & push)
  - Explicit version override across all 3 packages: `bloody-release set-version <version> --manifest-path workspace.blood`
  - Note: a tag pushed with default `GITHUB_TOKEN` will not trigger downstream `.github/workflows/release.yml`; use a PAT or GitHub App token when automating CI tag pushes.
