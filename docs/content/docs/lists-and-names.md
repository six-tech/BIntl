---
title: Lists and names
description: ListFormatter for "A, B, and C" and "A or B", and DisplayNames for the names of languages, territories, scripts and locales in a locale's language.
group: Formatting
order: 56
---

## Lists

`ListFormatter` joins items with the locale's separators and conjunctions. Both `ListFormatter.new` and `format` are infallible:

```blood
let and_en: bintl.ListFormatter = bintl.ListFormatter.new(bintl.parse_locale("en")?, .And, .Long)
assert and_en.format(["Ana", "Iva", "Marko"]) == "Ana, Iva, and Marko"

let hr: bintl.ListFormatter = bintl.ListFormatter.new(bintl.parse_locale("hr")?, .And, .Long)
assert hr.format(["Ana", "Iva", "Marko"]) == "Ana, Iva i Marko"

let or_es: bintl.ListFormatter = bintl.ListFormatter.new(bintl.parse_locale("es")?, .Or, .Long)
assert or_es.format(["siete", "ocho"]) == "siete u ocho"
```

- `ListType`: `.And` (all of them), `.Or` (one of them), `.Unit` (parts of one measure: `"3 feet, 7 inches"`).
- `ListStyle`: `.Long` (`"A, B, and C"`), `.Short` (`"A, B, & C"`), `.Narrow` (`"A, B, C"`).
- `format` accepts any `[str]` slice (pass `vec.view_of()` for a `Vec<str>`). An empty slice returns `""`; one item returns itself.
- Substitution runs in a single pass so literal `{1}` inside an earlier item is preserved.
- Spanish contextually changes `"y"` to `"e"` before an `"i"` sound (e.g. `"España e Italia"`) and `"o"` to `"u"` before an `"o"` sound (e.g. `"siete u ocho"`).

## Display names

`DisplayNames` gives the names of languages, territories, scripts and whole locales in a locale's language. `DisplayNames.new` and all lookup methods are infallible:

```blood
let en: bintl.DisplayNames = bintl.DisplayNames.new(
    bintl.parse_locale("en")?,
    bintl.DisplayNamesOptions.default(),
)
assert en.language("hr") == .Some("Croatian")
assert en.territory("HR") == .Some("Croatia")
assert en.territory("419") == .Some("Latin America")
assert en.script("Cyrl") == .Some("Cyrillic")
assert en.locale(bintl.parse_locale("sr-Latn-RS")?) == "Serbian (Latin, Serbia)"

let hr: bintl.DisplayNames = bintl.DisplayNames.new(
    bintl.parse_locale("hr")?,
    bintl.DisplayNamesOptions.default(),
)
assert hr.territory("DE") == .Some("Njemačka")
```

- `language`, `territory` and `script` trim whitespace, normalize case, and return `.None` for malformed codes or codes without a name. (The method is named `territory` because `region` is a reserved keyword in Blood.)
- `script("Zzzz")` returns `.Some("Unknown Script")` in English.
- `locale` formats a whole `Locale`: its language with script and territory in parentheses, falling back to the subtag code when unnamed.
- `DisplayNamesOptions.style` is `.Long` (default) or `.Short` (`"UK"` for `"GB"` where a shorter name exists); `dialect: true` uses dialect names where available (`"British English"` instead of `"English (United Kingdom)"`).

Next: [Sorting](./collation.md).
