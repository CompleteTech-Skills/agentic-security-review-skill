#!/usr/bin/env python3
"""Unit tests for the handoff from render_security_review.py to render_pdf.py."""

from __future__ import annotations

import builtins
import io
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import render_security_review  # noqa: E402


class RecordingRenderPdf:
    """In-memory replacement for scripts/render_pdf.py."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[object, ...]]] = []

    def make_module(self) -> types.ModuleType:
        mod = types.ModuleType("render_pdf")
        mod.build_pdf = self.build_pdf
        mod.montage = self.montage
        return mod

    def build_pdf(self, md: str, cfg: dict[str, object], out_path: Path) -> None:
        self.calls.append(("build_pdf", (md, cfg, out_path)))

    def montage(self, pdf_path: Path, png_path: Path) -> None:
        self.calls.append(("montage", (pdf_path, png_path)))


class ReviewOutputsHandoffTests(unittest.TestCase):
    """Verify CLI-to-PDF-engine handoff using temporary roots and synthetic data."""

    def setUp(self) -> None:
        self._orig_sys_path = list(sys.path)
        self._orig_argv = list(sys.argv)
        self.addCleanup(self._restore_runtime_state)

    def _restore_runtime_state(self) -> None:
        sys.path[:] = self._orig_sys_path
        sys.argv[:] = self._orig_argv

    def _run_main(
        self,
        argv: list[str],
        *,
        root: Path,
        fake_render_pdf: RecordingRenderPdf | None = None,
    ) -> tuple[int, str, str]:
        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()
        sys.argv = ["render_security_review.py", *argv]

        if fake_render_pdf is not None:
            module_patch = mock.patch.dict(sys.modules, {"render_pdf": fake_render_pdf.make_module()})
        else:
            module_patch = mock.patch.dict(sys.modules, {}, clear=False)

        with (
            mock.patch.object(render_security_review, "ROOT", root),
            module_patch,
            redirect_stdout(stdout_buf),
            redirect_stderr(stderr_buf),
        ):
            code = render_security_review.main()

        return code, stdout_buf.getvalue(), stderr_buf.getvalue()

    def test_default_template_handoff_uses_derived_metadata_and_local_logo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            logo_path = root / "assets" / "logo.png"
            logo_path.parent.mkdir(parents=True, exist_ok=True)
            logo_path.write_bytes(b"synthetic-logo-bytes")

            recorder = RecordingRenderPdf()
            code, stdout, stderr = self._run_main(
                [
                    "--template",
                    "agentic-risk-intake",
                    "--var",
                    "client_name=Example Corp",
                    "--var",
                    "workflow=Ticket Triage",
                    "--var",
                    "prepared_by=Test Reviewer",
                    "--var",
                    "date=2026-12-30",
                ],
                root=root,
                fake_render_pdf=recorder,
            )

            expected_pdf = root / "output" / "agentic-risk-intake.pdf"
            self.assertEqual(code, 0)
            self.assertTrue(expected_pdf.parent.is_dir())
            self.assertEqual(len(recorder.calls), 1)

            op, (md, cfg, out_path) = recorder.calls[0]
            self.assertEqual(op, "build_pdf")
            self.assertEqual(out_path, expected_pdf)
            self.assertEqual(stdout, md + "\n")
            self.assertIn("Client: Example Corp", md)
            self.assertIn("Workflow: Ticket Triage", md)
            self.assertIn("Prepared by: Test Reviewer", md)
            self.assertIn("Date: 2026-12-30", md)

            self.assertEqual(cfg["logo"], logo_path)
            self.assertEqual(cfg["title"], "Agentic Risk Intake")
            self.assertEqual(cfg["doc_type"], "INTAKE")
            self.assertEqual(cfg["eyebrow"], "CompleteTech LLC")
            self.assertEqual(
                cfg["meta"],
                [("REFERENCE", "AGENTIC-RISK-INTAKE"), ("DATE", date.today().isoformat())],
            )
            self.assertEqual(cfg["doc_id"], "AGENTIC-RISK-INTAKE")
            self.assertEqual(cfg["subtitle"], "")
            self.assertEqual(cfg["watermark"], "DEMO DRAFT")
            self.assertEqual(cfg["footer"], "CompleteTech LLC - demonstration artifact")
            self.assertTrue(cfg["cover"])
            self.assertIn(f"PDF: {expected_pdf}", stderr)

    def test_default_template_missing_logo_falls_back_to_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            recorder = RecordingRenderPdf()

            code, stdout, stderr = self._run_main(
                [
                    "--template",
                    "agentic-risk-intake",
                    "--var",
                    "client_name=Fallback Org",
                    "--var",
                    "workflow=Summary Bot",
                    "--var",
                    "prepared_by=Synthetic Author",
                    "--var",
                    "date=2026-12-30",
                ],
                root=root,
                fake_render_pdf=recorder,
            )

            expected_pdf = root / "output" / "agentic-risk-intake.pdf"
            self.assertEqual(code, 0)
            self.assertEqual([name for name, _ in recorder.calls], ["build_pdf"])

            _, (md, cfg, out_path) = recorder.calls[0]
            self.assertEqual(out_path, expected_pdf)
            self.assertIsNone(cfg["logo"])
            self.assertEqual(stdout, md + "\n")
            self.assertIn(f"PDF: {expected_pdf}", stderr)

    def test_signoff_custom_options_nested_paths_markdown_and_preview(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_pdf = root / "nested" / "pdf" / "signoff.pdf"
            md_out = root / "nested" / "md" / "signoff.md"
            png_out = root / "nested" / "png" / "signoff.png"
            recorder = RecordingRenderPdf()

            code, stdout, stderr = self._run_main(
                [
                    "--template",
                    "security-signoff-memo",
                    "--var",
                    "client_name=Example Corp",
                    "--var",
                    "workflow=Approval Assistant",
                    "--var",
                    "date=2026-12-30",
                    "--out",
                    str(out_pdf),
                    "--markdown-out",
                    str(md_out),
                    "--png",
                    str(png_out),
                    "--meta",
                    "REF=SIG-2026-001",
                    "--meta",
                    "OWNER=Security Board",
                    "--subtitle",
                    "Prepared for Example Corp",
                    "--footer",
                    "Custom synthetic footer",
                    "--no-cover",
                ],
                root=root,
                fake_render_pdf=recorder,
            )

            self.assertEqual(code, 0)
            self.assertTrue(out_pdf.parent.is_dir())
            self.assertTrue(md_out.is_file())
            self.assertEqual([name for name, _ in recorder.calls], ["build_pdf", "montage"])

            _, (md, cfg, built_pdf) = recorder.calls[0]
            _, (preview_pdf, preview_png) = recorder.calls[1]

            saved_md = md_out.read_text(encoding="utf-8")
            self.assertEqual(saved_md, md)
            self.assertEqual(stdout, saved_md + "\n")
            self.assertEqual(stdout, md + "\n")
            self.assertEqual(built_pdf, out_pdf)
            self.assertEqual(preview_pdf, out_pdf)
            self.assertEqual(preview_png, png_out)

            self.assertEqual(cfg["title"], "Security Signoff Memo")
            self.assertEqual(cfg["doc_type"], "SIGNOFF")
            self.assertEqual(cfg["meta"], [("REF", "SIG-2026-001"), ("OWNER", "Security Board")])
            self.assertEqual(cfg["doc_id"], "SIG-2026-001")
            self.assertEqual(cfg["subtitle"], "Prepared for Example Corp")
            self.assertEqual(cfg["footer"], "Custom synthetic footer")
            self.assertFalse(cfg["cover"])
            self.assertEqual(cfg["watermark"], "DEMO DRAFT")
            self.assertIn(f"PDF: {out_pdf}", stderr)

    def test_signoff_explicit_empty_watermark(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_pdf = root / "deep" / "dir" / "signoff-clean.pdf"
            recorder = RecordingRenderPdf()

            code, stdout, _ = self._run_main(
                [
                    "--template",
                    "security-signoff-memo",
                    "--var",
                    "client_name=Example Corp",
                    "--var",
                    "workflow=Approval Assistant",
                    "--var",
                    "date=2026-12-30",
                    "--out",
                    str(out_pdf),
                    "--no-cover",
                    "--watermark",
                    "",
                ],
                root=root,
                fake_render_pdf=recorder,
            )

            self.assertEqual(code, 0)
            self.assertEqual([name for name, _ in recorder.calls], ["build_pdf"])
            _, (md, cfg, built_pdf) = recorder.calls[0]
            self.assertEqual(built_pdf, out_pdf)
            self.assertEqual(stdout, md + "\n")
            self.assertEqual(cfg["watermark"], "")
            self.assertFalse(cfg["cover"])

    def test_missing_reportlab_skips_pdf_without_side_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_pdf = root / "out" / "review.pdf"
            md_out = root / "out" / "review.md"
            png_out = root / "out" / "review.png"

            real_import = builtins.__import__

            def blocking_import(name, globals=None, locals=None, fromlist=(), level=0):
                if name == "reportlab" or name.startswith("reportlab."):
                    raise ModuleNotFoundError("No module named 'reportlab'", name="reportlab")
                return real_import(name, globals, locals, fromlist, level)

            saved_modules = {
                key: sys.modules.pop(key)
                for key in list(sys.modules)
                if key == "render_pdf" or key == "reportlab" or key.startswith("reportlab.")
            }

            def restore_modules() -> None:
                for key in list(sys.modules):
                    if key == "render_pdf" or key == "reportlab" or key.startswith("reportlab."):
                        sys.modules.pop(key, None)
                sys.modules.update(saved_modules)

            self.addCleanup(restore_modules)

            with mock.patch.object(builtins, "__import__", side_effect=blocking_import):
                code, stdout, stderr = self._run_main(
                    [
                        "--template",
                        "agentic-risk-intake",
                        "--var",
                        "client_name=Example Corp",
                        "--var",
                        "workflow=No ReportLab Flow",
                        "--var",
                        "prepared_by=Test Reviewer",
                        "--var",
                        "date=2026-12-30",
                        "--out",
                        str(out_pdf),
                        "--markdown-out",
                        str(md_out),
                        "--png",
                        str(png_out),
                    ],
                    root=root,
                )

            self.assertEqual(code, 0)
            self.assertIn("# Agentic Risk Intake", stdout)
            self.assertIn("Client: Example Corp", stdout)
            self.assertTrue(stdout.endswith("\n"))
            self.assertIn("[skip PDF]", stderr)
            self.assertIn("reportlab", stderr)
            self.assertIn("pip install -r requirements.txt", stderr)
            self.assertFalse(out_pdf.exists())
            self.assertFalse(md_out.exists())
            self.assertFalse(png_out.exists())

    def test_no_pdf_emits_markdown_without_warning_or_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out_pdf = root / "out" / "review.pdf"
            md_out = root / "out" / "review.md"
            png_out = root / "out" / "review.png"
            recorder = RecordingRenderPdf()

            code, stdout, stderr = self._run_main(
                [
                    "--template",
                    "security-signoff-memo",
                    "--var",
                    "client_name=Example Corp",
                    "--var",
                    "workflow=Markdown Only Flow",
                    "--var",
                    "date=2026-12-30",
                    "--no-pdf",
                    "--out",
                    str(out_pdf),
                    "--markdown-out",
                    str(md_out),
                    "--png",
                    str(png_out),
                ],
                root=root,
                fake_render_pdf=recorder,
            )

            self.assertEqual(code, 0)
            self.assertIn("# Security Signoff Memo", stdout)
            self.assertIn("Client: Example Corp", stdout)
            self.assertTrue(stdout.endswith("\n"))
            self.assertEqual(stderr, "")
            self.assertEqual(recorder.calls, [])
            self.assertFalse(out_pdf.exists())
            self.assertFalse(md_out.exists())
            self.assertFalse(png_out.exists())


if __name__ == "__main__":
    unittest.main()
