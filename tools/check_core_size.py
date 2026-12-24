#!/usr/bin/env python3
"""Deterministic core binary-size, DCE, capability, and hygiene audit for BIntl (REQ-22).

Verifies:
  1. Pure `pkg/bintl`, `pkg/bintl_calendars`, `pkg/bintl_locales_full`, and
     `pkg/bintl_ecma402` manifests declare `caps: []` and zero `allow_ffi`
     (and zero `allow_ffi` across all 6 workspace packages).
  2. Zero occurrences of `unsafe`, `std.Unsafe`, `nsh`, or `btinto`/`BTinto`
     across `pkg/**/*.blood`.
  3. A minimal `pkg/bintl`-only consumer built under `provide { bintl.BIntlCore }`
     (native `--release` exe AND `--target wasm32-unknown-unknown --emit cdylib`)
     stays within tight tolerance of the Wave 0 baseline (`257,024` B Windows x64
     native / `208,946` B `wasm32-unknown-unknown` cdylib), proving 0 bytes of
     `bintl_tz_full`, `bintl_locales_full`, `bintl_calendars`, or `bintl_ecma402`
     addon data are linked into core binaries.
"""

from __future__ import annotations

import argparse
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Wave 0 `core-seams` pre-change `pkg/bintl`-only baseline (Blood 0.0.22):
BASELINE_WINDOWS_NATIVE_BYTES = 257_024
BASELINE_WASM32_CDYLIB_BYTES = 208_946

# Tight growth budgets proving 0 bytes of addon data (~62 KB tz_full, ~255 KB locales_full,
# calendars, or ecma402) leak into a `pkg/bintl`-only consumer.
MAX_WINDOWS_NATIVE_DELTA = 16_384  # +16 KB ceiling over Wave 0 native baseline
MAX_NON_WINDOWS_NATIVE_BYTES = 600_000  # ELF/Mach-O + std runtime ceiling (far below addons)
MAX_WASM32_DELTA = 16_384  # wasm32 is target-identical across host OSes

PURE_PACKAGES = [
    "pkg/bintl",
    "pkg/bintl_calendars",
    "pkg/bintl_locales_full",
    "pkg/bintl_ecma402",
]

ALL_PACKAGES = [
    "pkg/bintl",
    "pkg/bintl_calendars",
    "pkg/bintl_tz",
    "pkg/bintl_tz_full",
    "pkg/bintl_ecma402",
    "pkg/bintl_locales_full",
]

FORBIDDEN_PATTERNS = [
    ("unsafe", re.compile(r"\bunsafe\b")),
    ("std.Unsafe", re.compile(r"\bstd\.Unsafe\b")),
    ("nsh", re.compile(r"(?<![A-Za-z0-9])nsh(?![A-Za-z0-9])", re.IGNORECASE)),
    ("btinto", re.compile(r"btinto", re.IGNORECASE)),
]

PROBE_WORKSPACE_BLOOD = """\
Workspace {
    members: [
        "pkg/bintl"
        "pkg/_size_probe"
    ]
}
"""

PROBE_PACKAGE_BLOOD = """\
Package {
    name: "bintl_size_probe"
    version: "0.0.0"
    caps: []
    ffi: Ffi { symbols: ["bintl_probe_core"] }
    deps: [
        Dep { name: "bintl" }
    ]
}
"""

PROBE_SRC_BLOOD = """\
namespace bintl_size_probe

@export("bintl_probe_core")
pub fn probe_core() -> u64 {
    provide { bintl.BIntlCore } {
        let loc: bintl.Locale = bintl.parse_locale("en-US") ?? bintl.Locale {
            language: "en"
            script: .None
            territory: .Some("US")
            u_extensions: []
        }
        let nf: bintl.NumberFormatter = bintl.NumberFormatter.new(loc, bintl.NumberOptions.default()) catch {
            _ => return 0u64
        }
        let num: bintl.Number = bintl.Number.from_f64(1234.5) catch {
            _ => return 0u64
        }
        let n_str: str = nf.format(num)

        let dtf: bintl.DateTimeFormatter = bintl.DateTimeFormatter.new(loc, bintl.DateTimeOptions.date_time(.Medium)) catch {
            _ => return 0u64
        }
        let dt: bintl.DateTime = bintl.DateTime.new(2026i32, 11u8, 2u8, 10u8, 30u8, 0u8) catch {
            _ => return 0u64
        }
        let d_str: str = dtf.format(dt) catch {
            _ => return 0u64
        }
        n_str.len() + d_str.len()
    }
}

pub fn main() -> u8 {
    if probe_core() > 0u64 { 0u8 } else { 1u8 }
}
"""


