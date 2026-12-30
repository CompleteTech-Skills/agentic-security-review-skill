"""Offline unittest coverage for the review event to artifact selection path."""
from collections import Counter
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL_SOURCE = "SKILL.md"
TABLE_SOURCE = "references/use-case-decision-table.md"
LIFECYCLE_SOURCE = "references/security-lifecycle.md"
INDEX_SOURCE = "references/template-index.json"

INDEX_COUNT = 20
EXPECTED_INTAKE_ID = "agentic-risk-intake"
REPRESENTATIVE_DECISIONS = {
    "Email, calendar, chat, filesystem, payment, or production action": (
        "external-action-review",
        "approval-gate-audit",
    ),
    "Need evidence for launch decision": (
        "launch-blocker-checklist",
        "security-signoff-memo",
    ),
    "Incident or near miss": (
        "incident-response-plan",
        "human-escalation-procedure",
    ),
}

_BACKTICK_ID_RE = re.compile(r"`([^`]+)`")
_GUIDE_USE_RE = re.compile(r"^- .+?:\s*use\s+`([^`]+)`\.?\s*$")
_INTAKE_USE_RE = re.compile(r"\bUse\s+`([^`]+)`\.?")
_TABLE_SEPARATOR_RE = re.compile(r"^\|(?:\s*:?-{3,}:?\s*\|)+$")


def _extract_section(markdown: str, heading: str) -> str | None:
    """Return the body of an exact '## <heading>' section, ignoring code fences."""
    lines = markdown.splitlines()
    target = f"## {heading}"
    in_fence = False
    start = None

    for idx, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if stripped == target:
            start = idx + 1
            break

    if start is None:
        return None

    in_fence = False
    body: list[str] = []
    for line in lines[start:]:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            body.append(line)
            continue
        if not in_fence and stripped.startswith("## "):
            break
        body.append(line)
    return "\n".join(body)


def _split_markdown_row(line: str) -> list[str]:
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|")):
        return []
    return [cell.strip() for cell in stripped[1:-1].split("|")]


def load_index_ids(index_data: object) -> tuple[list[str], list[str]]:
    """Return (ids, errors) extracted from template-index.json."""
    errors: list[str] = []
    if not isinstance(index_data, dict):
        return [], [f"{INDEX_SOURCE}: root must be a JSON object"]
    templates = index_data.get("templates")
    if not isinstance(templates, list) or not templates:
        return [], [f"{INDEX_SOURCE}: 'templates' must be a non-empty list"]

    ids: list[str] = []
    for position, entry in enumerate(templates, start=1):
        if not isinstance(entry, dict):
            errors.append(f"{INDEX_SOURCE}: template entry {position} must be an object")
            continue
        template_id = entry.get("id")
        if not isinstance(template_id, str) or not template_id.strip():
            errors.append(f"{INDEX_SOURCE}: template entry {position} is missing a non-empty id")
            continue
        ids.append(template_id.strip())

    duplicates = sorted(item for item, count in Counter(ids).items() if count > 1)
    for dup in duplicates:
        errors.append(f"{INDEX_SOURCE}: duplicate template id '{dup}'")
    return ids, errors


