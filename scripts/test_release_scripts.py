#!/usr/bin/env python3
"""Unit tests for SDK SemVer release version and Chinese release notes scripts."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from generate_release_notes import ReleaseNotesMetadata, build_release_notes, classify_commit
from next_release_version import parse_cargo_version, resolve_next_release_version


SAMPLE_CARGO_TOML = """
[package]
name = "network-ffi"
version = "0.1.0"
edition = "2021"

[dependencies]
prost = "0.13"
"""


class ReleaseScriptsTest(unittest.TestCase):
    """Covers SemVer progression, overrides, validation errors, and note buckets."""

    def test_parse_cargo_version_ignores_dependency_versions(self) -> None:
        self.assertEqual(parse_cargo_version(SAMPLE_CARGO_TOML), (0, 1, 0))

    def test_resolve_increments_patch_from_base_when_no_tags_exist(self) -> None:
        resolved = resolve_next_release_version(SAMPLE_CARGO_TOML, [], build_number=7)
        self.assertEqual(resolved.tag, "v0.1.1")
        self.assertEqual(resolved.version, "0.1.1")
        self.assertEqual(resolved.build_number, 7)

    def test_resolve_increments_above_highest_matching_tag(self) -> None:
        tags = ["v0.1.1", "v0.1.10", "v0.1.2", "v1.0.0", "noise"]
        resolved = resolve_next_release_version(SAMPLE_CARGO_TOML, tags, build_number=12)
        self.assertEqual(resolved.tag, "v0.1.11")
        self.assertEqual(resolved.version, "0.1.11")

    def test_override_accepts_new_semver_and_rejects_duplicate_or_invalid(self) -> None:
        resolved = resolve_next_release_version(
            SAMPLE_CARGO_TOML, ["v0.1.1"], override_version="v0.2.0"
        )
        self.assertEqual(resolved.tag, "v0.2.0")
        with self.assertRaises(ValueError):
            resolve_next_release_version(SAMPLE_CARGO_TOML, ["v0.2.0"], override_version="0.2.0")
        with self.assertRaises(ValueError):
            resolve_next_release_version(SAMPLE_CARGO_TOML, [], override_version="invalid")

    def test_build_release_notes_groups_commits_and_includes_abi_metadata(self) -> None:
        self.assertEqual(classify_commit("feat(ffi): add header"), ("added", "**ffi**: add header"))
        self.assertEqual(classify_commit("fix: close race"), ("fixed", "close race"))
        notes = build_release_notes(
            ReleaseNotesMetadata(
                tag="v0.1.1",
                version="0.1.1",
                build_number=3,
                target_sha="0123456789abcdef",
                previous_tag="v0.1.0",
                pr_number="12",
                pr_title="chore: split sdk",
            ),
            [
                ("111111111111", "Merge pull request #11 from foo/bar"),
                ("222222222222", "feat(abi): export unified header"),
                ("333333333333", "fix(relay): reject stale token"),
                ("444444444444", "docs: update README"),
                ("555555555555", "docs: update README"),
            ],
        )
        self.assertIn("## ssh_mobile_network_core v0.1.1", notes)
        self.assertIn("### 新增内容", notes)
        self.assertIn("### 问题修复", notes)
        self.assertIn("### 其他变更", notes)
        self.assertIn("SSH_NET_ABI_VERSION = 1", notes)
        self.assertIn("- #12 chore: split sdk", notes)
        self.assertNotIn("Merge pull request #11", notes)
        self.assertEqual(notes.count("update README"), 1)


if __name__ == "__main__":
    unittest.main()
