"""Unit and CLI tests for scripts/render_pdf.py using synthetic Markdown fixtures."""

from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
RENDER_PDF_PATH = REPO_ROOT / "scripts" / "render_pdf.py"
LOGO_PATH = REPO_ROOT / "assets" / "logo.png"

HAS_REPORTLAB = importlib.util.find_spec("reportlab") is not None
HAS_PYPDFIUM2 = importlib.util.find_spec("pypdfium2") is not None
HAS_PIL = importlib.util.find_spec("PIL") is not None

SYNTHETIC_MARKDOWN = """\
# Synthetic Security Brief

## 1. Review Scope

### Key Controls

This is a wrapped paragraph line one
continued onto line two with **bold text** and <tag> & literal "quotes".

- First control item
- Second control item with **emphasis**

| Control | Status |
| :--- | ---: |
| Approval gate | Active |
| Audit log | Verified |

> Callout line one
> continued on line two.

[PAGE_BREAK]

## 2. Post-Break Section

Unique page-two marker text with __alt bold__.
"""


def _load_render_pdf():
    spec = importlib.util.spec_from_file_location("render_pdf_under_test", RENDER_PDF_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _extract_pdf_pages_stdlib(pdf_bytes: bytes) -> int:
    """Count page objects in a ReportLab PDF without optional preview libraries."""
    return len(re.findall(rb"/Type\s*/Page\b(?!s)", pdf_bytes))


def _extract_pdf_text_pages(pdf_path: Path) -> List[str]:
    """Extract text per page with pypdfium2, closing native handles cleanly."""
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(str(pdf_path))
    try:
        texts: List[str] = []
        for idx in range(len(doc)):
            page = doc[idx]
            try:
                textpage = page.get_textpage()
                try:
                    texts.append(textpage.get_text_range())
                finally:
                    textpage.close()
            finally:
                page.close()
        return texts
    finally:
        doc.close()


def _render_cli(
    cwd: Path,
    markdown_path: Path,
    out_pdf: Path,
    *,
    logo: Optional[Path] = None,
    png: Optional[Path] = None,
    no_cover: bool = False,
    cols: Optional[int] = None,
    scale: float = 1.0,
) -> subprocess.CompletedProcess[str]:
    cmd = [
        sys.executable,
        str(RENDER_PDF_PATH),
        "--markdown",
        str(markdown_path),
        "--out",
        str(out_pdf),
        "--title",
        "Synthetic Security Report",
        "--doc-type",
        "SECURITY REVIEW",
        "--subtitle",
        "Prepared for <b>Example Org</b>",
        "--meta",
        "DOC NO.=SEC-SYN-001",
        "--meta",
        "DATE=2026-12-30",
        "--watermark",
        "SYNTHETIC TEST",
        "--footer",
        "CompleteTech Synthetic Test Footer",
        "--disclaimer",
        "Synthetic cover disclaimer marker.",
    ]
    if logo is not None:
        cmd.extend(["--logo", str(logo)])
    if png is not None:
        cmd.extend(["--png", str(png), "--scale", str(scale)])
    if cols is not None:
        cmd.extend(["--cols", str(cols)])
    if no_cover:
        cmd.append("--no-cover")
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)


def _mean_abs_diff(img_a, img_b) -> float:
    from PIL import ImageChops, ImageStat

    diff = ImageChops.difference(img_a, img_b)
    stat = ImageStat.Stat(diff)
    return sum(stat.mean) / len(stat.mean)


