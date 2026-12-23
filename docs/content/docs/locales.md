---
title: Locales
description: Read BCP 47 and POSIX language tags, pick the best available locale for a user's preferences with negotiate, and ask a locale for its writing direction.
group: Start
order: 20
---

A `Locale` says which language, script and territory to format for, plus the user's Unicode preferences (clock, calendar, digits, collation). Every formatter takes one. You get it from a tag with `parse_locale`, and from a list of the user's preferences with `negotiate`.

## Reading a tag

```blood
assert bintl.parse_locale("en-US")?.to_str() == "en-US"
assert bintl.parse_locale("sr-Latn-RS")?.to_str() == "sr-Latn-RS"
assert bintl.parse_locale("de-CH-u-nu-latn")?.to_str() == "de-CH-u-nu-latn"
assert (try bintl.parse_locale("not a tag")).is_err()
```

`parse_locale` reads BCP 47 tags: language, optional script, territory (2-letter region or 3-digit UN M.49 code) and variants, then Unicode extensions after `-u-`. Case is normalized (`EN-us` reads as `en-US`), surrounding whitespace is trimmed, and `-u-` extension keys are sorted canonically:

```blood
let ext: bintl.Locale = bintl.parse_locale("de-CH-u-nu-latn-hc-h23")?
assert ext.to_str() == "de-CH-u-hc-h23-nu-latn"
assert ext.u_extension("hc") == .Some("h23")
assert ext.u_extension("nu") == .Some("latn")
assert ext.u_extension("ca") == .None

let flag: bintl.Locale = bintl.parse_locale("en-u-kn-true")?
assert flag.to_str() == "en-u-kn"
```

`Locale` is a plain struct with public fields:

| Field | Type | Notes |
|---|---|---|
| `language` | `str` | Lowercase language subtag (`"en"`, `"sr"`, `"zh"`) |
| `script` | `Option<str>` | Title-cased 4-letter script (`"Latn"`, `"Cyrl"`, `"Hant"`) |
| `territory` | `Option<str>` | Uppercase 2-letter region or 3-digit UN M.49 (`"US"`, `"419"`) |
| `u_extensions` | `Vec<(str, str)>` | Sorted canonical `(key, value)` pairs; `"true"` is normalized to `""` |

Use `loc.u_extension(key)` to look up an extension value and `loc.to_str()` (or `std.Show`) for canonical BCP 47 text. (The field is named `territory` because `region` is a reserved keyword in Blood.)

### POSIX tags

Platforms report locales as `en_US.UTF-8` or `sr_RS@latin`. `parse_locale` accepts them: underscores become hyphens, and everything from the first `.` or `@` on is dropped.

| Input | Result |
|---|---|
| `en_US` | `en-US` |
| `pt_BR.UTF-8` | `pt-BR` |
| `zh_Hant_TW.UTF-8` | `zh-Hant-TW` |
| `en_US.UTF-8@euro` | `en-US` |
| `sr_RS@latin` | `sr-RS` |
| `C`, `POSIX`, empty text | error (`InvalidLocale`) |

:::warning A POSIX modifier is dropped, not translated
`sr_RS@latin` means Serbian in the Latin script, but the `@latin` modifier is discarded, so the result is `sr-RS`, which CLDR writes in Cyrillic. If your platform can report such modifiers, map them yourself (`sr-Latn-RS`). The `C` and `POSIX` locales are not language tags; treat the error as "no preference" and use your default.
:::

### Unicode extensions

Extensions after `-u-` carry the user's preferences, and the formatters honor them:

