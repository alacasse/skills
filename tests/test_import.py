import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch
import zipfile

import pytest


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY_ROOT / "skills/cv/career-record/scripts/import_cv.py"
spec = importlib.util.spec_from_file_location("cv_import", SCRIPT)
cv_import = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cv_import)



@pytest.fixture
def workspace(tmp_path):
    return tmp_path / "workspace"



def make_source(tmp_path, suffix, data):
    path = tmp_path / ("my cv" + suffix)
    path.write_bytes(data)
    return path


def run_import(source, workspace):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(source), "--workspace", str(workspace)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    original, = workspace.glob("sources/*/original" + source.suffix)
    return original, original.with_name("extracted.txt")


def test_text_reimport_preserves_original_extraction_and_correction(tmp_path, workspace):
    source = make_source(tmp_path, ".txt", b"Backend engineer\nPython")
    original, extracted = cv_import.import_cv(source, workspace)
    assert original.read_bytes() == source.read_bytes()
    assert extracted.read_text() == "Backend engineer\nPython"
    correction = extracted.with_name("corrected.txt")
    correction.write_text("Reviewed text")
    extracted.write_text("Manually reviewed extraction")
    assert cv_import.import_cv(source, workspace) == (original, extracted)
    assert extracted.read_text() == "Manually reviewed extraction"
    assert correction.read_text() == "Reviewed text"


def test_updated_source_gets_new_directory(tmp_path, workspace):
    source = make_source(tmp_path, ".md", b"# Resume\nOriginal")
    first, _ = cv_import.import_cv(source, workspace)
    source.write_text("# Resume\nUpdated")
    second, _ = cv_import.import_cv(source, workspace)
    assert first.parent != second.parent
    assert first.read_text() == "# Resume\nOriginal"


def test_docx_extracts_paragraphs_tables_and_tabs(tmp_path, workspace):
    source = tmp_path / "resume.docx"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Engineer</w:t><w:tab/><w:t>Python</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Experience</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>')
    _, extracted = cv_import.import_cv(source, workspace)
    assert extracted.read_text() == "Engineer\tPython\nExperience"