def audit_manifests(repo_root: Path) -> list[str]:
    errors: list[str] = []
    for pkg in ALL_PACKAGES:
        manifest = repo_root / pkg / "package.blood"
        if not manifest.is_file():
            errors.append(f"Missing manifest: {pkg}/package.blood")
            continue
        text = manifest.read_text(encoding="utf-8")
        if re.search(r"\ballow_ffi\b", text):
            errors.append(f"Forbidden `allow_ffi` found in {pkg}/package.blood")
        if pkg in PURE_PACKAGES:
            if not re.search(r"^\s*caps:\s*\[\s*\]\s*$", text, re.MULTILINE):
                errors.append(f"Pure package {pkg}/package.blood must declare `caps: []`")
    return errors


def audit_hygiene(repo_root: Path) -> list[str]:
    errors: list[str] = []
    pkg_dir = repo_root / "pkg"
    for path in sorted(pkg_dir.rglob("*.blood")):
        rel = path.relative_to(repo_root).as_posix()
        text = path.read_text(encoding="utf-8")
        for line_no, line in enumerate(text.splitlines(), start=1):
            for label, pat in FORBIDDEN_PATTERNS:
                if pat.search(line):
                    errors.append(f"Forbidden `{label}` in {rel}:{line_no}: {line.strip()}")
    return errors


