#!/usr/bin/env python3
"""Resolves the next monotonically increasing SemVer tag for SDK GitHub Releases.

Reads the base `major.minor.patch` version from `crates/network-ffi/Cargo.toml`
and increments the patch component above the highest matching `v*` Git tag.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

CARGO_VERSION_RE = re.compile(
    r'^\s*version\s*=\s*"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"\s*$',
    re.MULTILINE,
)
STRICT_SEMVER_RE = re.compile(
    r"^v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$"
)


@dataclass(frozen=True)
class ReleaseVersion:
    """Resolved SemVer release coordinates exported to CI jobs."""

    tag: str
    version: str
    build_number: int


def parse_cargo_version(cargo_toml: str) -> tuple[int, int, int]:
    """Parses the base `(major, minor, patch)` version from a crate Cargo.toml."""
    package_section = re.split(r"^\[dependencies\]", cargo_toml, maxsplit=1, flags=re.MULTILINE)[0]
    match = CARGO_VERSION_RE.search(package_section)
    if match is None:
        raise ValueError("Missing or invalid semantic version in Cargo.toml [package].")
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def resolve_next_release_version(
    cargo_toml: str,
    existing_tags: Iterable[str],
    build_number: int = 1,
    override_version: str | None = None,
) -> ReleaseVersion:
    """Computes the next `v<major>.<minor>.<patch>` tag without mutating Git state."""
    if build_number < 1:
        raise ValueError(f"build_number must be at least 1, got {build_number}.")
    trimmed_tags = {tag.strip() for tag in existing_tags if tag.strip()}
    trimmed_override = (override_version or "").strip()
    if trimmed_override:
        match = STRICT_SEMVER_RE.fullmatch(trimmed_override)
        if match is None:
            raise ValueError(f'Invalid SemVer override: "{trimmed_override}".')
        version = f"{match.group(1)}.{match.group(2)}.{match.group(3)}"
        tag = f"v{version}"
        if tag in trimmed_tags:
            raise ValueError(f"Release tag {tag} already exists.")
        return ReleaseVersion(tag=tag, version=version, build_number=build_number)

    major, minor, patch = parse_cargo_version(cargo_toml)
    line_re = re.compile(rf"^v{major}\.{minor}\.(0|[1-9][0-9]*)$")
    highest_patch = patch
    for tag in trimmed_tags:
        match = line_re.fullmatch(tag)
        if match is not None:
            highest_patch = max(highest_patch, int(match.group(1)))
    version = f"{major}.{minor}.{highest_patch + 1}"
    return ReleaseVersion(tag=f"v{version}", version=version, build_number=build_number)


def _load_tags(tags_file: str | None) -> list[str]:
    """Loads existing `v*` tags from a file or via `git tag -l v*`."""
    if tags_file:
        return Path(tags_file).read_text(encoding="utf-8").splitlines()
    result = subprocess.run(
        ["git", "tag", "-l", "v*"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.splitlines()


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint used by `.github/workflows/release.yml`."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cargo-toml",
        default="crates/network-ffi/Cargo.toml",
        help="Path to the crate Cargo.toml providing the base SemVer.",
    )
    parser.add_argument("--tags-file", default=None, help="Optional newline-delimited tags file.")
    parser.add_argument("--build-number", type=int, default=1)
    parser.add_argument("--override", default="")
    parser.add_argument("--github-output", default="")
    args = parser.parse_args(argv)

    try:
        cargo_text = Path(args.cargo_toml).read_text(encoding="utf-8")
        resolved = resolve_next_release_version(
            cargo_toml=cargo_text,
            existing_tags=_load_tags(args.tags_file),
            build_number=args.build_number,
            override_version=args.override,
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 64

    lines = [
        f"tag={resolved.tag}",
        f"version={resolved.version}",
        f"build_number={resolved.build_number}",
    ]
    for line in lines:
        print(line)
    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
