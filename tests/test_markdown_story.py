from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

try:
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.units import inch
    from reportlab.platypus import ListFlowable, ListItem, PageBreak, Paragraph, Table
except ModuleNotFoundError as exc:
    if exc.name == "reportlab" or (exc.name and exc.name.startswith("reportlab.")):
        raise unittest.SkipTest(f"reportlab is required for markdown_to_story tests: {exc}") from exc
    raise


REPO_ROOT = Path(__file__).resolve().parents[1]
RENDER_PDF_PATH = REPO_ROOT / "scripts" / "render_pdf.py"


def _load_render_pdf():
    spec = importlib.util.spec_from_file_location("render_pdf_under_test", RENDER_PDF_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load module from {RENDER_PDF_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


render_pdf = _load_render_pdf()


def _paragraph_text(paragraph: Paragraph) -> str:
    return paragraph.getPlainText().replace("\xa0", " ").strip()


def _table_rows_text(table: Table) -> list[list[str]]:
    return [[_paragraph_text(cell) for cell in row] for row in table._cellvalues]


def _list_items_text(flowable: ListFlowable) -> list[str]:
    texts: list[str] = []
    for entry in flowable._flowables:
        if isinstance(entry, ListItem):
            for child in entry._flowables:
                if isinstance(child, Paragraph):
                    texts.append(_paragraph_text(child))
        elif isinstance(entry, Paragraph):
            texts.append(_paragraph_text(entry))
    return texts


def _significant(story: list[object]) -> list[object]:
    return [f for f in story if isinstance(f, (Paragraph, ListFlowable, Table, PageBreak))]


class MarkdownStoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.pal = render_pdf.palette()
        self.styles = render_pdf.make_styles(self.pal)
        self.available = LETTER[0] - 2 * 0.72 * inch

    def _render(self, markdown: str) -> list[object]:
        return render_pdf.markdown_to_story(markdown, self.styles, self.available, self.pal)

    def test_heading_levels_stay_distinct(self) -> None:
        md = "# Security Review\n\n## Scope\n\n### Retrieval Boundary\n"
        headings = [f for f in _significant(self._render(md)) if isinstance(f, Paragraph)]

        self.assertEqual([_paragraph_text(p) for p in headings], ["Security Review", "Scope", "Retrieval Boundary"])
        style_names = [p.style.name for p in headings]
        self.assertEqual(style_names, [self.styles["Title"].name, self.styles["Heading2"].name, self.styles["Heading3"].name])
        self.assertEqual(len(set(style_names)), 3)
        self.assertGreater(headings[0].style.fontSize, headings[1].style.fontSize)
        self.assertGreater(headings[1].style.fontSize, headings[2].style.fontSize)

    def test_numbered_sections_retain_labels(self) -> None:
        md = "## 1. Access Scope\n\n## 12. Rollback Plan\n\n## Unnumbered Summary\n"
        headings = [f for f in _significant(self._render(md)) if isinstance(f, Paragraph)]

        self.assertEqual(len(headings), 3)
        for heading in headings:
            self.assertEqual(heading.style.name, self.styles["Heading2"].name)

        first, second, third = (_paragraph_text(p) for p in headings)
        self.assertIn("01", first)
        self.assertIn("Access Scope", first)
        self.assertIn("12", second)
        self.assertIn("Rollback Plan", second)
        self.assertEqual(third, "Unnumbered Summary")

    def test_ordinary_lines_join_into_paragraphs(self) -> None:
        md = (
            "Reviewers confirm tool scopes\n"
            "before granting pilot access.\n"
            "\n"
            "Owner records signoff\n"
            "with verified evidence.\n"
        )
        paragraphs = [f for f in _significant(self._render(md)) if isinstance(f, Paragraph)]

        self.assertEqual(len(paragraphs), 2)
        self.assertTrue(all(p.style.name == self.styles["Body"].name for p in paragraphs))
        self.assertEqual(_paragraph_text(paragraphs[0]), "Reviewers confirm tool scopes before granting pilot access.")
        self.assertEqual(_paragraph_text(paragraphs[1]), "Owner records signoff with verified evidence.")

    def test_bold_spans_and_literal_xml_characters(self) -> None:
        md = (
            "Check **least privilege** for read & write <prod> paths.\n"
            "\n"
            "Verify __approval gate__ before exporting A & B > C.\n"
        )
        paragraphs = [f for f in _significant(self._render(md)) if isinstance(f, Paragraph)]

        self.assertEqual(len(paragraphs), 2)
        self.assertIn("<b>least privilege</b>", paragraphs[0].text)
        self.assertIn("&amp;", paragraphs[0].text)
        self.assertIn("&lt;prod&gt;", paragraphs[0].text)
        self.assertEqual(_paragraph_text(paragraphs[0]), "Check least privilege for read & write <prod> paths.")

        self.assertIn("<b>approval gate</b>", paragraphs[1].text)
        self.assertIn("&amp;", paragraphs[1].text)
        self.assertIn("&gt;", paragraphs[1].text)
        self.assertEqual(_paragraph_text(paragraphs[1]), "Verify approval gate before exporting A & B > C.")

    def test_consecutive_bullets_stay_together(self) -> None:
        md = "- Restrict API scope\n- Rotate pilot token\n- Log approval decision\n"
        blocks = _significant(self._render(md))

        self.assertEqual(len(blocks), 1)
        self.assertIsInstance(blocks[0], ListFlowable)
        self.assertEqual(
            _list_items_text(blocks[0]),
            ["Restrict API scope", "Rotate pilot token", "Log approval decision"],
        )

    def test_quote_lines_form_one_callout(self) -> None:
        md = "> Do not enable external writes\n> until the owner signs off.\n"
        blocks = _significant(self._render(md))

        self.assertEqual(len(blocks), 1)
        self.assertIsInstance(blocks[0], Table)
        rows = _table_rows_text(blocks[0])
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(rows[0]), 1)
        self.assertEqual(rows[0][0], "Do not enable external writes until the owner signs off.")

    def test_table_removes_separator_and_preserves_order(self) -> None:
        md = (
            "| Control | Status | Owner |\n"
            "| --- | :---: | ---: |\n"
            "| Tool inventory | **Verified** | Security |\n"
            "| Data export <raw> & logs | Pending | Ops |\n"
        )
        blocks = _significant(self._render(md))

        self.assertEqual(len(blocks), 1)
        self.assertIsInstance(blocks[0], Table)
        table = blocks[0]
        rows = _table_rows_text(table)
        self.assertEqual(
            rows,
            [
                ["Control", "Status", "Owner"],
                ["Tool inventory", "Verified", "Security"],
                ["Data export <raw> & logs", "Pending", "Ops"],
            ],
        )
        for header_cell in table._cellvalues[0]:
            self.assertEqual(header_cell.style.name, self.styles["TableHeader"].name)
        for data_row in table._cellvalues[1:]:
            for data_cell in data_row:
                self.assertEqual(data_cell.style.name, self.styles["TableCell"].name)
        self.assertIn("<b>Verified</b>", table._cellvalues[1][1].text)

    def test_page_break_splits_content_and_resumes(self) -> None:
        md = "Before break summary.\n\n[PAGE_BREAK]\n\nAfter break appendix.\n"
        blocks = _significant(self._render(md))

        self.assertEqual(len(blocks), 3)
        self.assertIsInstance(blocks[0], Paragraph)
        self.assertIsInstance(blocks[1], PageBreak)
        self.assertIsInstance(blocks[2], Paragraph)
        self.assertEqual(_paragraph_text(blocks[0]), "Before break summary.")
        self.assertEqual(_paragraph_text(blocks[2]), "After break appendix.")

    def test_adjacent_blocks_without_blank_lines(self) -> None:
        md = (
            "Intro line before list.\n"
            "- First control\n"
            "- Second control\n"
            "Intro line before quote.\n"
            "> Hold launch pending review\n"
            "> with documented owner approval.\n"
            "Intro line before table.\n"
            "| Area | Result |\n"
            "| --- | --- |\n"
            "| Permissions | Pass |\n"
            "Intro line before break.\n"
            "[PAGE_BREAK]\n"
            "Content after break.\n"
        )
        blocks = _significant(self._render(md))

        expected_types = [
            Paragraph,
            ListFlowable,
            Paragraph,
            Table,
            Paragraph,
            Table,
            Paragraph,
            PageBreak,
            Paragraph,
        ]
        self.assertEqual([type(b) for b in blocks], expected_types)

        self.assertEqual(_paragraph_text(blocks[0]), "Intro line before list.")
        self.assertEqual(_list_items_text(blocks[1]), ["First control", "Second control"])

        self.assertEqual(_paragraph_text(blocks[2]), "Intro line before quote.")
        self.assertEqual(
            _table_rows_text(blocks[3]),
            [["Hold launch pending review with documented owner approval."]],
        )

        self.assertEqual(_paragraph_text(blocks[4]), "Intro line before table.")
        self.assertEqual(
            _table_rows_text(blocks[5]),
            [["Area", "Result"], ["Permissions", "Pass"]],
        )

        self.assertEqual(_paragraph_text(blocks[6]), "Intro line before break.")
        self.assertEqual(_paragraph_text(blocks[8]), "Content after break.")


if __name__ == "__main__":
    unittest.main()