@unittest.skipUnless(HAS_REPORTLAB, "reportlab is not installed")
class RenderPdfMarkdownTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = _load_render_pdf()
        cls.pal = cls.mod.palette()
        cls.styles = cls.mod.make_styles(cls.pal)
        cls.available = 6.0 * 72.0

    def test_markdown_subset_content_and_block_ordering(self):
        from reportlab.platypus import ListFlowable, PageBreak, Paragraph, Spacer, Table

        story = self.mod.markdown_to_story(SYNTHETIC_MARKDOWN, self.styles, self.available, self.pal)
        blocks = [flow for flow in story if not isinstance(flow, Spacer)]

        expected_types = [
            Paragraph,     # # Synthetic Security Brief
            Paragraph,     # ## 1. Review Scope
            Paragraph,     # ### Key Controls
            Paragraph,     # wrapped paragraph
            ListFlowable,  # bullets
            Table,         # markdown table
            Table,         # > callout
            PageBreak,     # [PAGE_BREAK]
            Paragraph,     # ## 2. Post-Break Section
            Paragraph,     # page 2 paragraph
        ]
        self.assertEqual([type(b) for b in blocks], expected_types)

        self.assertEqual(blocks[0].getPlainText(), "Synthetic Security Brief")
        self.assertIn("01", blocks[1].text)
        self.assertIn("Review Scope", blocks[1].getPlainText())
        self.assertEqual(blocks[2].getPlainText(), "Key Controls")

        wrapped_text = blocks[3].text
        self.assertIn("wrapped paragraph line one continued onto line two", wrapped_text)
        self.assertIn("<b>bold text</b>", wrapped_text)
        self.assertIn("&lt;tag&gt; &amp; literal", wrapped_text)
        self.assertIn('"quotes"', wrapped_text)

        bullet_texts = [item._flowables[0].text for item in blocks[4]._flowables]
        self.assertEqual(
            bullet_texts,
            ["First control item", "Second control item with <b>emphasis</b>"],
        )

        table_cells = [[cell.getPlainText() for cell in row] for row in blocks[5]._cellvalues]
        self.assertEqual(
            table_cells,
            [
                ["Control", "Status"],
                ["Approval gate", "Active"],
                ["Audit log", "Verified"],
            ],
        )

        callout_para = blocks[6]._cellvalues[0][0]
        self.assertEqual(callout_para.getPlainText(), "Callout line one continued on line two.")

        self.assertIn("02", blocks[8].text)
        self.assertIn("Post-Break Section", blocks[8].getPlainText())
        self.assertIn("<b>alt bold</b>", blocks[9].text)

    def test_inline_markup_escapes_literals_and_preserves_breaks(self):
        rendered = self.mod.inline_markup("a < b & c > d<br/>**bold** __strong__")
        self.assertEqual(rendered, "a &lt; b &amp; c &gt; d<br/><b>bold</b> <b>strong</b>")

    def test_table_separator_handling_and_padding(self):
        lines = [
            "| Header A | Header B | Header C |",
            "| :--- | :---: | ---: |",
            "| Only one |",
            "| Val 1 | Val 2 | Val 3 |",
        ]
        self.assertTrue(self.mod.is_table_sep([":---", ":---:", "---:"]))
        self.assertFalse(self.mod.is_table_sep(["Approval gate", "Active"]))

        rows = self.mod.parse_table_rows(lines)
        self.assertEqual(
            rows,
            [
                ["Header A", "Header B", "Header C"],
                ["Only one"],
                ["Val 1", "Val 2", "Val 3"],
            ],
        )

        table = self.mod.make_table(lines, self.styles, self.available, self.pal)
        cells = [[cell.getPlainText() for cell in row] for row in table._cellvalues]
        self.assertEqual(
            cells,
            [
                ["Header A", "Header B", "Header C"],
                ["Only one", "", ""],
                ["Val 1", "Val 2", "Val 3"],
            ],
        )


