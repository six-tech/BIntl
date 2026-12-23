---
title: Plurals
description: Cardinal and ordinal plural categories from CLDR, how the visible fraction digits decide the category, and how to pick a word from one.
group: Formatting
order: 30
---

A plural category tells you which form of a word goes with a number: "1 file", "2 files" in English; "1 datoteka", "2 datoteke", "5 datoteka" in Croatian. `PluralRules` gives the category for a locale, and your text or translation table maps it to a word. You reach for it whenever a sentence contains a count.

```blood
let hr: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("hr")?, .Cardinal)

assert hr.category(bintl.Number.from_i64(1i64)) == .One
assert hr.category(bintl.Number.from_i64(2i64)) == .Few
assert hr.category(bintl.Number.from_i64(5i64)) == .Other
assert hr.category(bintl.Number.from_i64(11i64)) == .Other
assert hr.category(bintl.Number.from_i64(21i64)) == .One
assert hr.category(bintl.Number.from_i64(23i64)) == .Few
```

Both `PluralRules.new(locale, kind)` and `rules.category(number)` are infallible. A language with no specific rule uses root rules, where everything is `.Other`, and regional tags fall back to their language (`de-AT` uses German's), except where CLDR distinguishes a territory (`pt-PT` vs `pt-BR` for `0`).

## Categories

CLDR defines six categories. A language uses a subset, always including `.Other`:

| Category | Keyword | Typical use |
|---|---|---|
| `PluralCategory.Zero` | `zero` | Arabic, Latvian, Welsh |
| `PluralCategory.One` | `one` | Most languages, for 1 |
| `PluralCategory.Two` | `two` | Arabic, Welsh, Slovenian |
| `PluralCategory.Few` | `few` | Polish, Czech, Croatian, Russian: 2 to 4 and similar |
| `PluralCategory.Many` | `many` | Polish and Russian: 5 and up; French and Spanish: millions |
| `PluralCategory.Other` | `other` | Everything else; the only one in Japanese |

Do not read the names as meanings. They are labels for sets of numbers that a language groups together, so `.Many` in French covers millions (and exponents above 5), not "a lot". Call `rules.categories()` to inspect the categories a locale uses, ordered from `.Zero` to `.Other`:

```blood
let ja: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("ja")?, .Cardinal)
assert ja.categories() == [.Other]

let en: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("en")?, .Cardinal)
assert en.categories() == [.One, .Other]

let hr: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("hr")?, .Cardinal)
assert hr.categories() == [.One, .Few, .Other]

let pl: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("pl")?, .Cardinal)
assert pl.categories() == [.One, .Few, .Many, .Other]

let ar: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("ar")?, .Cardinal)
assert ar.categories() == [.Zero, .One, .Two, .Few, .Many, .Other]
```

`PluralCategory` provides `.as_str()`, `.to_code()`, `std.Show`, `PluralCategory.parse(keyword)` (failing with `IntlError.InvalidOptions` on unknown keywords), and `PluralCategory.all()` for all six in order:

```blood
assert bintl.PluralCategory.Few.as_str() == "few"
assert std.text.show<bintl.PluralCategory>(.Few) == "few"
assert bintl.PluralCategory.parse("many")? == .Many
assert (try bintl.PluralCategory.parse("several")).is_err()
```

## Choosing a word

Match on the category returned by `rules.category(count)`:

```blood
pub fn files(rules: bintl.PluralRules, count: i64) -> str {
    let word: str = match rules.category(bintl.Number.from_i64(count)) {
        .One => "datoteka"
        .Few => "datoteke"
        _ => "datoteka"
    }
    "$count $word"
}

let hr: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("hr")?, .Cardinal)
assert files(hr, 1i64) == "1 datoteka"
assert files(hr, 3i64) == "3 datoteke"
assert files(hr, 5i64) == "5 datoteka"
assert files(hr, 21i64) == "21 datoteka"
```

Never write `if n == 1`. Croatian uses `.One` for 21 and 101 too (and fractional values like `0.1` and `1.1`), Polish has four forms, and Arabic has six.

:::tip Check a translation table against the locale
`rules.categories()` lists the categories a language needs, so a build step or test can verify that a translator supplied a form for each one. A missing `few` shows up as a failed check instead of a wrong word on screen.
:::

[Bi18n](https://six-tech.github.io/Bi18n/) builds on these rules for whole Unicode MessageFormat 2 messages.

## The visible fraction digits count

`category` takes a `Number`. A `Number` keeps the digits it was written with, and the plural rules read its CLDR operands (`i`, `v`, `w`, `f`, `t`, `e`), because a language can treat `"1"` and `"1.0"` differently:

```blood
let en: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("en")?, .Cardinal)
assert en.category(bintl.Number.from_i64(1i64)) == .One      // 1 item
assert en.category(bintl.Number.parse("1.0")?) == .Other    // 1.0 items
assert en.category(bintl.Number.parse("1.5")?) == .Other    // 1.5 items

let hr: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("hr")?, .Cardinal)
assert hr.category(bintl.Number.parse("1.1")?) == .One      // 1,1 datoteka
assert hr.category(bintl.Number.parse("21.0")?) == .Other
```

A float cannot carry a trailing zero: `Number.from_f64(1.0)?` becomes `1`, because floats are converted through their shortest round-trip decimal text:

```blood
let en: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("en")?, .Cardinal)
let one: bintl.Number = bintl.Number.from_f64(1.0)?
assert one.to_str() == "1"
assert en.category(one) == .One // not "1.0 items"
```

When the text on screen shows a fixed number of fraction digits ("1.0 items", "2.50 kg"), pass `numbers.resolve(value)` to `plurals.category(...)` so the word and digits agree. See [Numbers: resolve](./numbers.md#resolve) and [Cookbook](./cookbook.md#count-with-a-plural-word).

## Ordinals

`PluralKind.Ordinal` is for position: "1st", "2nd", "3rd", "4th". The categories differ from cardinal rules, and many languages only have `.Other`.

```blood
pub fn ordinal(rules: bintl.PluralRules, n: i64) -> str {
    let suffix: str = match rules.category(bintl.Number.from_i64(n)) {
        .One => "st"
        .Two => "nd"
        .Few => "rd"
        _ => "th"
    }
    "$n$suffix"
}

let en: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("en")?, .Ordinal)
assert en.kind() == .Ordinal
assert ordinal(en, 1i64) == "1st"
assert ordinal(en, 2i64) == "2nd"
assert ordinal(en, 3i64) == "3rd"
assert ordinal(en, 11i64) == "11th"
assert ordinal(en, 22i64) == "22nd"
assert ordinal(en, 101i64) == "101st"

let hr: bintl.PluralRules = bintl.PluralRules.new(bintl.parse_locale("hr")?, .Ordinal)
assert hr.categories() == [.Other]
```

## Reference

| Item | Description |
|---|---|
| `PluralRules.new(locale: Locale, kind: PluralKind) -> PluralRules` | Rules of that kind for the locale (infallible). |
| `category(number: Number) -> PluralCategory` | The category of the number, including its visible fraction digits. |
| `categories() -> Vec<PluralCategory>` | The categories the locale uses, ordered `.Zero` to `.Other`. |
| `kind() -> PluralKind` | `.Cardinal` or `.Ordinal`. |
| `PluralCategory` | `.Zero`, `.One`, `.Two`, `.Few`, `.Many`, `.Other`, with `all()`, `as_str()`, `to_code()`, `parse()`, and `std.Show`. |

## Next

[Numbers](./numbers.md) explains `Number` and `resolve`. [Cookbook](./cookbook.md) combines a count, its formatting and its plural word.
