"""End-to-end contract checks; Typst/Poppler tests skip when not installed."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/cv/cv-builder/scripts/render.py'
EXAMPLE = ROOT / 'skills/cv/cv-builder/assets/example.yaml'
DESIGNS = ROOT / 'tests/fixtures/workspace-design'


def prepare(root, layout='experience-first'):
    designs = root / 'designs'
    if not designs.exists():
        shutil.copytree(DESIGNS, designs)
    return ['--workspace', str(root), '--design', str(designs / f'{layout}.typ')]

spec = importlib.util.spec_from_file_location('cvgen_render', SCRIPT)
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)


class ContractTests(unittest.TestCase):
    def test_dates_and_unsupported_facts_are_not_silently_reinterpreted(self):
        cases = [
            {'basics': {'name': 'A'}, 'experience': [{'title': 'T', 'company': 'C', 'ongoing': True, 'end': '2025'}]},
            {'basics': {'name': 'A', 'unrecognized': 'fact'}},
            {'basics': {'name': 'A'}, 'education': [{'degree': 'D', 'institution': 'I', 'year': 2024}]},
        ]
        for cv in cases:
            with self.subTest(cv=cv), self.assertRaises(ValueError):
                render.validate(cv)

    def test_input_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'cv.yaml'
            shutil.copyfile(EXAMPLE, source)
            original = source.read_bytes()
            self.assertEqual(render.main(prepare(Path(temp)) + ['--cv', str(source), '--output', str(source)]), 1)
            self.assertEqual(source.read_bytes(), original)

    def test_empty_optional_sections_are_valid(self):
        cv = {'basics': {'name': 'A'}, 'summary': [{'heading': 'Empty', 'items': []}],
              'sections': [{'title': 'Empty'}]}
        self.assertEqual(render.validate(cv), cv)

    def test_design_resources_and_hardlinked_input_are_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'cv.yaml'
            shutil.copyfile(EXAMPLE, source)
            args = prepare(root) + ['--cv', str(source)]
            resource = root / 'designs/font.pdf'
            resource.write_bytes(b'resource')
            alias = root / 'input-alias.pdf'
            alias.hardlink_to(source)
            for target in (resource, alias, root / 'designs/experience-first.typ'):
                original = target.read_bytes()
                self.assertEqual(render.main(args + ['--output', str(target)]), 1)
                self.assertEqual(target.read_bytes(), original)

    def test_compile_failure_does_not_replace_existing_pdf(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'cv.yaml'
            shutil.copyfile(EXAMPLE, source)
            output = root / 'preview.pdf'
            output.write_bytes(b'original PDF')
            with mock.patch.object(render.shutil, 'which', return_value='/typst'), \
                 mock.patch.object(render.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, 'typst')):
                self.assertEqual(render.main(prepare(root) + ['--cv', str(source), '--output', str(output)]), 1)
            self.assertEqual(output.read_bytes(), b'original PDF')
            self.assertEqual(list(root.glob('.cv-render-*')), [])
            self.assertEqual(list(root.glob('.cvgen-*')), [])

    def test_cv_changed_during_compile_does_not_publish_pdf(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / 'cv.yaml'
            source.write_text('basics: {name: Before}\n')
            output = root / 'preview.pdf'
            output.write_bytes(b'original PDF')
            def compile_changed(command, **kwargs):
                source.write_text('basics: {name: After}\n')
                Path(command[-1]).write_bytes(b'%PDF-new')
            with mock.patch.object(render.shutil, 'which', return_value='/typst'), \
                 mock.patch.object(render.subprocess, 'run', side_effect=compile_changed):
                self.assertEqual(render.main(prepare(root) + ['--cv', str(source), '--output', str(output)]), 1)
            self.assertEqual(output.read_bytes(), b'original PDF')

    @unittest.skipUnless(shutil.which('typst') and shutil.which('pdftotext'), 'Typst and Poppler required')
    def test_custom_design_imports_root_inputs_relative_paths_and_rerender(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'cv.yaml').write_text('basics: {name: CustomName}\nsections: [{title: EmptyHeading}]\n')
            (root / 'main.typ').write_text('#import "helpers.typ": show-name\n'
                                         '#let cv = yaml(sys.inputs.at("cv"))\n'
                                         '#set page(paper: if sys.inputs.at("paper") == "a4" {"a4"} else {"us-letter"})\n'
                                         '#show-name(cv.basics.name)\n#read("/marker.txt")\n')
            (root / 'helpers.typ').write_text('#let show-name(name) = [Imported: #name]\n')
            (root / 'marker.txt').write_text('WorkspaceResource')
            command = [sys.executable, str(SCRIPT), '--workspace', '.', '--design', 'main.typ',
                       '--cv', 'cv.yaml', '--output', 'preview.pdf', '--paper', 'a4']
            for _ in range(2):
                subprocess.run(command, cwd=root, check=True, capture_output=True)
            text = subprocess.check_output(['pdftotext', str(root / 'preview.pdf'), '-'], text=True)
            self.assertIn('Imported: CustomName', text)
            self.assertIn('WorkspaceResource', text)
            self.assertNotIn('EmptyHeading', text)
            if shutil.which('pdfinfo'):
                info = subprocess.check_output(['pdfinfo', str(root / 'preview.pdf')], text=True)
                self.assertIn('A4', info)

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
            for layout in ('experience-first', 'education-first'):
                output = root / f'{layout}.pdf'
                subprocess.run([sys.executable, str(SCRIPT)] + prepare(root, layout) + ['--cv', str(source), '--output', str(output)], cwd=temp, check=True, capture_output=True)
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
            # Workspace designs control the section order while retaining facts.
            self.assertLess(texts[0].index(cv['experience'][0]['company']),
                            texts[0].index(cv['education'][0]['institution']))
            self.assertLess(texts[1].index(cv['education'][0]['institution']),
                            texts[1].index(cv['experience'][0]['company']))

    @unittest.skipUnless(shutil.which('typst') and shutil.which('pdftotext'), 'Typst and Poppler required')
    def test_minimal_english_and_explicit_ongoing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            cv = root / 'cv.yaml'
            cv.write_text('basics:\n  name: Example\nsummary:\n  - heading: Skills\n    items: [Editing]\nexperience:\n  - title: Developer\n    company: Fiction\n    ongoing: true\n')
            pdf = root / 'cv.pdf'
            self.assertEqual(render.main(prepare(root, 'education-first') + ['--cv', str(cv), '--output', str(pdf)]), 0)
            text = subprocess.check_output(['pdftotext', str(pdf), '-'], text=True)
            self.assertNotIn('Date unknown', text)
            self.assertIn('Present', text)
            self.assertEqual(text.splitlines().count('Skills'), 1)
            self.assertIn('Editing', text)

    @unittest.skipUnless(shutil.which('typst'), 'Typst required')
    def test_script_symlink_uses_workspace_design(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            link = root / 'render-link.py'
            try:
                link.symlink_to(SCRIPT)
            except OSError:
                self.skipTest('Symlink creation unavailable')
            source = root / 'cv.yaml'
            shutil.copyfile(EXAMPLE, source)
            result = subprocess.run([sys.executable, str(link)] + prepare(root) + ['--cv', str(source), '--output', str(root / 'cv.pdf')], cwd=temp, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertTrue((root / 'cv.pdf').read_bytes().startswith(b'%PDF'))


if __name__ == '__main__':
    unittest.main()
