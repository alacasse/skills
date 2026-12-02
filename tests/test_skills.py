from pathlib import Path
import unittest

import yaml


SKILLS = Path(__file__).resolve().parents[1] / 'skills'


class SkillMetadataTests(unittest.TestCase):
    def test_skill_names_match_their_directories(self):
        cv = SKILLS / 'cv'
        directories = [path for path in SKILLS.iterdir() if path.is_dir() and path != cv]
        directories.extend(path for path in cv.iterdir() if path.is_dir())
        for directory in directories:
            manifest = directory / 'SKILL.md'
            with self.subTest(path=manifest.relative_to(SKILLS)):
                content = manifest.read_text(encoding='utf-8')
                opening, frontmatter, _ = content.split('---\n', 2)
                self.assertEqual(opening, '')
                self.assertEqual(yaml.safe_load(frontmatter)['name'], manifest.parent.name)

    def test_cv_kit_contains_the_installable_skills(self):
        manifests = (SKILLS / 'cv').rglob('SKILL.md')
        self.assertCountEqual(
            [path.relative_to(SKILLS / 'cv').as_posix() for path in manifests],
            [f'{name}/SKILL.md' for name in ('career-record', 'cv-design', 'cv-builder', 'job-research', 'application-review')],
        )

    def test_port_by_contract_requires_explicit_invocation(self):
        config = SKILLS / 'port-by-contract/agents/openai.yaml'
        policy = yaml.safe_load(config.read_text(encoding='utf-8'))['policy']
        self.assertIs(policy['allow_implicit_invocation'], False)
