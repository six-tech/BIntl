---
title: Releases
description: How BIntl is versioned and released as git tags, how to depend on and upgrade a tag in Blood, and how release.yml verifies releases.
group: Project
order: 100
---

`BIntl` is released as annotated git tags `vX.Y.Z`, each published as a GitHub Release with a source archive and `SHA256SUMS.txt`. All three workspace packages (`bintl`, `bintl.calendars`, `bintl.tz`) share the same version.

## Depend on a release

```bash
blood pkg add github:six-tech/BIntl@v0.1.2 --path pkg/bintl
```

Or in `package.blood`:

```blood
Dep {
    name: "bintl"
    source: .Git { url: "https://github.com/six-tech/BIntl", tag: "v0.1.2", path: "pkg/bintl" }
}
```

Use `--path pkg/bintl_calendars` or `--path pkg/bintl_tz` for the companion packages. `package.lock` records the resolved commit. Release tags are never moved or deleted; issues are fixed forward with a new patch release.

## Versioning

While the workspace is `0.x`:

- Patch (`0.1.x` -> `0.1.y`): fixes, table refreshes, and backwards-compatible additions.
- Minor (`0.1.x` -> `0.2.0`): breaking API changes.

Review the [Releases page](https://github.com/six-tech/BIntl/releases) before bumping a minor version, and rerun tests that assert exact CLDR strings after upgrading.

## How a release happens

1. Bump `version` identically in all three manifests:
   - `pkg/bintl/package.blood`
   - `pkg/bintl_calendars/package.blood`
   - `pkg/bintl_tz/package.blood`
2. Verify locally:
   ```bash
   blood check
   blood lint
   blood test --release --all-reaching
   ```
3. Commit, create an annotated tag, and push:
   ```bash
   git tag -a vX.Y.Z -m "BIntl vX.Y.Z"
   git push origin main vX.Y.Z
   ```
4. `.github/workflows/release.yml` runs on `v*.*.*` tags (or manual `workflow_dispatch`), verifies all three `package.blood` versions match the tag, installs Blood `v0.0.19`, runs `blood pkg fetch`, `blood check`, `blood lint`, and `blood test --release --all-reaching`, builds `dist/bintl-X.Y.Z.tar.gz` and `dist/SHA256SUMS.txt`, and publishes the GitHub Release.

## Next

[Get started](./getting-started.md) shows the dependency in context. [Limitations](./limitations.md) summarizes current scope and caveats.