def test_docx_preserves_header_footer_table_and_nested_textbox_once(tmp_path, workspace):
    source = tmp_path / "resume.docx"
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("word/document.xml", f'<w:document {ns}><w:body><w:p><w:r><w:t>Engineer</w:t><w:drawing><w:txbxContent><w:p><w:r><w:t>Python specialist</w:t></w:r></w:p></w:txbxContent></w:drawing></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Experience</w:t></w:r></w:p></w:tc></w:tr></w:tbl><w:sectPr><w:headerReference r:id="header"/><w:footerReference r:id="footer"/></w:sectPr></w:body></w:document>')
        archive.writestr("word/_rels/document.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="header" Target="header1.xml"/><Relationship Id="footer" Target="footer1.xml"/></Relationships>')
        archive.writestr("word/header1.xml", f'<w:hdr {ns}><w:p><w:r><w:t>candidate@example.test</w:t></w:r></w:p></w:hdr>')
        archive.writestr("word/footer1.xml", f'<w:ftr {ns}><w:p><w:r><w:t>Contact phone</w:t></w:r></w:p></w:ftr>')
    _, extracted = cv_import.import_cv(source, workspace)
    text = extracted.read_text()
    assert text.count("Python specialist") == 1
    assert text.startswith("candidate@example.test\n")
    assert "Experience\n" in text
    assert text.endswith("Contact phone")


def test_docx_links_use_each_parts_relationships_and_survive_reimport(tmp_path, workspace):
    source = tmp_path / "contact.docx"
    word = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    package_rel = "http://schemas.openxmlformats.org/package/2006/relationships"
    namespaces = f'xmlns:w="{word}" xmlns:r="{rel}"'

    def link(label):
        return f'<w:p><w:hyperlink r:id="rId1"><w:r><w:t>{label}</w:t></w:r></w:hyperlink></w:p>'

    def relationships(target, extra=""):
        return (f'<Relationships xmlns="{package_rel}"><Relationship Id="rId1" '
                f'Type="{rel}/hyperlink" Target="{target}" TargetMode="External"/>{extra}</Relationships>')

    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("word/document.xml", f'''<w:document {namespaces}><w:body>
            {link("LinkedIn")}<w:sectPr><w:headerReference w:type="default" r:id="rId2"/>
            </w:sectPr></w:body></w:document>''')
        archive.writestr("word/header1.xml", f'<w:hdr {namespaces}>{link("Portfolio")}</w:hdr>')
        archive.writestr("word/_rels/document.xml.rels", relationships(
            "https://example.test/profile",
            f'<Relationship Id="rId2" Type="{rel}/header" Target="header1.xml"/>',
        ))
        archive.writestr("word/_rels/header1.xml.rels", relationships("https://example.test/work"))

    original, extracted = run_import(source, workspace)
    assert extracted.read_text().splitlines() == [
        "Portfolio (https://example.test/work)", "LinkedIn (https://example.test/profile)",
    ]
    extracted.write_text("Manually reviewed contact details")
    assert run_import(source, workspace) == (original, extracted)
    assert original.read_bytes() == source.read_bytes()
    assert extracted.read_text() == "Manually reviewed contact details"


def test_docx_selects_compatible_branches_and_keeps_real_repetitions(tmp_path, workspace):
    source = tmp_path / "achievements.docx"
    word = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

    def paragraph(text):
        return f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>"

    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("word/document.xml", f'''<w:document xmlns:w="{word}"
            xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"
            xmlns:feature="urn:unknown"><w:body>
            {paragraph("On-call rotation")}
            <mc:AlternateContent>
                <mc:Choice Requires="w feature">{paragraph("Unsupported rendering")}</mc:Choice>
                <mc:Choice Requires="feature" xmlns:feature="{word}">
                    {paragraph("Migrated billing")}{paragraph("Kept invoices available")}
                </mc:Choice>
                <mc:Fallback>{paragraph("Migrated billing")}</mc:Fallback>
            </mc:AlternateContent>
            <mc:AlternateContent>
                <mc:Choice Requires="feature">{paragraph("Unsupported rendering")}</mc:Choice>
                <mc:Fallback>{paragraph("Restored backups")}</mc:Fallback>
            </mc:AlternateContent>
            {paragraph("On-call rotation")}</w:body></w:document>''')
    _, extracted = run_import(source, workspace)
    assert extracted.read_text().splitlines() == [
        "On-call rotation", "Migrated billing", "Kept invoices available", "Restored backups", "On-call rotation",
    ]


@pytest.mark.skipif(not (shutil.which("pdftotext") and shutil.which("pdftohtml")), reason="Poppler required")
def test_real_pdf_associates_uri_annotations_with_visible_labels(workspace):
    source = REPOSITORY_ROOT / "tests/fixtures/career-record/profile-links.pdf"
    _, extracted = run_import(source, workspace)
    text = extracted.read_text()
    assert "LinkedIn (https://example.test/profile)" in text
    assert "Portfolio (https://example.test/work?x=1&y=2)" in text


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="pdftotext required")
def test_real_pdf_import_with_only_pdftotext_preserves_text_and_warns(tmp_path, workspace):
    source = REPOSITORY_ROOT / "tests/fixtures/career-record/profile-links.pdf"
    (tmp_path / "pdftotext").symlink_to(shutil.which("pdftotext"))
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(source), "--workspace", str(workspace)],
        env={**os.environ, "PATH": str(tmp_path)}, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "pdftohtml" in result.stderr
    extracted, = workspace.glob("sources/*/extracted.txt")
    expected = subprocess.check_output(["pdftotext", "-enc", "UTF-8", str(source), "-"])
    assert extracted.read_bytes() == expected


def test_pdf_failure_preserves_original_and_allows_retry(tmp_path, workspace):
    source = make_source(tmp_path, ".pdf", b"fake fixture")
    with patch.object(cv_import.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b"\f\n", b"")):
        with pytest.raises(cv_import.ImportFailure, match="OCR"):
            cv_import.import_cv(source, workspace)
    originals = list(workspace.glob("sources/*/original.pdf"))
    assert len(originals) == 1
    assert originals[0].read_bytes() == source.read_bytes()
    assert not originals[0].with_name("extracted.txt").exists()
    text_output = subprocess.CompletedProcess([], 0, b"Engineer", b"")
    unreadable_link = b'<pdf2xml><text><a href="https://example.test/&#xfffd;">Profile</a></text></pdf2xml>'
    link_output = subprocess.CompletedProcess([], 0, unreadable_link, b"")
    with patch.object(cv_import.subprocess, "run", side_effect=[text_output, link_output]):
        _, extracted = cv_import.import_cv(source, workspace)
    assert extracted.read_text() == "Engineer"


