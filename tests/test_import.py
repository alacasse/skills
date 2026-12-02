import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPOSITORY_ROOT / "skills/cv/career-record/scripts/import_cv.py"
spec = importlib.util.spec_from_file_location("cv_import", SCRIPT)
cv_import = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cv_import)


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.workspace = self.root / "workspace"

    def source(self, suffix, data):
        path = self.root / ("my cv" + suffix)
        path.write_bytes(data)
        return path

    def run_import(self, source):
        result = subprocess.run(
            ["python3", str(SCRIPT), str(source), "--workspace", str(self.workspace)],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        original, = self.workspace.glob("sources/*/original" + source.suffix)
        return original, original.with_name("extracted.txt")

    def test_text_reimport_preserves_original_extraction_and_correction(self):
        source = self.source(".txt", b"Backend engineer\nPython")
        original, extracted = cv_import.import_cv(source, self.workspace)
        self.assertEqual(original.read_bytes(), source.read_bytes())
        self.assertEqual(extracted.read_text(), "Backend engineer\nPython")
        correction = extracted.with_name("corrected.txt")
        correction.write_text("Reviewed text")
        extracted.write_text("Manually reviewed extraction")
        self.assertEqual(cv_import.import_cv(source, self.workspace), (original, extracted))
        self.assertEqual(extracted.read_text(), "Manually reviewed extraction")
        self.assertEqual(correction.read_text(), "Reviewed text")

    def test_updated_source_gets_new_directory(self):
        source = self.source(".md", b"# Resume\nOriginal")
        first, _ = cv_import.import_cv(source, self.workspace)
        source.write_text("# Resume\nUpdated")
        second, _ = cv_import.import_cv(source, self.workspace)
        self.assertNotEqual(first.parent, second.parent)
        self.assertEqual(first.read_text(), "# Resume\nOriginal")

    def test_docx_extracts_paragraphs_tables_and_tabs(self):
        source = self.root / "resume.docx"
        with zipfile.ZipFile(source, "w") as archive:
            archive.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Engineer</w:t><w:tab/><w:t>Python</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Experience</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>')
        _, extracted = cv_import.import_cv(source, self.workspace)
        self.assertEqual(extracted.read_text(), "Engineer\tPython\nExperience")

    def test_docx_preserves_header_footer_table_and_nested_textbox_once(self):
        source = self.root / "resume.docx"
        ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
        with zipfile.ZipFile(source, "w") as archive:
            archive.writestr("word/document.xml", f'<w:document {ns}><w:body><w:p><w:r><w:t>Engineer</w:t><w:drawing><w:txbxContent><w:p><w:r><w:t>Python specialist</w:t></w:r></w:p></w:txbxContent></w:drawing></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Experience</w:t></w:r></w:p></w:tc></w:tr></w:tbl><w:sectPr><w:headerReference r:id="header"/><w:footerReference r:id="footer"/></w:sectPr></w:body></w:document>')
            archive.writestr("word/_rels/document.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="header" Target="header1.xml"/><Relationship Id="footer" Target="footer1.xml"/></Relationships>')
            archive.writestr("word/header1.xml", f'<w:hdr {ns}><w:p><w:r><w:t>candidate@example.test</w:t></w:r></w:p></w:hdr>')
            archive.writestr("word/footer1.xml", f'<w:ftr {ns}><w:p><w:r><w:t>Contact phone</w:t></w:r></w:p></w:ftr>')
        _, extracted = cv_import.import_cv(source, self.workspace)
        text = extracted.read_text()
        self.assertEqual(text.count("Python specialist"), 1)
        self.assertTrue(text.startswith("candidate@example.test\n"))
        self.assertIn("Experience\n", text)
        self.assertTrue(text.endswith("Contact phone"))

    def test_docx_links_use_each_parts_relationships_and_survive_reimport(self):
        source = self.root / "contact.docx"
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

        original, extracted = self.run_import(source)
        self.assertEqual(extracted.read_text().splitlines(), [
            "Portfolio (https://example.test/work)", "LinkedIn (https://example.test/profile)",
        ])
        extracted.write_text("Manually reviewed contact details")
        self.assertEqual(self.run_import(source), (original, extracted))
        self.assertEqual(original.read_bytes(), source.read_bytes())
        self.assertEqual(extracted.read_text(), "Manually reviewed contact details")

    def test_docx_selects_compatible_branches_and_keeps_real_repetitions(self):
        source = self.root / "achievements.docx"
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
        _, extracted = self.run_import(source)
        self.assertEqual(extracted.read_text().splitlines(), [
            "On-call rotation", "Migrated billing", "Kept invoices available", "Restored backups", "On-call rotation",
        ])

    @unittest.skipUnless(shutil.which("pdftotext") and shutil.which("pdftohtml"), "Poppler required")
    def test_real_pdf_associates_uri_annotations_with_visible_labels(self):
        source = REPOSITORY_ROOT / "tests/fixtures/career-record/profile-links.pdf"
        _, extracted = self.run_import(source)
        text = extracted.read_text()
        self.assertIn("LinkedIn (https://example.test/profile)", text)
        self.assertIn("Portfolio (https://example.test/work?x=1&y=2)", text)

    @unittest.skipUnless(shutil.which("pdftotext"), "pdftotext required")
    def test_real_pdf_import_with_only_pdftotext_preserves_text_and_warns(self):
        source = REPOSITORY_ROOT / "tests/fixtures/career-record/profile-links.pdf"
        (self.root / "pdftotext").symlink_to(shutil.which("pdftotext"))
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(source), "--workspace", str(self.workspace)],
            env={**os.environ, "PATH": str(self.root)}, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("pdftohtml", result.stderr)
        extracted, = self.workspace.glob("sources/*/extracted.txt")
        expected = subprocess.check_output(["pdftotext", "-enc", "UTF-8", str(source), "-"])
        self.assertEqual(extracted.read_bytes(), expected)

    def test_pdf_failure_preserves_original_and_allows_retry(self):
        source = self.source(".pdf", b"fake fixture")
        with patch.object(cv_import.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b"\f\n", b"")):
            with self.assertRaisesRegex(cv_import.ImportFailure, "OCR"):
                cv_import.import_cv(source, self.workspace)
        originals = list(self.workspace.glob("sources/*/original.pdf"))
        self.assertEqual(len(originals), 1)
        self.assertEqual(originals[0].read_bytes(), source.read_bytes())
        self.assertFalse(originals[0].with_name("extracted.txt").exists())
        text_output = subprocess.CompletedProcess([], 0, b"Engineer", b"")
        unreadable_link = b'<pdf2xml><text><a href="https://example.test/&#xfffd;">Profile</a></text></pdf2xml>'
        link_output = subprocess.CompletedProcess([], 0, unreadable_link, b"")
        with patch.object(cv_import.subprocess, "run", side_effect=[text_output, link_output]):
            _, extracted = cv_import.import_cv(source, self.workspace)
        self.assertEqual(extracted.read_text(), "Engineer")

    def test_missing_pdf_dependency_is_actionable(self):
        source = self.source(".pdf", b"fixture")
        with patch.object(cv_import.subprocess, "run", side_effect=FileNotFoundError):
            with self.assertRaisesRegex(cv_import.ImportFailure, "Poppler"):
                cv_import.import_cv(source, self.workspace)

    def test_preserved_original_is_never_replaced(self):
        source = self.source(".txt", b"Engineer")
        original, _ = cv_import.import_cv(source, self.workspace)
        original.write_text("A manual correction")
        with self.assertRaisesRegex(cv_import.ImportFailure, "nothing was overwritten"):
            cv_import.import_cv(source, self.workspace)
        self.assertEqual(original.read_text(), "A manual correction")

    def test_failed_pdf_command_does_not_publish_partial_output(self):
        source = self.source(".pdf", b"fixture")
        with patch.object(cv_import.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, b"partial", b"error")):
            with self.assertRaisesRegex(cv_import.ImportFailure, "extraction failed"):
                cv_import.import_cv(source, self.workspace)
        self.assertEqual(list(self.workspace.glob("sources/*/extracted.txt")), [])

    def test_unreadable_text_is_rejected_without_extraction(self):
        for data in (b"", b"\xff", b"bad\x00text"):
            source = self.source(".txt", data)
            with self.assertRaises(cv_import.ImportFailure):
                cv_import.import_cv(source, self.workspace)
        self.assertEqual(list(self.workspace.glob("sources/*/extracted.txt")), [])

    def test_installed_skill_cannot_be_workspace(self):
        source = self.source(".txt", b"Engineer")
        with self.assertRaisesRegex(cv_import.ImportFailure, "outside"):
            cv_import.import_cv(source, SCRIPT.parents[1] / "workspace")

    def test_public_checkout_cannot_be_workspace(self):
        source = self.source(".txt", b"Engineer")
        with self.assertRaisesRegex(cv_import.ImportFailure, "outside"):
            cv_import.import_cv(source, REPOSITORY_ROOT / "private-workspace")

    def test_symlink_into_public_checkout_cannot_be_workspace(self):
        source = self.source(".txt", b"Engineer")
        alias = self.root / "checkout-alias"
        alias.symlink_to(REPOSITORY_ROOT, target_is_directory=True)
        with self.assertRaisesRegex(cv_import.ImportFailure, "outside"):
            cv_import.import_cv(source, alias / "private-workspace")

    def test_sources_symlink_is_rejected_before_writing(self):
        source = self.source(".txt", b"Engineer")
        self.workspace.mkdir()
        (self.workspace / "sources").symlink_to(REPOSITORY_ROOT, target_is_directory=True)
        with self.assertRaisesRegex(cv_import.ImportFailure, "symlinks"):
            cv_import.import_cv(source, self.workspace)

    def test_workspace_containing_installed_skills_is_allowed(self):
        source = self.source(".txt", b"Engineer")
        for runtime in (".agents", ".codex"):
            with self.subTest(runtime=runtime):
                workspace = self.workspace / runtime.lstrip(".")
                workspace.mkdir(parents=True)
                (workspace / ".git").mkdir()
                skill = workspace / runtime / "skills/career-record"
                shutil.copytree(SCRIPT.parents[1], skill)
                installed_script = skill / "scripts/import_cv.py"
                result = subprocess.run(
                    ["python3", str(installed_script), str(source), "--workspace", str(workspace)],
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                original, = workspace.glob("sources/*/original.txt")
                self.assertEqual(original.read_text(), "Engineer")
                self.assertEqual(original.with_name("extracted.txt").read_text(), "Engineer")
                rejected = subprocess.run(
                    ["python3", str(installed_script), str(source), "--workspace", str(skill / "workspace")],
                    capture_output=True, text=True,
                )
                self.assertEqual(rejected.returncode, 1)
                self.assertIn("outside", rejected.stderr)
                self.assertFalse((skill / "workspace").exists())

    def test_cli_reports_failure(self):
        result = subprocess.run(["python3", str(SCRIPT), str(self.root / "missing.txt"), "--workspace", str(self.workspace)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Import failed:", result.stderr)


if __name__ == "__main__":
    unittest.main()
