"""End-to-end contract checks; Typst/Poppler tests skip when not installed."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
from unittest import mock

import pytest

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


@pytest.mark.parametrize(
    'cv',
    [
        {'basics': {'name': 'A'}, 'experience': [{'title': 'T', 'company': 'C', 'ongoing': True, 'end': '2025'}]},
        {'basics': {'name': 'A', 'unrecognized': 'fact'}},
        {'basics': {'name': 'A'}, 'education': [{'degree': 'D', 'institution': 'I', 'year': 2024}]},
    ],
    ids=['ongoing-with-end-date', 'unsupported-basics-fact', 'numeric-education-year'],
)
def test_dates_and_unsupported_facts_are_not_silently_reinterpreted(cv):
    with pytest.raises(ValueError):
        render.validate(cv)


def test_input_is_preserved(tmp_path):
    source = tmp_path / 'cv.yaml'
    shutil.copyfile(EXAMPLE, source)
    original = source.read_bytes()
    assert render.main(prepare(tmp_path) + ['--cv', str(source), '--output', str(source)]) == 1
    assert source.read_bytes() == original


def test_empty_optional_sections_are_valid():
    cv = {'basics': {'name': 'A'}, 'summary': [{'heading': 'Empty', 'items': []}],
          'sections': [{'title': 'Empty'}]}
    assert render.validate(cv) == cv


@pytest.mark.parametrize('locale', ['en', 'fr', 'es', 'fr-CA', 'pt-BR', 'zh-Hant-TW', 'ES-mx'])
def test_language_tags_are_preserved(locale):
    cv = {'locale': locale, 'basics': {'name': 'A'}}
    assert render.validate(cv)['locale'] == locale


@pytest.mark.parametrize('locale', [None, 123, True, [], '', ' ', 'en_US', 'fr-', '-fr', 'es--MX', 'e', 'englishlong', 'fr CA', 'éé'])
def test_malformed_locales_are_rejected(locale):
    with pytest.raises(ValueError, match='locale: expected a language tag'):
        render.validate({'locale': locale, 'basics': {'name': 'A'}})


@pytest.mark.skipif(not (shutil.which('typst') and shutil.which('pdftotext')), reason='Typst and Poppler required')
@pytest.mark.parametrize(('locale', 'label'), [('en', 'Present'), ('fr-CA', 'En cours'), ('es-MX', 'Actualidad')])
def test_design_owns_localized_labels(locale, label, tmp_path):
    source = tmp_path / 'cv.yaml'
    source.write_text(f'locale: {locale}\nbasics: {{name: Ejemplo}}\nexperience:\n  - title: Desarrollador\n    company: Ficción\n    ongoing: true\n')
    output = tmp_path / 'preview.pdf'
    assert render.main(prepare(tmp_path) + ['--cv', str(source), '--output', str(output)]) == 0
    text = subprocess.check_output(['pdftotext', str(output), '-'], text=True)
    assert label in text
    assert 'Desarrollador' in text


@pytest.mark.skipif(not shutil.which('typst'), reason='Typst required')
def test_design_rejects_unsupported_locale_without_replacing_pdf(tmp_path, capfd):
    source = tmp_path / 'cv.yaml'
    source.write_text('locale: de-DE\nbasics: {name: Beispiel}\n')
    output = tmp_path / 'preview.pdf'
    output.write_bytes(b'accepted PDF')
    assert render.main(prepare(tmp_path) + ['--cv', str(source), '--output', str(output)]) == 1
    assert 'Unsupported locale: de-de' in capfd.readouterr().err
    assert output.read_bytes() == b'accepted PDF'


def test_design_resources_and_hardlinked_input_are_preserved(tmp_path):
    source = tmp_path / 'cv.yaml'
    shutil.copyfile(EXAMPLE, source)
    args = prepare(tmp_path) + ['--cv', str(source)]
    resource = tmp_path / 'designs/font.pdf'
    resource.write_bytes(b'resource')
    alias = tmp_path / 'input-alias.pdf'
    alias.hardlink_to(source)
    for target in (resource, alias, tmp_path / 'designs/experience-first.typ'):
        original = target.read_bytes()
        assert render.main(args + ['--output', str(target)]) == 1
        assert target.read_bytes() == original


def test_compile_failure_does_not_replace_existing_pdf(tmp_path):
    source = tmp_path / 'cv.yaml'
    shutil.copyfile(EXAMPLE, source)
    output = tmp_path / 'preview.pdf'
    output.write_bytes(b'original PDF')
    with mock.patch.object(render.shutil, 'which', return_value='/typst'), \
         mock.patch.object(render.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, 'typst')):
        assert render.main(prepare(tmp_path) + ['--cv', str(source), '--output', str(output)]) == 1
    assert output.read_bytes() == b'original PDF'
    assert list(tmp_path.glob('.cv-render-*')) == []
    assert list(tmp_path.glob('.cvgen-*')) == []


def test_cv_changed_during_compile_does_not_publish_pdf(tmp_path):
    source = tmp_path / 'cv.yaml'
    source.write_text('basics: {name: Before}\n')
    output = tmp_path / 'preview.pdf'
    output.write_bytes(b'original PDF')
    def compile_changed(command, **kwargs):
        source.write_text('basics: {name: After}\n')
        Path(command[-1]).write_bytes(b'%PDF-new')
    with mock.patch.object(render.shutil, 'which', return_value='/typst'), \
         mock.patch.object(render.subprocess, 'run', side_effect=compile_changed):
        assert render.main(prepare(tmp_path) + ['--cv', str(source), '--output', str(output)]) == 1
    assert output.read_bytes() == b'original PDF'


@pytest.mark.skipif(not (shutil.which('typst') and shutil.which('pdftotext')), reason='Typst and Poppler required')
def test_custom_design_imports_root_inputs_relative_paths_and_rerender(tmp_path):
    (tmp_path / 'cv.yaml').write_text('basics: {name: CustomName}\nsections: [{title: EmptyHeading}]\n')
    (tmp_path / 'main.typ').write_text('#import "helpers.typ": show-name\n'
                                 '#let cv = yaml(sys.inputs.at("cv"))\n'
                                 '#set page(paper: if sys.inputs.at("paper") == "a4" {"a4"} else {"us-letter"})\n'
                                 '#show-name(cv.basics.name)\n#read("/marker.txt")\n')
    (tmp_path / 'helpers.typ').write_text('#let show-name(name) = [Imported: #name]\n')
    (tmp_path / 'marker.txt').write_text('WorkspaceResource')
    command = [sys.executable, str(SCRIPT), '--workspace', '.', '--design', 'main.typ',
               '--cv', 'cv.yaml', '--output', 'preview.pdf', '--paper', 'a4']
    for _ in range(2):
        subprocess.run(command, cwd=tmp_path, check=True, capture_output=True)
    text = subprocess.check_output(['pdftotext', str(tmp_path / 'preview.pdf'), '-'], text=True)
    assert 'Imported: CustomName' in text
    assert 'WorkspaceResource' in text
    assert 'EmptyHeading' not in text
    if shutil.which('pdfinfo'):
        info = subprocess.check_output(['pdfinfo', str(tmp_path / 'preview.pdf')], text=True)
        assert 'A4' in info


@pytest.mark.skipif(not (shutil.which('typst') and shutil.which('pdftotext')), reason='Typst and Poppler required')
def test_layouts_retain_all_facts_and_optional_unknown_dates(tmp_path):
    import yaml
    cv = yaml.safe_load(EXAMPLE.read_text())
    cv['experience'][0].pop('start')
    cv['experience'][0].pop('ongoing')
    cv['sections'].append({'title': 'Sentinel', 'bullets': ['UniqueExtraFact']})
    source = tmp_path / 'cv.yaml'
    source.write_text(yaml.safe_dump(cv, allow_unicode=True))
    texts = []
    for layout in ('experience-first', 'education-first'):
        output = tmp_path / f'{layout}.pdf'
        subprocess.run([sys.executable, str(SCRIPT)] + prepare(tmp_path, layout) + ['--cv', str(source), '--output', str(output)], cwd=tmp_path, check=True, capture_output=True)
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
            assert ' '.join(fact.split()) in compact
        assert 'Date inconnue' not in text
        assert 'En cours' not in text
    # Workspace designs control the section order while retaining facts.
    assert texts[0].index(cv['experience'][0]['company']) < texts[0].index(cv['education'][0]['institution'])
    assert texts[1].index(cv['education'][0]['institution']) < texts[1].index(cv['experience'][0]['company'])


@pytest.mark.skipif(not (shutil.which('typst') and shutil.which('pdftotext')), reason='Typst and Poppler required')
def test_minimal_english_and_explicit_ongoing(tmp_path):
    cv = tmp_path / 'cv.yaml'
    cv.write_text('basics:\n  name: Example\nsummary:\n  - heading: Skills\n    items: [Editing]\nexperience:\n  - title: Developer\n    company: Fiction\n    ongoing: true\n')
    pdf = tmp_path / 'cv.pdf'
    assert render.main(prepare(tmp_path, 'education-first') + ['--cv', str(cv), '--output', str(pdf)]) == 0
    text = subprocess.check_output(['pdftotext', str(pdf), '-'], text=True)
    assert 'Date unknown' not in text
    assert 'Present' in text
    assert text.splitlines().count('Skills') == 1
    assert 'Editing' in text


@pytest.mark.skipif(not shutil.which('typst'), reason='Typst required')
def test_script_symlink_uses_workspace_design(tmp_path):
    link = tmp_path / 'render-link.py'
    try:
        link.symlink_to(SCRIPT)
    except OSError:
        pytest.skip('Symlink creation unavailable')
    source = tmp_path / 'cv.yaml'
    shutil.copyfile(EXAMPLE, source)
    result = subprocess.run([sys.executable, str(link)] + prepare(tmp_path) + ['--cv', str(source), '--output', str(tmp_path / 'cv.pdf')], cwd=tmp_path, capture_output=True)
    assert result.returncode == 0, result.stderr.decode()
    assert (tmp_path / 'cv.pdf').read_bytes().startswith(b'%PDF')