def test_missing_pdf_dependency_is_actionable(tmp_path, workspace):
    source = make_source(tmp_path, ".pdf", b"fixture")
    with patch.object(cv_import.subprocess, "run", side_effect=FileNotFoundError):
        with pytest.raises(cv_import.ImportFailure, match="Poppler"):
            cv_import.import_cv(source, workspace)


def test_preserved_original_is_never_replaced(tmp_path, workspace):
    source = make_source(tmp_path, ".txt", b"Engineer")
    original, _ = cv_import.import_cv(source, workspace)
    original.write_text("A manual correction")
    with pytest.raises(cv_import.ImportFailure, match="nothing was overwritten"):
        cv_import.import_cv(source, workspace)
    assert original.read_text() == "A manual correction"


def test_failed_pdf_command_does_not_publish_partial_output(tmp_path, workspace):
    source = make_source(tmp_path, ".pdf", b"fixture")
    with patch.object(cv_import.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, b"partial", b"error")):
        with pytest.raises(cv_import.ImportFailure, match="extraction failed"):
            cv_import.import_cv(source, workspace)
    assert list(workspace.glob("sources/*/extracted.txt")) == []


def test_unreadable_text_is_rejected_without_extraction(tmp_path, workspace):
    for data in (b"", b"\xff", b"bad\x00text"):
        source = make_source(tmp_path, ".txt", data)
        with pytest.raises(cv_import.ImportFailure):
            cv_import.import_cv(source, workspace)
    assert list(workspace.glob("sources/*/extracted.txt")) == []


def test_installed_skill_cannot_be_workspace(tmp_path):
    source = make_source(tmp_path, ".txt", b"Engineer")
    with pytest.raises(cv_import.ImportFailure, match="outside"):
        cv_import.import_cv(source, SCRIPT.parents[1] / "workspace")


def test_public_checkout_cannot_be_workspace(tmp_path):
    source = make_source(tmp_path, ".txt", b"Engineer")
    with pytest.raises(cv_import.ImportFailure, match="outside"):
        cv_import.import_cv(source, REPOSITORY_ROOT / "private-workspace")


def test_symlink_into_public_checkout_cannot_be_workspace(tmp_path):
    source = make_source(tmp_path, ".txt", b"Engineer")
    alias = tmp_path / "checkout-alias"
    alias.symlink_to(REPOSITORY_ROOT, target_is_directory=True)
    with pytest.raises(cv_import.ImportFailure, match="outside"):
        cv_import.import_cv(source, alias / "private-workspace")


def test_sources_symlink_is_rejected_before_writing(tmp_path, workspace):
    source = make_source(tmp_path, ".txt", b"Engineer")
    workspace.mkdir()
    (workspace / "sources").symlink_to(REPOSITORY_ROOT, target_is_directory=True)
    with pytest.raises(cv_import.ImportFailure, match="symlinks"):
        cv_import.import_cv(source, workspace)


@pytest.mark.parametrize("runtime", [".agents", ".codex"])
def test_workspace_containing_installed_skills_is_allowed(tmp_path, workspace, runtime):
    source = make_source(tmp_path, ".txt", b"Engineer")
    workspace.mkdir(parents=True)
    (workspace / ".git").mkdir()
    skill = workspace / runtime / "skills/career-record"
    shutil.copytree(SCRIPT.parents[1], skill)
    installed_script = skill / "scripts/import_cv.py"
    result = subprocess.run(
        [sys.executable, str(installed_script), str(source), "--workspace", str(workspace)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    original, = workspace.glob("sources/*/original.txt")
    assert original.read_text() == "Engineer"
    assert original.with_name("extracted.txt").read_text() == "Engineer"
    rejected = subprocess.run(
        [sys.executable, str(installed_script), str(source), "--workspace", str(skill / "workspace")],
        capture_output=True, text=True,
    )
    assert rejected.returncode == 1
    assert "outside" in rejected.stderr
    assert not (skill / "workspace").exists()



def test_cli_reports_failure(tmp_path, workspace):
    result = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "missing.txt"), "--workspace", str(workspace)], capture_output=True, text=True)
    assert result.returncode == 1
    assert "Import failed:" in result.stderr