def parse_artifact_selection_guide(skill_text: str) -> tuple[list[str], list[str]]:
    """Parse artifact IDs listed as bullet choices under '## Artifact Selection Guide'."""
    section = _extract_section(skill_text, "Artifact Selection Guide")
    if section is None:
        return [], [f"{SKILL_SOURCE}: missing '## Artifact Selection Guide' section"]

    choices: list[str] = []
    errors: list[str] = []
    in_fence = False

    for line_no, line in enumerate(section.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not stripped.startswith("- "):
            continue
        match = _GUIDE_USE_RE.match(stripped)
        if not match:
            errors.append(f"{SKILL_SOURCE}: guide line {line_no} does not name an artifact id: {stripped}")
            continue
        choices.append(match.group(1).strip())

    if not choices and not errors:
        errors.append(f"{SKILL_SOURCE}: '## Artifact Selection Guide' contains no artifact choices")
    return choices, errors


def parse_decision_table(table_text: str) -> tuple[list[tuple[str, str, str]], list[str]]:
    """Parse (scenario, primary_id, supporting_id) rows from the use-case decision table."""
    lines = table_text.splitlines()
    header_index = None
    primary_col = supporting_col = scenario_col = None

    for idx, line in enumerate(lines):
        cells = _split_markdown_row(line)
        if not cells:
            continue
        lowered = [cell.lower() for cell in cells]
        if "scenario" in lowered and "primary artifact" in lowered and "supporting artifact" in lowered:
            scenario_col = lowered.index("scenario")
            primary_col = lowered.index("primary artifact")
            supporting_col = lowered.index("supporting artifact")
            header_index = idx
            break

    if header_index is None or scenario_col is None or primary_col is None or supporting_col is None:
        return [], [
            f"{TABLE_SOURCE}: missing table with Scenario, Primary Artifact, and Supporting Artifact columns"
        ]

    row_start = header_index + 1
    if row_start < len(lines) and _TABLE_SEPARATOR_RE.match(lines[row_start].strip()):
        row_start += 1

    rows: list[tuple[str, str, str]] = []
    errors: list[str] = []
    required_width = max(scenario_col, primary_col, supporting_col) + 1

    for offset, line in enumerate(lines[row_start:], start=1):
        stripped = line.strip()
        if not stripped or not stripped.startswith("|"):
            break
        cells = _split_markdown_row(stripped)
        if len(cells) < required_width:
            errors.append(f"{TABLE_SOURCE}: row {offset} is empty or missing required columns")
            continue

        scenario = cells[scenario_col].strip()
        primary_cell = cells[primary_col].strip()
        supporting_cell = cells[supporting_col].strip()

        if not scenario or not primary_cell or not supporting_cell:
            errors.append(f"{TABLE_SOURCE}: row {offset} has an empty Scenario, Primary, or Supporting cell")
            continue

        primary_ids = _BACKTICK_ID_RE.findall(primary_cell)
        supporting_ids = _BACKTICK_ID_RE.findall(supporting_cell)
        if len(primary_ids) != 1 or not primary_ids[0].strip():
            errors.append(
                f"{TABLE_SOURCE}: row {offset} ('{scenario}') must name one backticked Primary Artifact id"
            )
            continue
        if len(supporting_ids) != 1 or not supporting_ids[0].strip():
            errors.append(
                f"{TABLE_SOURCE}: row {offset} ('{scenario}') must name one backticked Supporting Artifact id"
            )
            continue

        rows.append((scenario, primary_ids[0].strip(), supporting_ids[0].strip()))

    if not rows and not errors:
        errors.append(f"{TABLE_SOURCE}: decision table contains no data rows")
    return rows, errors


def parse_intake_reference(lifecycle_text: str) -> tuple[str | None, list[str]]:
    """Parse the intake artifact ID from '## 1. Intake' in references/security-lifecycle.md."""
    section = _extract_section(lifecycle_text, "1. Intake")
    if section is None:
        return None, [f"{LIFECYCLE_SOURCE}: missing '## 1. Intake' section"]

    matches: list[str] = []
    in_fence = False
    for line in section.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        matches.extend(item.strip() for item in _INTAKE_USE_RE.findall(line) if item.strip())

    if len(matches) != 1:
        return None, [
            f"{LIFECYCLE_SOURCE}: '## 1. Intake' must name one intake artifact id (found {len(matches)})"
        ]
    return matches[0], []


def validate_selection(
    skill_text: str,
    table_text: str,
    lifecycle_text: str,
    index_data: object,
) -> list[str]:
    """Validate consistency across template index, selection guide, decision table, and lifecycle intake."""
    index_ids, errors = load_index_ids(index_data)
    known_ids = set(index_ids)

    guide_choices, guide_errors = parse_artifact_selection_guide(skill_text)
    errors.extend(guide_errors)
    if guide_choices:
        counts = Counter(guide_choices)
        for dup in sorted(item for item, count in counts.items() if count > 1):
            errors.append(f"{SKILL_SOURCE}: duplicate choice '{dup}' in Artifact Selection Guide")
        for unknown in sorted(item for item in counts if item not in known_ids):
            errors.append(f"{SKILL_SOURCE}: unknown artifact id '{unknown}' in Artifact Selection Guide")
        for missing in sorted(known_ids - set(counts)):
            errors.append(f"{SKILL_SOURCE}: missing indexed artifact id '{missing}' in Artifact Selection Guide")

    table_rows, table_errors = parse_decision_table(table_text)
    errors.extend(table_errors)
    seen_scenarios: set[str] = set()
    for row_no, (scenario, primary, supporting) in enumerate(table_rows, start=1):
        if scenario in seen_scenarios:
            errors.append(f"{TABLE_SOURCE}: duplicate scenario '{scenario}' at row {row_no}")
        seen_scenarios.add(scenario)
        if primary == supporting:
            errors.append(
                f"{TABLE_SOURCE}: row {row_no} ('{scenario}') uses '{primary}' for both primary and supporting"
            )
        if primary not in known_ids:
            errors.append(f"{TABLE_SOURCE}: row {row_no} ('{scenario}') has unknown primary artifact '{primary}'")
        if supporting not in known_ids:
            errors.append(
                f"{TABLE_SOURCE}: row {row_no} ('{scenario}') has unknown supporting artifact '{supporting}'"
            )

    intake_id, intake_errors = parse_intake_reference(lifecycle_text)
    errors.extend(intake_errors)
    if intake_id is not None and intake_id not in known_ids:
        errors.append(f"{LIFECYCLE_SOURCE}: unknown intake artifact id '{intake_id}' in '## 1. Intake'")

    return errors


class ReviewSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.skill_text = (ROOT / SKILL_SOURCE).read_text(encoding="utf-8")
        cls.table_text = (ROOT / TABLE_SOURCE).read_text(encoding="utf-8")
        cls.lifecycle_text = (ROOT / LIFECYCLE_SOURCE).read_text(encoding="utf-8")
        cls.index_data = json.loads((ROOT / INDEX_SOURCE).read_text(encoding="utf-8"))

    def test_repository_selection_contract_is_valid(self) -> None:
        index_ids, index_errors = load_index_ids(self.index_data)
        self.assertEqual(index_errors, [])
        self.assertEqual(len(index_ids), INDEX_COUNT)

        errors = validate_selection(self.skill_text, self.table_text, self.lifecycle_text, self.index_data)
        self.assertEqual(errors, [])

    def test_guide_covers_all_indexed_choices_once_each(self) -> None:
        index_ids, _ = load_index_ids(self.index_data)
        choices, errors = parse_artifact_selection_guide(self.skill_text)
        self.assertEqual(errors, [])
        self.assertEqual(len(choices), INDEX_COUNT)
        self.assertEqual(Counter(choices), Counter(index_ids))

    def test_decision_table_representative_pairs_and_selectivity(self) -> None:
        index_ids, _ = load_index_ids(self.index_data)
        rows, errors = parse_decision_table(self.table_text)
        self.assertEqual(errors, [])

        by_scenario = {scenario: (primary, supporting) for scenario, primary, supporting in rows}
        for scenario, expected_pair in REPRESENTATIVE_DECISIONS.items():
            with self.subTest(scenario=scenario):
                self.assertIn(scenario, by_scenario)
                self.assertEqual(by_scenario[scenario], expected_pair)

        # Keep the decision table selective rather than mirroring every indexed template as a row.
        self.assertLess(len(rows), len(index_ids))
        primary_ids = {primary for _, primary, _ in rows}
        self.assertLess(len(primary_ids), len(index_ids))

    def test_lifecycle_intake_points_to_risk_intake(self) -> None:
        intake_id, errors = parse_intake_reference(self.lifecycle_text)
        self.assertEqual(errors, [])
        self.assertEqual(intake_id, EXPECTED_INTAKE_ID)

    def test_parser_ignores_unrelated_commands_and_inline_examples(self) -> None:
        skill_with_noise = (
            self.skill_text
            + "\n## Renderer\n\n"
            + "```bash\npython3 scripts/render_security_review.py --template `not-a-real-id`\n```\n"
            + "\nInline example: `ignored-inline-id`.\n"
        )
        table_with_noise = (
            self.table_text.replace(
                "| New agent launch |",
                "| New agent launch (e.g., `ignored-scenario-example`) |",
                1,
            )
            + "\n\n```bash\npython3 scripts/render_security_review.py --template `ignored-command-id`\n```\n"
            + "\nInline note: `also-ignored`.\n"
        )
        lifecycle_with_noise = (
            self.lifecycle_text
            + "\n## 7. Notes\n\nUse `ignored-later-section-id` only in examples.\n"
        )

        errors = validate_selection(skill_with_noise, table_with_noise, lifecycle_with_noise, self.index_data)
        self.assertEqual(errors, [])

    def test_missing_sections_report_source(self) -> None:
        skill_missing = self.skill_text.replace("## Artifact Selection Guide", "## Other Guide", 1)
        errors = validate_selection(skill_missing, self.table_text, self.lifecycle_text, self.index_data)
        self.assertTrue(any(SKILL_SOURCE in err and "Artifact Selection Guide" in err for err in errors), errors)

        table_missing = "# Empty Document\n\nNo table here.\n"
        errors = validate_selection(self.skill_text, table_missing, self.lifecycle_text, self.index_data)
        self.assertTrue(any(TABLE_SOURCE in err and "missing table" in err for err in errors), errors)

        lifecycle_missing = self.lifecycle_text.replace("## 1. Intake", "## 1. Start", 1)
        errors = validate_selection(self.skill_text, self.table_text, lifecycle_missing, self.index_data)
        self.assertTrue(any(LIFECYCLE_SOURCE in err and "1. Intake" in err for err in errors), errors)

    def test_empty_row_and_empty_cell_report_table_source(self) -> None:
        table_with_empty_row = self.table_text.replace(
            "| New agent launch | `agentic-risk-intake` | `production-readiness-security-checklist` |",
            "| New agent launch | `agentic-risk-intake` | `production-readiness-security-checklist` |\n|  |  |  |",
            1,
        )
        errors = validate_selection(self.skill_text, table_with_empty_row, self.lifecycle_text, self.index_data)
        self.assertTrue(any(TABLE_SOURCE in err and "empty" in err for err in errors), errors)

    def test_duplicate_guide_choice_reports_skill_source(self) -> None:
        duplicate_line = "- Starting a new agentic workflow: use `agentic-risk-intake`."
        skill_with_duplicate = self.skill_text.replace(
            duplicate_line,
            f"{duplicate_line}\n{duplicate_line}",
            1,
        )
        errors = validate_selection(skill_with_duplicate, self.table_text, self.lifecycle_text, self.index_data)
        self.assertTrue(
            any(SKILL_SOURCE in err and "duplicate" in err and "agentic-risk-intake" in err for err in errors),
            errors,
        )

    def test_misspelled_references_report_source(self) -> None:
        skill_typo = self.skill_text.replace("`agentic-risk-intake`", "`agentic-risk-intak`", 1)
        errors = validate_selection(skill_typo, self.table_text, self.lifecycle_text, self.index_data)
        self.assertTrue(
            any(SKILL_SOURCE in err and "unknown" in err and "agentic-risk-intak" in err for err in errors),
            errors,
        )

        table_typo = self.table_text.replace("`approval-gate-audit`", "`approval-gate-audt`", 1)
        errors = validate_selection(self.skill_text, table_typo, self.lifecycle_text, self.index_data)
        self.assertTrue(
            any(TABLE_SOURCE in err and "unknown" in err and "approval-gate-audt" in err for err in errors),
            errors,
        )

        lifecycle_typo = self.lifecycle_text.replace("`agentic-risk-intake`", "`agentic-risk-intak`", 1)
        errors = validate_selection(self.skill_text, self.table_text, lifecycle_typo, self.index_data)
        self.assertTrue(
            any(LIFECYCLE_SOURCE in err and "unknown" in err and "agentic-risk-intak" in err for err in errors),
            errors,
        )

    def test_identical_primary_and_supporting_reports_table_source(self) -> None:
        same_pair = self.table_text.replace(
            "| Incident or near miss | `incident-response-plan` | `human-escalation-procedure` |",
            "| Incident or near miss | `incident-response-plan` | `incident-response-plan` |",
            1,
        )
        errors = validate_selection(self.skill_text, same_pair, self.lifecycle_text, self.index_data)
        self.assertTrue(
            any(TABLE_SOURCE in err and "both primary and supporting" in err for err in errors),
            errors,
        )

    def test_missing_indexed_choice_reports_skill_source(self) -> None:
        skill_missing_choice = self.skill_text.replace(
            "- Recording final approval status: use `security-signoff-memo`.\n",
            "",
            1,
        )
        errors = validate_selection(skill_missing_choice, self.table_text, self.lifecycle_text, self.index_data)
        self.assertTrue(
            any(SKILL_SOURCE in err and "missing indexed" in err and "security-signoff-memo" in err for err in errors),
            errors,
        )


if __name__ == "__main__":
    unittest.main()
