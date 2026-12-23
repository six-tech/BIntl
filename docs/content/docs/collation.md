---
title: Sorting
description: Collator compares and sorts text in a locale's alphabetical order using UCA multi-level weights, locale tailorings, sensitivity, numeric, case-first and punctuation options.
group: Formatting
order: 57
---

`Collator` compares strings using UCA multi-level weights derived from Unicode 15.1.0 NFD plus locale tailorings (`hr`, `de`, `de-u-co-phonebk`, `sv`, and default/root `en`): `č` sorts after `c` in Croatian, `ä` sorts with `a` in German and after `z` in Swedish, and capitals sort alongside their lowercase letters rather than before every lowercase character.

```blood
let hr: bintl.Collator = bintl.Collator.new(bintl.parse_locale("hr")?, bintl.CollatorOptions.default())
let towns: Vec<str> = ["Zagreb", "Čakovec", "Cres", "Ćuk", "Dubrovnik", "Šibenik", "Split"]
hr.sort(mut towns)
assert towns == ["Cres", "Čakovec", "Ćuk", "Dubrovnik", "Split", "Šibenik", "Zagreb"]

let numeric: bintl.CollatorOptions = bintl.CollatorOptions {
    sensitivity: .Variant
    numeric: true
    case_first: .Locale
    ignore_punctuation: false
}
let files: Vec<str> = ["file10", "file2", "file1"]
bintl.Collator.new(bintl.parse_locale("en")?, numeric).sort(mut files)
assert files == ["file1", "file2", "file10"]
```

| Option | Does |
|---|---|
| `sensitivity` | `.Base` (base letters only: `a` = `á` = `A`), `.Accent` (`a` ≠ `á`, `a` = `A`), `.Case` (`a` ≠ `A`, `a` = `á`), or `.Variant` (both, default). |
| `numeric` | Digits compare numerically: `"2"` before `"10"`. |
| `case_first` | `.Locale` (default), `.Upper` (`A` before `a`), or `.Lower`. |
| `ignore_punctuation` | Ignores spaces and variable punctuation (`"ab"` = `"a-b"`). |

- `Collator.new`, `compare(a, b) -> Ordering`, `sort(mut items: Vec<str>)`, and `sort_by_key<T>(mut items: Vec<T>, key: T -> str)` are all infallible.
- Both `sort` and `sort_by_key` are stable: equal items retain their original relative order.
- Unicode extensions `-u-co-` (`de-u-co-phonebk` expands `ä`/`ö`/`ü` to `ae`/`oe`/`ue`), `-u-kn-`, and `-u-kf-` are honored unless overridden by `CollatorOptions`.
- Use `.Base` sensitivity for case- and accent-insensitive comparison.

Next: [Cookbook](./cookbook.md).
