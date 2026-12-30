"""Offline checks for the skill's repository links and referenced resources."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = ROOT / "scripts" / "validate_quality.py"


def load_validator():
    spec = importlib.util.spec_from_file_location("validate_quality_resources", VALIDATOR_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class SkillResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.validator = load_validator()

    def test_homepage_accepts_canonical_and_legacy_repository_urls(self) -> None:
        self.assertTrue(
            self.validator.is_expected_homepage(
                "https://github.com/CompleteTech-Skills/agentic-security-review-skill"
            )
        )
        self.assertTrue(
            self.validator.is_expected_homepage(
                "https://github.com/CompleteTech-LLC/agentic-security-review-skill"
            )
        )

    def test_homepage_rejects_other_repositories_and_url_variants(self) -> None:
        for homepage in (
            "https://github.com/CompleteTech-Skills/other-skill",
            "https://github.com/attacker/agentic-security-review-skill",
            "http://github.com/CompleteTech-Skills/agentic-security-review-skill",
            "https://github.com/CompleteTech-Skills/agentic-security-review-skill/",
            "https://github.com/CompleteTech-Skills/agentic-security-review-skill?tab=readme",
            "https://github.com/CompleteTech-Skills/agentic-security-review-skill.evil",
        ):
            with self.subTest(homepage=homepage):
                self.assertFalse(self.validator.is_expected_homepage(homepage))

    def test_homepage_links_are_consistent(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        match = re.search(r"(?m)^\s+homepage:\s*(\S+)\s*$", skill)
        self.assertIsNotNone(match, "SKILL.md must declare metadata.openclaw.homepage")
        homepage = match.group(1) if match else ""
        package = json.loads((ROOT / "skill-package.json").read_text(encoding="utf-8"))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        onboarding = (ROOT / "ONBOARDING.md").read_text(encoding="utf-8")
        repo_url = "https://github.com/CompleteTech-Skills/agentic-security-review-skill"

        self.assertEqual(package["repository"], "CompleteTech-Skills/agentic-security-review-skill")
        self.assertEqual(homepage, repo_url)
        for name, text in (("README.md", readme), ("ONBOARDING.md", onboarding)):
            with self.subTest(file=name):
                self.assertIn(repo_url, text)

    def test_local_markdown_resources_resolve_without_network(self) -> None:
        for doc_name in ("SKILL.md", "ONBOARDING.md"):
            document = ROOT / doc_name
            text = document.read_text(encoding="utf-8")
            destinations = re.findall(r"!?(?:\[[^\]]*\])\(([^)]+)\)", text)
            for destination in destinations:
                target = destination.split(maxsplit=1)[0].strip("<>")
                parsed = urlsplit(target)
                if parsed.scheme or parsed.netloc or not parsed.path:
                    continue
                path = (document.parent / parsed.path).resolve()
                with self.subTest(document=doc_name, target=target):
                    self.assertTrue(path.is_relative_to(ROOT), "local resource must remain in checkout")
                    self.assertTrue(path.exists(), f"missing local resource: {target}")


if __name__ == "__main__":
    unittest.main()