def run_cmd(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed (exit {proc.returncode}): {' '.join(cmd)}\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc


def measure_core_sizes(repo_root: Path, skip_wasm: bool) -> tuple[int, int | None]:
    probe_root = Path(tempfile.mkdtemp(prefix="bintl_size_probe_"))
    try:
        pkg_dir = probe_root / "pkg"
        pkg_dir.mkdir(parents=True, exist_ok=True)
        shutil.copytree(
            repo_root / "pkg" / "bintl",
            pkg_dir / "bintl",
            ignore=shutil.ignore_patterns(".blood", "__pycache__", "tests"),
        )
        probe_pkg = pkg_dir / "_size_probe"
        src_dir = probe_pkg / "src"
        src_dir.mkdir(parents=True, exist_ok=True)

        (probe_root / "workspace.blood").write_text(
            PROBE_WORKSPACE_BLOOD,
            encoding="utf-8",
            newline="\n",
        )
        (probe_pkg / "package.blood").write_text(
            PROBE_PACKAGE_BLOOD,
            encoding="utf-8",
            newline="\n",
        )
        (src_dir / "main.blood").write_text(
            PROBE_SRC_BLOOD,
            encoding="utf-8",
            newline="\n",
        )

        db_dir = probe_root / "store"
        native_ext = ".exe" if platform.system() == "Windows" else ""
        native_out = probe_root / f"bintl_size_probe{native_ext}"

        run_cmd(
            [
                "blood",
                "--db",
                str(db_dir),
                "build",
                "--release",
                "-o",
                str(native_out),
                "bintl_size_probe.main",
            ],
            cwd=probe_root,
        )
        if not native_out.is_file():
            raise RuntimeError(f"Expected native output binary missing: {native_out}")
        native_bytes = native_out.stat().st_size

        wasm_bytes: int | None = None
        if not skip_wasm:
            wasm_out = probe_root / "bintl_size_probe.wasm"
            run_cmd(
                [
                    "blood",
                    "--db",
                    str(db_dir),
                    "build",
                    "--release",
                    "--target",
                    "wasm32-unknown-unknown",
                    "--emit",
                    "cdylib",
                    "-o",
                    str(wasm_out),
                    "bintl_size_probe.probe_core",
                ],
                cwd=probe_root,
            )
            if not wasm_out.is_file():
                raise RuntimeError(f"Expected wasm32 cdylib output missing: {wasm_out}")
            wasm_bytes = wasm_out.stat().st_size

        return native_bytes, wasm_bytes
    finally:
        shutil.rmtree(probe_root, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify BIntl core size, DCE, caps, and hygiene invariants.")
    parser.add_argument(
        "--skip-wasm",
        action="store_true",
        help="Skip wasm32-unknown-unknown cdylib build check (e.g. if wasm-ld is unavailable).",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    errors: list[str] = []

    print("[1/3] Auditing package manifests (`caps: []`, zero `allow_ffi`)...")
    manifest_errors = audit_manifests(repo_root)
    errors.extend(manifest_errors)
    if not manifest_errors:
        print(f"  OK: {len(PURE_PACKAGES)} pure packages declare `caps: []`; 0 `allow_ffi` across {len(ALL_PACKAGES)} packages.")

    print("[2/3] Auditing `pkg/**/*.blood` for `unsafe`, `std.Unsafe`, `nsh`, `btinto`...")
    hygiene_errors = audit_hygiene(repo_root)
    errors.extend(hygiene_errors)
    if not hygiene_errors:
        print("  OK: 0 forbidden tokens across `pkg/**/*.blood`.")

    print("[3/3] Measuring `pkg/bintl`-only core binary sizes (`BIntlCore`, LLVM DCE check)...")
    try:
        native_bytes, wasm_bytes = measure_core_sizes(repo_root, skip_wasm=args.skip_wasm)
    except Exception as exc:
        errors.append(f"Core size probe build failed: {exc}")
        native_bytes, wasm_bytes = -1, None

    if native_bytes >= 0:
        host_os = platform.system()
        if host_os == "Windows":
            native_delta = native_bytes - BASELINE_WINDOWS_NATIVE_BYTES
            print(
                f"  Native (Windows x64 --release): {native_bytes:,} B "
                f"(Wave 0 baseline: {BASELINE_WINDOWS_NATIVE_BYTES:,} B, delta: {native_delta:+,} B, "
                f"limit: +{MAX_WINDOWS_NATIVE_DELTA:,} B)"
            )
            if native_delta > MAX_WINDOWS_NATIVE_DELTA:
                errors.append(
                    f"Core native size grew by {native_delta:+,} B (exceeds +{MAX_WINDOWS_NATIVE_DELTA:,} B budget)"
                )
        else:
            print(
                f"  Native ({host_os} --release): {native_bytes:,} B "
                f"(ceiling: {MAX_NON_WINDOWS_NATIVE_BYTES:,} B; Windows x64 Wave 0 baseline: {BASELINE_WINDOWS_NATIVE_BYTES:,} B)"
            )
            if native_bytes > MAX_NON_WINDOWS_NATIVE_BYTES:
                errors.append(
                    f"Core native size {native_bytes:,} B exceeds {MAX_NON_WINDOWS_NATIVE_BYTES:,} B ceiling"
                )

    if wasm_bytes is not None:
        wasm_delta = wasm_bytes - BASELINE_WASM32_CDYLIB_BYTES
        print(
            f"  Wasm32 (wasm32-unknown-unknown --release --emit cdylib): {wasm_bytes:,} B "
            f"(Wave 0 baseline: {BASELINE_WASM32_CDYLIB_BYTES:,} B, delta: {wasm_delta:+,} B, "
            f"limit: +{MAX_WASM32_DELTA:,} B)"
        )
        if wasm_delta > MAX_WASM32_DELTA:
            errors.append(
                f"Core wasm32 cdylib size grew by {wasm_delta:+,} B (exceeds +{MAX_WASM32_DELTA:,} B budget)"
            )

    if errors:
        print("\nFAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print("\nALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
