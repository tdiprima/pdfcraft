"""Tests for the CLI entry point."""

import sys

import pytest


def _run(monkeypatch, *argv):
    from pdfcraft.cli import main

    monkeypatch.setattr(sys, "argv", ["pdfcraft", *argv])
    main()


def test_md_to_pdf_exits_nonzero_on_partial_failure(tmp_path, monkeypatch):
    from pdfcraft.converters import md_to_pdf

    (tmp_path / "a.md").write_text("# A", encoding="utf-8")
    (tmp_path / "b.md").write_text("# B", encoding="utf-8")

    def flaky(md_path, output_dir):
        if md_path.name == "b.md":
            raise RuntimeError("boom")
        return output_dir / "a.pdf"

    monkeypatch.setattr(md_to_pdf, "convert_file", flaky)

    with pytest.raises(SystemExit) as exc:
        _run(monkeypatch, "md-to-pdf", str(tmp_path))
    assert exc.value.code == 1


def test_pdf_to_text_writes_summary_beside_pdf(tmp_path, monkeypatch):
    from pdfcraft.converters import pdf_to_text
    from pdfcraft.utils import summarizer

    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    (tmp_path / "notes.md").write_text("keep me", encoding="utf-8")

    monkeypatch.setattr(pdf_to_text, "extract_pdf_to_text", lambda path: "body")
    monkeypatch.setattr(summarizer, "summarize_with_openai", lambda text: ("notes", "# Notes"))
    monkeypatch.chdir(tmp_path.parent)

    _run(monkeypatch, "pdf-to-text", str(pdf), "--summarize")

    assert (tmp_path / "doc.txt").read_text(encoding="utf-8") == "body"
    assert (tmp_path / "notes.md").read_text(encoding="utf-8") == "keep me"
    assert (tmp_path / "notes-1.md").read_text(encoding="utf-8") == "# Notes"