@unittest.skipUnless(HAS_REPORTLAB, "reportlab is not installed")
class RenderPdfCliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.md_path = self.tmp / "input.md"
        self.md_path.write_text(SYNTHETIC_MARKDOWN, encoding="utf-8")

    def _assert_readable_pdf(self, pdf_path: Path, expected_pages: int) -> None:
        self.assertTrue(pdf_path.is_file(), f"missing PDF: {pdf_path}")
        raw = pdf_path.read_bytes()
        self.assertTrue(raw.startswith(b"%PDF-"), "PDF missing header")
        self.assertIn(b"%%EOF", raw[-1024:], "PDF missing EOF marker")
        self.assertEqual(_extract_pdf_pages_stdlib(raw), expected_pages)

    def test_cli_with_logo_and_cover(self):
        self.assertTrue(LOGO_PATH.is_file(), f"expected checkout logo at {LOGO_PATH}")
        out_pdf = self.tmp / "with_logo_cover.pdf"
        res = _render_cli(self.tmp, self.md_path, out_pdf, logo=LOGO_PATH, no_cover=False)
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self._assert_readable_pdf(out_pdf, expected_pages=3)

        if not HAS_PYPDFIUM2:
            self.skipTest("pypdfium2 is not installed; skipping PDF text transition assertions")

        pages = _extract_pdf_text_pages(out_pdf)
        self.assertEqual(len(pages), 3)
        # Cover page
        self.assertIn("Synthetic Security Report", pages[0])
        self.assertIn("Synthetic cover disclaimer marker.", pages[0])
        self.assertNotIn("Synthetic Security Brief", pages[0])
        # First body page
        self.assertIn("Synthetic Security Brief", pages[1])
        self.assertIn("wrapped paragraph line one", pages[1])
        self.assertIn("<tag> & literal", pages[1])
        self.assertIn("Approval gate", pages[1])
        self.assertIn("Callout line one", pages[1])
        self.assertNotIn("Unique page-two marker text", pages[1])
        # Second body page after explicit [PAGE_BREAK]
        self.assertIn("Post-Break Section", pages[2])
        self.assertIn("Unique page-two marker text", pages[2])
        self.assertNotIn("Approval gate", pages[2])

    def test_cli_without_logo_and_without_cover(self):
        out_pdf = self.tmp / "no_logo_no_cover.pdf"
        res = _render_cli(self.tmp, self.md_path, out_pdf, logo=None, no_cover=True)
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self._assert_readable_pdf(out_pdf, expected_pages=2)

        if not HAS_PYPDFIUM2:
            self.skipTest("pypdfium2 is not installed; skipping PDF text transition assertions")

        pages = _extract_pdf_text_pages(out_pdf)
        self.assertEqual(len(pages), 2)
        # Fallback logo badge and first body page without cover
        self.assertIn("CT", pages[0])
        self.assertNotIn("Synthetic cover disclaimer marker.", pages[0])
        self.assertIn("Synthetic Security Brief", pages[0])
        self.assertIn("Approval gate", pages[0])
        self.assertNotIn("Unique page-two marker text", pages[0])
        # Explicit [PAGE_BREAK] transition
        self.assertIn("Post-Break Section", pages[1])
        self.assertIn("Unique page-two marker text", pages[1])
        self.assertNotIn("Approval gate", pages[1])

    @unittest.skipUnless(HAS_PYPDFIUM2, "pypdfium2 is not installed")
    @unittest.skipUnless(HAS_PIL, "Pillow is not installed")
    def test_cli_multipage_montage_partial_final_row(self):
        import pypdfium2 as pdfium
        from PIL import Image

        out_pdf = self.tmp / "montage_source.pdf"
        out_png = self.tmp / "montage.png"
        cols = 2
        scale = 1.0
        gutter = 26
        border_width = 1
        bg = (244, 246, 251)

        res = _render_cli(
            self.tmp,
            self.md_path,
            out_pdf,
            logo=LOGO_PATH,
            png=out_png,
            no_cover=False,
            cols=cols,
            scale=scale,
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        self._assert_readable_pdf(out_pdf, expected_pages=3)
        self.assertTrue(out_png.is_file(), "montage PNG was not created")

        # Measure rendered single-page dimensions from the source PDF
        doc = pdfium.PdfDocument(str(out_pdf))
        try:
            page_sizes: List[Tuple[int, int]] = []
            for idx in range(len(doc)):
                page = doc[idx]
                try:
                    bmp = page.render(scale=scale)
                    pil_page = bmp.to_pil().convert("RGB")
                    page_sizes.append(pil_page.size)
                finally:
                    page.close()
        finally:
            doc.close()

        self.assertEqual(len(page_sizes), 3)
        pw, ph = page_sizes[0]
        cell_w, cell_h = pw + 2 * border_width, ph + 2 * border_width
        rows = (len(page_sizes) + cols - 1) // cols
        expected_w = gutter + cols * (cell_w + gutter)
        expected_h = gutter + rows * (cell_h + gutter)

        with Image.open(out_png) as montage:
            self.assertEqual(montage.format, "PNG")
            self.assertEqual(montage.size, (expected_w, expected_h))

            def crop_tile(index: int):
                row, col = divmod(index, cols)
                x = gutter + col * (cell_w + gutter) + border_width
                y = gutter + row * (cell_h + gutter) + border_width
                return montage.crop((x, y, x + pw, y + ph)).convert("RGB")

            tiles = [crop_tile(i) for i in range(3)]
            # Each distinct page must appear visibly different from the others
            self.assertGreater(_mean_abs_diff(tiles[0], tiles[1]), 0.5)
            self.assertGreater(_mean_abs_diff(tiles[0], tiles[2]), 0.5)
            self.assertGreater(_mean_abs_diff(tiles[1], tiles[2]), 0.5)

            # Every populated tile must differ from the blank canvas background
            blank = Image.new("RGB", (pw, ph), bg)
            for idx, tile in enumerate(tiles):
                self.assertGreater(_mean_abs_diff(tile, blank), 0.5, f"tile {idx} appears blank")

            # The trailing empty slot in the final partial row stays background-colored
            empty_slot = crop_tile(3)
            self.assertEqual(_mean_abs_diff(empty_slot, blank), 0.0)


if __name__ == "__main__":
    unittest.main()
