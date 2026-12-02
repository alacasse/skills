from pathlib import Path

import pytest
import yaml


SKILLS = Path(__file__).resolve().parents[1] / 'skills'


def skill_directories():
    cv = SKILLS / 'cv'
    directories = [path for path in SKILLS.iterdir() if path.is_dir() and path != cv]
    directories.extend(path for path in cv.iterdir() if path.is_dir())
    return sorted(directories)


@pytest.mark.parametrize('directory', skill_directories(), ids=lambda path: path.relative_to(SKILLS).as_posix())
def test_skill_names_match_their_directories(directory):
    content = (directory / 'SKILL.md').read_text(encoding='utf-8')
    opening, frontmatter, _ = content.split('---\n', 2)
    assert opening == ''
    assert yaml.safe_load(frontmatter)['name'] == directory.name


def test_cv_kit_contains_the_installable_skills():
    cv = SKILLS / 'cv'
    manifests = sorted(path.relative_to(cv).as_posix() for path in cv.rglob('SKILL.md'))
    expected = ('application-review', 'career-record', 'cv-builder', 'cv-design', 'job-research')
    assert manifests == [f'{name}/SKILL.md' for name in expected]


def test_port_by_contract_requires_explicit_invocation():
    config = SKILLS / 'port-by-contract/agents/openai.yaml'
    policy = yaml.safe_load(config.read_text(encoding='utf-8'))['policy']
    assert policy['allow_implicit_invocation'] is False
