import importlib.util
from pathlib import Path
import shutil
import subprocess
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

    def test_pdf_failure_preserves_original_and_allows_retry(self):
        source = self.source(".pdf", b"fake fixture")
        with patch.object(cv_import.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b"\f\n", b"")):
            with self.assertRaisesRegex(cv_import.ImportFailure, "OCR"):
                cv_import.import_cv(source, self.workspace)
        originals = list(self.workspace.glob("sources/*/original.pdf"))
        self.assertEqual(len(originals), 1)
        self.assertEqual(originals[0].read_bytes(), source.read_bytes())
        self.assertFalse(originals[0].with_name("extracted.txt").exists())
        with patch.object(cv_import.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, b"Engineer", b"")):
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
