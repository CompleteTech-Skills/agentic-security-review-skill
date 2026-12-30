"""Focused regressions for the branded PDF page callbacks."""

import importlib.util
import unittest
from pathlib import Path


RENDER_PATH = Path(__file__).resolve().parents[1] / "scripts" / "render_pdf.py"
try:
    SPEC = importlib.util.spec_from_file_location("render_pdf", RENDER_PATH)
    assert SPEC and SPEC.loader
    render_pdf = importlib.util.module_from_spec(SPEC)
    SPEC.loader.exec_module(render_pdf)
except (ImportError, ModuleNotFoundError):
    render_pdf = None


class RecordingCanvas:
    """Record drawing operations without depending on PDF bytes or coordinates."""

    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        def record(*args, **kwargs):
            self.calls.append((name, args, kwargs))
        return record

    def strings(self):
        return [str(args[-1]) for name, args, _ in self.calls
                if name in {"drawString", "drawCentredString", "drawRightString"}]


@unittest.skipIf(render_pdf is None, "ReportLab is required for PDF branding callbacks")
class PdfPageBrandingTests(unittest.TestCase):
    def setUp(self):
        self.canvas = RecordingCanvas()
        self.doc = type("Doc", (), {"pagesize": (612, 792), "page": 3})()
        self.logo = Path(__file__).resolve().parents[1] / "assets" / "logo.png"
        self.cfg = {
            "watermark": "INTERNAL REVIEW", "footer": "Review copy",
            "doc_id": "REV-204", "meta": [("Reference", "REV-204"), ("Date", "2026-05-02")],
            "logo": self.logo, "title": "Safety Review",
        }
        self.pal = render_pdf.palette()

    def draw(self, first, cover):
        render_pdf.page_drawer(self.cfg, self.pal, first_page=first,
                               cover_first=cover)(self.canvas, self.doc)
        return self.canvas.strings()

    def test_cover_has_footer_without_letterhead(self):
        strings = self.draw(first=True, cover=True)
        self.assertIn("INTERNAL REVIEW", strings)
        self.assertIn("REV-204", strings)
        self.assertIn("Review copy", strings)
        self.assertIn("Page 3", strings)
        self.assertNotIn(render_pdf.BRAND["brand_name"], strings)
        self.assertNotIn("2026-05-02", strings)

    def test_first_page_without_cover_has_letterhead_and_metadata(self):
        strings = self.draw(first=True, cover=False)
        self.assertIn(render_pdf.BRAND["brand_name"], strings)
        self.assertIn(render_pdf.BRAND["brand_tagline"], strings)
        self.assertIn("REFERENCE", strings)
        self.assertIn("REV-204", strings)
        self.assertIn("DATE", strings)
        self.assertIn("2026-05-02", strings)
        self.assertIn("INTERNAL REVIEW", strings)
        self.assertIn("Review copy", strings)

    def test_subsequent_page_has_compact_title_reference_and_number(self):
        strings = self.draw(first=False, cover=False)
        self.assertIn("Safety Review", strings)
        self.assertIn("REV-204", strings)
        self.assertIn("Page 3", strings)
        self.assertIn("INTERNAL REVIEW", strings)
        self.assertNotIn("REFERENCE", strings)

    def test_empty_watermark_preserves_page_content(self):
        self.cfg["watermark"] = ""
        strings = self.draw(first=False, cover=False)
        self.assertNotIn("INTERNAL REVIEW", strings)
        self.assertIn("Safety Review", strings)
        self.assertIn("REV-204", strings)
        self.assertIn("Review copy", strings)
        self.assertIn("Page 3", strings)

    def test_cover_logo_uses_local_image_or_visible_fallback(self):
        flowable = render_pdf.LogoFlowable(self.logo, self.pal, size=72)
        flowable.canv = self.canvas
        flowable.draw()
        self.assertTrue(any(name == "drawImage" for name, _, _ in self.canvas.calls))

        self.canvas = RecordingCanvas()
        flowable = render_pdf.LogoFlowable(self.logo.parent / "missing-logo.png", self.pal, size=72)
        flowable.canv = self.canvas
        flowable.draw()
        strings = self.canvas.strings()
        self.assertIn("CT", strings)
        self.assertTrue(any(name == "roundRect" for name, _, _ in self.canvas.calls))

    def test_header_logo_uses_local_image_or_visible_fallback(self):
        render_pdf.draw_logo(self.canvas, 1, 1, 20, self.logo, self.pal)
        self.assertTrue(any(name == "drawImage" for name, _, _ in self.canvas.calls))

        self.canvas = RecordingCanvas()
        render_pdf.draw_logo(self.canvas, 1, 1, 20, self.logo.parent / "missing-logo.png", self.pal)
        self.assertIn("CT", self.canvas.strings())
        self.assertTrue(any(name == "roundRect" for name, _, _ in self.canvas.calls))


if __name__ == "__main__":
    unittest.main()
