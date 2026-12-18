"""Tests for the pdf-to-text converter and utilities."""

import pytest


def test_format_table_basic():
    from pdfcraft.converters.pdf_to_text import _format_table

    table = [["Name", "Value"], ["Alpha", "1"], ["Beta", "2"]]
    result = _format_table(table)
    assert "Name | Value" in result
    assert "Alpha | 1" in result


def test_format_table_none_cells():
    from pdfcraft.converters.pdf_to_text import _format_table

    table = [[None, "B"], ["C", None]]
    result = _format_table(table)
    assert " | B" in result
    assert "C | " in result


def test_derive_output_path():
    from pdfcraft.utils.files import derive_output_path

    assert derive_output_path("/tmp/report.pdf") == "/tmp/report.txt"
    assert derive_output_path("file.pdf") == "file.txt"


def test_sanitize_filename_safe():
    from pdfcraft.utils.files import sanitize_filename

    assert sanitize_filename("my-report", ".md") == "my-report.md"


def test_sanitize_filename_strips_unsafe():
    from pdfcraft.utils.files import sanitize_filename

    result = sanitize_filename("hello world!@#", ".txt")
    assert " " not in result
    assert "!" not in result
    assert result.endswith(".txt")


def test_sanitize_filename_empty_falls_back():
    from pdfcraft.utils.files import sanitize_filename

    assert sanitize_filename("!!!") == "summary.txt"


def test_write_text_file(tmp_path):
    from pdfcraft.utils.files import write_text_file

    path = str(tmp_path / "out.txt")
    write_text_file(path, "hello")
    with open(path, encoding="utf-8") as fh:
        assert fh.read() == "hello"


def test_summarizer_raises_without_api_key(monkeypatch):
    from pdfcraft.utils.summarizer import summarize_with_openai

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(EnvironmentError, match="OPENAI_API_KEY"):
        summarize_with_openai("some text")


def test_unique_path_adds_suffix_when_taken(tmp_path):
    from pdfcraft.utils.files import unique_path

    path = tmp_path / "summary.md"
    assert unique_path(path) == path
    path.write_text("x", encoding="utf-8")
    (tmp_path / "summary-1.md").write_text("x", encoding="utf-8")
    assert unique_path(path) == tmp_path / "summary-2.md"


def test_summarizer_returns_filename_and_summary(monkeypatch):
    from types import SimpleNamespace

    from pdfcraft.utils import summarizer

    def fake_openai(api_key):
        message = SimpleNamespace(content='{"filename": "notes", "summary": "# Notes"}')
        create = lambda **kwargs: SimpleNamespace(choices=[SimpleNamespace(message=message)])
        return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(summarizer, "OpenAI", fake_openai)

    assert summarizer.summarize_with_openai("some text") == ("notes", "# Notes")


def test_extract_does_not_repeat_table_text(tmp_path):
    from pdfcraft.converters.md_to_pdf import convert_file
    from pdfcraft.converters.pdf_to_text import extract_pdf_to_text

    md_file = tmp_path / "t.md"
    md_file.write_text(
        "Intro line\n\n| Name | Value |\n|---|---|\n| Zebra | 41 |\n", encoding="utf-8"
    )
    text = extract_pdf_to_text(str(convert_file(md_file, tmp_path)))

    assert "Intro line" in text
    assert "[Table]" in text
    assert text.count("Zebra") == 1
