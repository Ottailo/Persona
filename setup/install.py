#!/usr/bin/env python3
"""Persona Studio — Cross-platform environment checker & profile installer."""

from __future__ import annotations

import argparse
import json
import shutil
import sys

PROFILES = {
    "core": {"hardware": "CPU", "description": "Stdlib Python humanizer, fidelity, ATS, STAR & SVG gates"},
    "svg": {"hardware": "CPU", "description": "SVGO Node CLI for SVG optimization"},
    "pdf": {"hardware": "CPU", "description": "Typst / Playwright PDF export notes"},
}


def run_check(as_json: bool = False) -> int:
    binaries = [
        {"name": "python", "present": bool(shutil.which("python")), "path": shutil.which("python") or "", "hint": "Python 3.10+"},
        {"name": "node", "present": bool(shutil.which("node")), "path": shutil.which("node") or "", "hint": "Node.js for SVGO / Playwright"},
        {"name": "npx", "present": bool(shutil.which("npx")), "path": shutil.which("npx") or "", "hint": "Bundled with Node.js"},
        {"name": "svgo", "present": bool(shutil.which("svgo")), "path": shutil.which("svgo") or "", "hint": "npm i -g svgo"},
        {"name": "typst", "present": bool(shutil.which("typst")), "path": shutil.which("typst") or "", "hint": "Optional Typst PDF CLI"},
    ]
    report = {"studio": "Persona", "platform": sys.platform, "binaries": binaries, "profiles": list(PROFILES)}
    if as_json:
        print(json.dumps(report, indent=2))
        return 0
    for b in binaries:
        print(f"  [{'OK  ' if b['present'] else 'MISS'}] {b['name']:<10} {b['path'] or b['hint']}")
    return 0


def install_profile(profile: str, dry_run: bool = False) -> int:
    if profile == "all":
        return 0 if all(install_profile(p, dry_run) == 0 for p in PROFILES) else 1
    if profile not in PROFILES:
        print(f"Unknown profile: {profile}", file=sys.stderr)
        return 1
    print(f"\n[Persona] Profile: {profile}")
    if profile == "core":
        print("  i Persona gates run natively on stdlib Python.")
    elif profile == "svg":
        print("  i Optimize SVGs with: npx svgo <file.svg>")
    elif profile == "pdf":
        print("  i Compile deterministic PDFs with Typst or Playwright.")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Persona Studio environment checker & installer")
    p.add_argument("profile", nargs="?", help=f"Profile ({', '.join(PROFILES)}, all)")
    p.add_argument("--check", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args(argv)
    if args.check:
        return run_check(as_json=args.json)
    if args.profile:
        return install_profile(args.profile, dry_run=args.dry_run)
    p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
