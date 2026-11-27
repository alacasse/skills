"""End-to-end contract checks; Typst/Poppler tests skip when not installed."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/cvgen-reference/scripts/render.py'
EXAMPLE = ROOT / 'skills/cvgen-reference/assets/example.yaml'
spec = importlib.util.spec_from_file_location('cvgen_render', SCRIPT)
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)


class ContractTests(unittest.TestCase):
    def test_dates_and_unsupported_facts_are_not_silently_reinterpreted(self):
        cases = [
            {'basics': {'name': 'A'}, 'experience': [{'title': 'T', 'company': 'C', 'ongoing': True, 'end': '2025'}]},
            {'basics': {'name': 'A', 'unrecognized': 'fact'}},
            {'basics': {'name': 'A'}, 'education': [{'degree': 'D', 'institution': 'I', 'year': 2024}]},
            {'basics': {'name': 'A'}, 'summary': [{'heading': 'Empty', 'items': []}]},
            {'basics': {'name': 'A'}, 'sections': [{'title': 'Empty'}]},
        ]
        for cv in cases:
            with self.subTest(cv=cv), self.assertRaises(ValueError):
                render.validate(cv)

    def test_input_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'cv.yaml'
            shutil.copyfile(EXAMPLE, source)
            original = source.read_bytes()
            self.assertEqual(render.main(['--cv', str(source), '--template', 'modern', '--output', str(source)]), 1)
            self.assertEqual(source.read_bytes(), original)

    @unittest.skipUnless(shutil.which('typst') and shutil.which('pdftotext'), 'Typst and Poppler required')
    def test_layouts_retain_all_facts_and_optional_unknown_dates(self):
        import yaml
        cv = yaml.safe_load(EXAMPLE.read_text())
        cv['experience'][0].pop('start')
        cv['experience'][0].pop('ongoing')
        cv['sections'].append({'title': 'Sentinel', 'bullets': ['UniqueExtraFact']})
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'cv.yaml'
            source.write_text(yaml.safe_dump(cv, allow_unicode=True))
            texts = []
            for layout in ('modern', 'classic'):
                output = root / f'{layout}.pdf'
                subprocess.run([sys.executable, str(SCRIPT), '--cv', str(source), '--template', layout, '--output', str(output)], cwd=temp, check=True, capture_output=True)
                texts.append(subprocess.check_output(['pdftotext', str(output), '-'], text=True))
            def facts(value):
                if isinstance(value, dict):
                    return sum((facts(v) for k, v in value.items() if k != 'locale'), [])
                if isinstance(value, list):
                    return sum((facts(v) for v in value), [])
                return [value] if isinstance(value, str) else []
            for text in texts:
                compact = ' '.join(text.split())
                for fact in facts(cv):
                    self.assertIn(' '.join(fact.split()), compact)
                self.assertNotIn('Date inconnue', text)
                self.assertNotIn('En cours', text)
            # Layouts may extract dates in a different order; every fact above
            # must survive independently in each layout.

    @unittest.skipUnless(shutil.which('typst') and shutil.which('pdftotext'), 'Typst and Poppler required')
    def test_minimal_english_and_explicit_ongoing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cv = root / 'cv.yaml'
            cv.write_text('basics:\n  name: Example\nsummary:\n  - heading: Skills\n    items: [Editing]\nexperience:\n  - title: Developer\n    company: Fiction\n    ongoing: true\n')
            pdf = root / 'cv.pdf'
            self.assertEqual(render.main(['--cv', str(cv), '--template', 'classic', '--output', str(pdf)]), 0)
            text = subprocess.check_output(['pdftotext', str(pdf), '-'], text=True)
            self.assertNotIn('Date unknown', text)
            self.assertIn('Present', text)
            self.assertEqual(text.splitlines().count('Skills'), 1)
            self.assertIn('Editing', text)

    @unittest.skipUnless(shutil.which('typst'), 'Typst required')
    def test_script_symlink_resolves_packaged_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            link = root / 'render-link.py'
            try:
                link.symlink_to(SCRIPT)
            except OSError:
                self.skipTest('Symlink creation unavailable')
            result = subprocess.run([sys.executable, str(link), '--cv', str(EXAMPLE), '--template', 'modern', '--output', str(root / 'cv.pdf')], cwd=temp, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertTrue((root / 'cv.pdf').read_bytes().startswith(b'%PDF'))


if __name__ == '__main__':
    unittest.main()
