"""Focused tests for local-config exclusions in quality validation."""

from __future__ import annotations

import configparser
import importlib.util
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = REPO_ROOT / "scripts" / "validate_quality.py"


def load_validator():
    spec = importlib.util.spec_from_file_location("validate_quality_under_test", VALIDATOR_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def write_minimal_valid_skill(root: Path, *, include_ignore: bool = True, include_git: bool = False) -> None:
    (root / "SKILL.md").write_text(
        "---\n"
        "name: synthetic-skill\n"
        "description: Synthetic test skill.\n"
        "version: 0.1.0\n"
        "metadata:\n"
        "  openclaw:\n"
        "    skillKey: synthetic-skill\n"
        "    homepage: https://github.com/CompleteTech-Skills/agentic-security-review-skill\n"
        "    requires:\n"
        "      bins:\n"
        "        - python3\n"
        "---\n\n"
        "# Synthetic Skill\n",
        encoding="utf-8",
    )
    (root / "CLAW_HUB_PUBLISHING.md").write_text("# Publishing\n", encoding="utf-8")
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "scripts" / "tool.py").write_text("VALUE = 1\n", encoding="utf-8")
    if include_ignore:
        (root / ".clawhubignore").write_text(
            (REPO_ROOT / ".clawhubignore").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
    if include_git:
        (root / ".git").mkdir(parents=True, exist_ok=True)


class QualityExclusionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.validator = load_validator()

    def _guard_reads(self, blocked: set[Path]):
        real_read_text = Path.read_text
        real_open = Path.open
        resolved_blocked = {path.resolve() for path in blocked}

        def guarded_read_text(path_self: Path, *args, **kwargs):
            if path_self.resolve() in resolved_blocked:
                raise AssertionError(f"excluded file must not be read: {path_self}")
            return real_read_text(path_self, *args, **kwargs)

        def guarded_open(path_self: Path, *args, **kwargs):
            if path_self.resolve() in resolved_blocked:
                raise AssertionError(f"excluded file must not be opened: {path_self}")
            return real_open(path_self, *args, **kwargs)

        return (
            mock.patch.object(Path, "read_text", new=guarded_read_text),
            mock.patch.object(Path, "open", new=guarded_open),
        )

    def test_sensitive_local_files_stay_unread_and_out_of_candidates(self) -> None:
        with tempfile.TemporaryDirectory(prefix="quality-excl-") as tmp:
            root = Path(tmp)
            write_minimal_valid_skill(root, include_ignore=True)

            excluded_relpaths = [
                ".env",
                ".env.local",
                ".env.local.json",
                "nested/.env.prod.yaml",
                "nested/.env.staging.yml",
                "nested/.env.dev.ini",
                "secrets.json",
                "nested/secrets.json",
                "app_secret.ini",
                "nested/db_secret.ini",
                "local_local.ini",
                "nested/app_local.ini",
                "preview/artifact.txt",
                "output/generated.txt",
                "assets/logo.png",
            ]
            blocked_reads: set[Path] = set()
            for rel in excluded_relpaths:
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("{not valid structured data", encoding="utf-8")
                if rel.endswith((".json", ".ini", ".yaml", ".yml")) or target.name.startswith(".env"):
                    blocked_reads.add(target)

            # Ordinary valid structured files and the .env.example exception remain allowed.
            (root / ".env.example").write_text("SAMPLE=placeholder\n", encoding="utf-8")
            (root / "config").mkdir(parents=True, exist_ok=True)
            (root / "config" / "ordinary.json").write_text('{"ok": true}\n', encoding="utf-8")
            (root / "config" / "ordinary.ini").write_text("[section]\nkey = value\n", encoding="utf-8")
            (root / "config" / "ordinary.yaml").write_text("ok: true\n", encoding="utf-8")

            read_text_patch, open_patch = self._guard_reads(blocked_reads)
            with (
                mock.patch.object(self.validator, "ROOT", root),
                read_text_patch,
                open_patch,
            ):
                self.validator.parse_structured_files()
                patterns = self.validator.ignore_patterns()
                candidates = {
                    path.relative_to(root).as_posix()
                    for path in self.validator.publish_candidate_files(patterns)
                }

            for rel in excluded_relpaths:
                self.assertNotIn(rel, candidates, f"expected {rel} to be excluded from candidates")
            self.assertIn(".env.example", candidates)
            self.assertIn("config/ordinary.json", candidates)
            self.assertIn("config/ordinary.ini", candidates)
            self.assertIn("config/ordinary.yaml", candidates)

    def test_ordinary_malformed_inputs_still_fail_including_non_secret_excluded_dirs(self) -> None:
        cases = [
            ("config/bad.json", "{broken", json.JSONDecodeError),
            ("output/bad.json", "{broken", json.JSONDecodeError),
            ("config/bad.ini", "missing-section-header\n", configparser.MissingSectionHeaderError),
        ]
        for rel, content, exc_type in cases:
            with self.subTest(path=rel):
                with tempfile.TemporaryDirectory(prefix="quality-malformed-") as tmp:
                    root = Path(tmp)
                    target = root / rel
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(content, encoding="utf-8")
                    with mock.patch.object(self.validator, "ROOT", root):
                        with self.assertRaises(exc_type):
                            self.validator.parse_structured_files()

    def test_missing_protective_rules_fail_checkout_validation(self) -> None:
        base_ignore = (REPO_ROOT / ".clawhubignore").read_text(encoding="utf-8").splitlines()
        for required in self.validator.REQUIRED_CLAWHUBIGNORE_PATTERNS:
            with self.subTest(missing=required):
                with tempfile.TemporaryDirectory(prefix="quality-missing-rule-") as tmp:
                    root = Path(tmp)
                    write_minimal_valid_skill(root, include_ignore=False, include_git=True)
                    filtered = [line for line in base_ignore if line.strip() != required]
                    (root / ".clawhubignore").write_text("\n".join(filtered) + "\n", encoding="utf-8")
                    with mock.patch.object(self.validator, "ROOT", root):
                        with self.assertRaisesRegex(
                            RuntimeError,
                            f"missing required pattern: {re.escape(required)}",
                        ):
                            self.validator.validate_clawhub_bundle()

    def test_installed_fallback_preserves_exclusions_and_example_exception(self) -> None:
        with tempfile.TemporaryDirectory(prefix="quality-fallback-") as tmp:
            root = Path(tmp)
            write_minimal_valid_skill(root, include_ignore=False, include_git=False)
            for rel in [
                ".env",
                ".env.local.json",
                "nested/secrets.json",
                "nested/api_secret.ini",
                "nested/dev_local.ini",
                "assets/logo.png",
                "preview/out.html",
                "output/out.txt",
                "scratch.tmp",
                ".env.example",
            ]:
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("placeholder\n", encoding="utf-8")

            with mock.patch.object(self.validator, "ROOT", root):
                patterns = self.validator.ignore_patterns()
                candidates = {
                    path.relative_to(root).as_posix()
                    for path in self.validator.publish_candidate_files(patterns)
                }
                self.validator.validate_clawhub_bundle()

            for rel in [
                ".env",
                ".env.local.json",
                "nested/secrets.json",
                "nested/api_secret.ini",
                "nested/dev_local.ini",
                "assets/logo.png",
                "preview/out.html",
                "output/out.txt",
                "scratch.tmp",
            ]:
                self.assertNotIn(rel, candidates)
            self.assertIn(".env.example", candidates)

    def test_missing_clawhubignore_fails_in_git_checkout(self) -> None:
        with tempfile.TemporaryDirectory(prefix="quality-no-ignore-") as tmp:
            root = Path(tmp)
            write_minimal_valid_skill(root, include_ignore=False, include_git=True)
            with mock.patch.object(self.validator, "ROOT", root):
                with self.assertRaisesRegex(RuntimeError, r"\.clawhubignore is required"):
                    self.validator.ignore_patterns()

    def test_repo_logo_is_excluded_from_bundle_candidates(self) -> None:
        patterns = self.validator.ignore_patterns()
        candidates = {
            path.relative_to(REPO_ROOT).as_posix()
            for path in self.validator.publish_candidate_files(patterns)
        }
        self.assertNotIn("assets/logo.png", candidates)
        self.assertIn("SKILL.md", candidates)


if __name__ == "__main__":
    unittest.main()
