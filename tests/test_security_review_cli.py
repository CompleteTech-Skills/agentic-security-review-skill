"""Offline unittest coverage for catalog metadata and Markdown CLI commands."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "render_security_review.py"
INDEX_JSON = ROOT / "references" / "template-index.json"
CATALOG_MD = ROOT / "references" / "security-catalog.md"
DECISION_TABLE_MD = ROOT / "references" / "use-case-decision-table.md"
SKILL_MD = ROOT / "SKILL.md"


def load_index() -> list[dict[str, str]]:
    data = json.loads(INDEX_JSON.read_text(encoding="utf-8"))
    return list(data["templates"])


def split_catalog_sections(text: str) -> list[tuple[str, str]]:
    """Independently split security-catalog.md into ordered (id, body) pairs."""
    sections: list[tuple[str, str]] = []
    current_id: str | None = None
    body_lines: list[str] = []

    for line in text.splitlines():
        if line.startswith("### "):
            if current_id is not None:
                sections.append((current_id, "\n".join(body_lines).strip()))
            current_id = line[4:].strip()
            body_lines = []
        elif current_id is not None:
            body_lines.append(line)

    if current_id is not None:
        sections.append((current_id, "\n".join(body_lines).strip()))

    return sections


def parse_selection_guide_ids(skill_text: str) -> list[str]:
    marker = "## Artifact Selection Guide"
    start = skill_text.find(marker)
    if start == -1:
        raise AssertionError("SKILL.md is missing Artifact Selection Guide section")
    after = skill_text[start + len(marker):]
    next_heading = after.find("\n## ")
    section = after if next_heading == -1 else after[:next_heading]
    return re.findall(r"use `([a-z0-9-]+)`", section)


def parse_decision_table_rows(table_text: str) -> list[tuple[str, list[str], list[str]]]:
    rows: list[tuple[str, list[str], list[str]]] = []
    for line in table_text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        cells = [cell.strip() for cell in stripped[1:-1].split("|")]
        if len(cells) < 3:
            continue
        if cells[0] == "Scenario" or set(cells[0]) <= {"-", " "}:
            continue
        primary = re.findall(r"`([a-z0-9-]+)`", cells[1])
        supporting = re.findall(r"`([a-z0-9-]+)`", cells[2])
        rows.append((cells[0], primary, supporting))
    return rows


def run_cli(
    args: list[str],
    *,
    script: Path = SCRIPT,
    cwd: Path = ROOT,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def snapshot_tree(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def make_isolated_checkout(base_dir: Path) -> Path:
    checkout = base_dir / "checkout"
    for rel in (
        "scripts/render_security_review.py",
        "references/security-catalog.md",
        "references/template-index.json",
    ):
        dest = checkout / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dest)
    return checkout


class CatalogMetadataTests(unittest.TestCase):
    def test_index_matches_catalog_and_selection_guide(self) -> None:
        templates = load_index()
        index_ids = [item["id"] for item in templates]

        self.assertEqual(len(index_ids), 20)
        self.assertEqual(len(set(index_ids)), 20)
        for item in templates:
            with self.subTest(template=item["id"]):
                self.assertTrue(item["id"])
                self.assertTrue(item["stage"])
                self.assertTrue(item["type"])

        sections = split_catalog_sections(CATALOG_MD.read_text(encoding="utf-8"))
        catalog_ids = [template_id for template_id, _ in sections]
        self.assertEqual(len(catalog_ids), len(set(catalog_ids)))
        self.assertEqual(catalog_ids, index_ids)

        guide_ids = parse_selection_guide_ids(SKILL_MD.read_text(encoding="utf-8"))
        self.assertEqual(len(guide_ids), len(set(guide_ids)))
        self.assertEqual(guide_ids, index_ids)

    def test_decision_table_references_resolve(self) -> None:
        valid_ids = {item["id"] for item in load_index()}
        rows = parse_decision_table_rows(DECISION_TABLE_MD.read_text(encoding="utf-8"))
        self.assertGreater(len(rows), 0)

        for scenario, primary, supporting in rows:
            with self.subTest(scenario=scenario):
                self.assertGreater(len(primary), 0)
                self.assertGreater(len(supporting), 0)
                for artifact_id in (*primary, *supporting):
                    self.assertIn(artifact_id, valid_ids)


class ListingCommandTests(unittest.TestCase):
    def setUp(self) -> None:
        self.templates = load_index()

    def test_list_order_and_tsv_format(self) -> None:
        result = run_cli(["--list"])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        expected = [f"{item['id']}\t{item['stage']}\t{item['type']}" for item in self.templates]
        self.assertEqual(result.stdout.splitlines(), expected)

    def test_list_filters_by_stage(self) -> None:
        stages = sorted({item["stage"] for item in self.templates})
        for stage in stages:
            with self.subTest(stage=stage):
                result = run_cli(["--list", "--stage", stage])
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, "")
                expected = [
                    f"{item['id']}\t{item['stage']}\t{item['type']}"
                    for item in self.templates
                    if item["stage"] == stage
                ]
                self.assertEqual(result.stdout.splitlines(), expected)

    def test_list_filters_by_type(self) -> None:
        types = sorted({item["type"] for item in self.templates})
        for artifact_type in types:
            with self.subTest(type=artifact_type):
                result = run_cli(["--list", "--type", artifact_type])
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, "")
                expected = [
                    f"{item['id']}\t{item['stage']}\t{item['type']}"
                    for item in self.templates
                    if item["type"] == artifact_type
                ]
                self.assertEqual(result.stdout.splitlines(), expected)

    def test_list_intersecting_filters(self) -> None:
        cases = (
            ("launch", "checklist", ["production-readiness-security-checklist", "launch-blocker-checklist"]),
            ("data", "review", ["data-exposure-review", "data-retention-review"]),
            ("permissions", "checklist", ["sandbox-least-privilege-checklist"]),
        )
        for stage, artifact_type, expected_ids in cases:
            with self.subTest(stage=stage, type=artifact_type):
                result = run_cli(["--list", "--stage", stage, "--type", artifact_type])
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, "")
                got_ids = [line.split("\t")[0] for line in result.stdout.splitlines()]
                self.assertEqual(got_ids, expected_ids)

    def test_list_empty_results(self) -> None:
        for args in (
            ["--list", "--stage", "launch", "--type", "memo"],
            ["--list", "--stage", "nonexistent-stage"],
            ["--list", "--type", "nonexistent-type"],
        ):
            with self.subTest(args=args):
                result = run_cli(args)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, "")


class RenderMarkdownTests(unittest.TestCase):
    def test_render_every_template_matches_independent_catalog_split(self) -> None:
        sections = split_catalog_sections(CATALOG_MD.read_text(encoding="utf-8"))
        section_map = dict(sections)
        templates = load_index()
        all_headings = [f"### {item['id']}" for item in templates]

        for item in templates:
            template_id = item["id"]
            with self.subTest(template=template_id):
                result = run_cli(["--template", template_id, "--no-pdf"])
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, "")
                self.assertEqual(result.stdout, section_map[template_id] + "\n")
                for heading in all_headings:
                    self.assertNotIn(heading, result.stdout)

    def test_intake_synthetic_inputs_and_untouched_placeholders(self) -> None:
        result = run_cli([
            "--template",
            "agentic-risk-intake",
            "--no-pdf",
            "--var",
            "client_name=Northwind Synthetic",
            "--var",
            "workflow=support triage agent",
            "--var",
            "prepared_by=Review Team",
        ])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertIn("Client: Northwind Synthetic", result.stdout)
        self.assertIn("Workflow: support triage agent", result.stdout)
        self.assertIn("Prepared by: Review Team", result.stdout)
        self.assertIn("Date: {date}", result.stdout)

    def test_signoff_embedded_equals_unicode_untouched_and_repeated_runs(self) -> None:
        args = [
            "--template",
            "security-signoff-memo",
            "--no-pdf",
            "--var",
            "client_name=Café Zürich — 日本語",
            "--var",
            "workflow=triage=v2=pilot",
            "--var",
            "unused_extra=should_not_appear",
        ]
        first = run_cli(args)
        second = run_cli(args)

        self.assertEqual(first.returncode, 0)
        self.assertEqual(first.stderr, "")
        self.assertIn("Client: Café Zürich — 日本語", first.stdout)
        self.assertIn("Workflow: triage=v2=pilot", first.stdout)
        self.assertIn("Date: {date}", first.stdout)
        self.assertNotIn("should_not_appear", first.stdout)

        self.assertEqual(second.returncode, first.returncode)
        self.assertEqual(second.stderr, first.stderr)
        self.assertEqual(second.stdout, first.stdout)

    def test_isolated_checkout_no_writes_with_explicit_outputs(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sec-review-cli-") as tmp:
            base = Path(tmp)
            checkout = make_isolated_checkout(base)
            script = checkout / "scripts" / "render_security_review.py"
            out_dir = base / "explicit-outputs"
            out_pdf = out_dir / "artifact.pdf"
            out_md = out_dir / "artifact.md"
            out_png = out_dir / "artifact.png"
            before = snapshot_tree(checkout)

            listing = run_cli(["--list"], script=script, cwd=checkout)
            self.assertEqual(listing.returncode, 0)
            self.assertEqual(listing.stderr, "")
            self.assertEqual(len(listing.stdout.splitlines()), 20)

            rendered = run_cli(
                [
                    "--template",
                    "agentic-risk-intake",
                    "--no-pdf",
                    "--out",
                    str(out_pdf),
                    "--markdown-out",
                    str(out_md),
                    "--png",
                    str(out_png),
                    "--var",
                    "client_name=Isolated Synthetic",
                ],
                script=script,
                cwd=checkout,
            )
            self.assertEqual(rendered.returncode, 0)
            self.assertEqual(rendered.stderr, "")
            self.assertIn("Client: Isolated Synthetic", rendered.stdout)

            self.assertFalse(out_pdf.exists())
            self.assertFalse(out_md.exists())
            self.assertFalse(out_png.exists())
            self.assertFalse(out_dir.exists())
            self.assertFalse((checkout / "output").exists())
            self.assertEqual(snapshot_tree(checkout), before)


class CliErrorHandlingTests(unittest.TestCase):
    def test_missing_selection_fails_cleanly(self) -> None:
        result = run_cli([])
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.strip())

    def test_unknown_template_returns_exit_2_without_writes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sec-review-cli-") as tmp:
            base = Path(tmp)
            checkout = make_isolated_checkout(base)
            script = checkout / "scripts" / "render_security_review.py"
            out_pdf = base / "should-not-exist.pdf"
            out_md = base / "should-not-exist.md"
            before = snapshot_tree(checkout)

            result = run_cli(
                [
                    "--template",
                    "does-not-exist",
                    "--no-pdf",
                    "--out",
                    str(out_pdf),
                    "--markdown-out",
                    str(out_md),
                ],
                script=script,
                cwd=checkout,
            )
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertIn("Unknown template: does-not-exist", result.stderr)
            self.assertFalse(out_pdf.exists())
            self.assertFalse(out_md.exists())
            self.assertEqual(snapshot_tree(checkout), before)

    def test_malformed_variables_fail_without_stdout_or_writes(self) -> None:
        cases = (
            ("missing_equals", "broken"),
            ("empty_key", "=value"),
            ("whitespace_key", "   =value"),
        )
        with tempfile.TemporaryDirectory(prefix="sec-review-cli-") as tmp:
            base = Path(tmp)
            checkout = make_isolated_checkout(base)
            script = checkout / "scripts" / "render_security_review.py"
            out_pdf = base / "malformed.pdf"
            out_md = base / "malformed.md"
            before = snapshot_tree(checkout)

            for label, bad_var in cases:
                with self.subTest(case=label):
                    result = run_cli(
                        [
                            "--template",
                            "agentic-risk-intake",
                            "--no-pdf",
                            "--var",
                            bad_var,
                            "--out",
                            str(out_pdf),
                            "--markdown-out",
                            str(out_md),
                        ],
                        script=script,
                        cwd=checkout,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")
                    self.assertTrue(result.stderr.strip())
                    self.assertFalse(out_pdf.exists())
                    self.assertFalse(out_md.exists())
                    self.assertEqual(snapshot_tree(checkout), before)


if __name__ == "__main__":
    unittest.main()