| Extension | Effect | Page |
|---|---|---|
| `-u-nu-latn` | Numbering system: `ar-EG` shows `١٢`, `ar-EG-u-nu-latn` shows `12` | [Numbers](./numbers.md) |
| `-u-hc-h12`, `-u-hc-h23` | Clock for times of day | [Dates and times](./dates-and-times.md#hour-cycles) |
| `-u-ca-gregory`, `-u-ca-japanese`, `-u-ca-hebrew`, `-u-ca-buddhist`, `-u-ca-persian` | Calendar when `bintl_calendars.NonGregorianCalendars` is provided | [Dates and times](./dates-and-times.md#calendars) |
| `-u-co-phonebk`, `-u-kn`, `-u-kf-upper` | Collation tailoring, numeric sorting, case-first order | [Sorting](./collation.md) |

## Choosing a locale

`negotiate` takes the user's preferred locales in order, the locales your app supports, and a default. It returns the best match from `available`, or the default.

```blood
let available: [bintl.Locale; 3] = [
    bintl.parse_locale("en")?,
    bintl.parse_locale("de")?,
    bintl.parse_locale("hr")?,
]
let default_loc: bintl.Locale = available[0u64]

let r1: [bintl.Locale; 1] = [bintl.parse_locale("de-AT")?]
assert bintl.negotiate(r1, available, default_loc).to_str() == "de"

let r2: [bintl.Locale; 2] = [bintl.parse_locale("fr")?, bintl.parse_locale("hr-BA")?]
assert bintl.negotiate(r2, available, default_loc).to_str() == "hr"

let r3: [bintl.Locale; 1] = [bintl.parse_locale("ja")?]
assert bintl.negotiate(r3, available, default_loc).to_str() == "en"

let empty: [bintl.Locale; 0] = []
assert bintl.negotiate(empty, available, default_loc).to_str() == "en"
```

Each requested locale is tried before the next one, along CLDR's parent-locale fallback chain (`de-AT` then `de`, `zh-TW` then `zh-Hant`). An available locale matches a step when its language and likely script match and, if the step still names a territory, its territory matches too.

### Territories

At a step without a territory, an available locale without a territory is preferred; otherwise any territory of that language matches. So a user asking for `fr-FR` gets `fr-CA` over your default when `fr-CA` is all you have:

```blood
let available: [bintl.Locale; 3] = [
    bintl.parse_locale("en")?,
    bintl.parse_locale("de")?,
    bintl.parse_locale("fr-CA")?,
]
let best: bintl.Locale = bintl.negotiate([bintl.parse_locale("fr-FR")?], available, available[0u64])
assert best.to_str() == "fr-CA"

let regional: [bintl.Locale; 2] = [bintl.parse_locale("pt-PT")?, bintl.parse_locale("pt")?]
let best_pt: bintl.Locale = bintl.negotiate([bintl.parse_locale("pt-BR")?], regional, available[0u64])
assert best_pt.to_str() == "pt" // territory-less locale wins over pt-PT
```

### Scripts must match

Serbian is written in Cyrillic and Latin, Chinese in Simplified and Traditional. A script mismatch is not a match, because the user could not read it:

| Requested | Available | Result |
|---|---|---|
| `sr-Latn` | `sr`, `en` | `en` (`sr` is Cyrillic) |
| `sr-Cyrl-RS` | `sr`, `en` | `sr` |
| `zh-TW` | `zh-Hant`, `en` | `zh-Hant` (Taiwan is Traditional) |
| `zh-CN` | `zh-Hant`, `en` | `en` |

When a tag names no script, its language's likely script from CLDR is used.

### The user's preferences survive

The Unicode extensions of the matching requested locale are copied onto the answer, while the rest of the requested tag (such as its territory) is not:

```blood
let available: [bintl.Locale; 2] = [bintl.parse_locale("en")?, bintl.parse_locale("de")?]
let best: bintl.Locale = bintl.negotiate([bintl.parse_locale("de-CH-u-hc-h12")?], available, available[0u64])
assert best.to_str() == "de-u-hc-h12"
```

The formatters then show a 12-hour clock even though German defaults to 24 hours. Because the answer lost the `CH` territory, a formatter built from it uses German rather than Swiss German conventions; if you need the user's territory for numbers or currency, format with their parsed locale and use `negotiate` only for choosing translations.

:::tip Negotiate for text, format for the territory
Which translation to show is a choice among what you have, which is what `negotiate` answers. How to write `1234.5` depends on the user's own locale, so format with `parse_locale(user_tag)` directly when you have it, and keep the negotiated locale for looking up strings.
:::

## Accept-Language and the system locale

`bintl` has no `Accept-Language` parser and reads no environment variables (`caps: []`). Both are short helpers at the edge of your app:

```blood
pub fn system_locale(default_loc: bintl.Locale) -> bintl.Locale needs { std.sys.Env } {
    let vars: [str; 2] = ["LC_ALL", "LANG"]
    for name in vars {
        if std.sys.Env.var(name) is .Some(raw) {
            if (try bintl.parse_locale(raw)) is .Ok(loc) {
                return loc
            }
        }
    }
    default_loc.clone()
}
```

For HTTP `Accept-Language` headers (`fr-CH, fr;q=0.9, en;q=0.8, *;q=0.5`), split on `,`, split each entry on `;`, parse the tag (skipping `*` and `q=0` entries), and sort descending by quality weight using a stable sort before calling `bintl.negotiate`.

## Writing direction

`direction` answers whether a locale's script runs left to right or right to left, using the tag's script or the language's likely script.

```blood
assert bintl.direction(bintl.parse_locale("ar")?) == .Rtl
assert bintl.direction(bintl.parse_locale("he-IL")?) == .Rtl
assert bintl.direction(bintl.parse_locale("az-Arab")?) == .Rtl // Azerbaijani in Arabic script
assert bintl.direction(bintl.parse_locale("en")?) == .Ltr

assert bintl.Direction.Rtl.as_str() == "rtl" // HTML dir and CSS direction
assert bintl.Direction.Ltr.as_str() == "ltr"
```

An unknown language defaults to `.Ltr`. `Direction` derives `Copy` and `Eq`, implements `std.Show`, and exposes `.as_str()`.

## Next

[Plurals](./plurals.md) turns a number into a category once you have a locale. [Cookbook](./cookbook.md) wires these pieces into a reusable formatter set.
