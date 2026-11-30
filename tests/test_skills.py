from pathlib import Path
import unittest

import yaml


SKILLS = Path(__file__).resolve().parents[1] / 'skills'


class SkillMetadataTests(unittest.TestCase):
    def test_skill_names_match_their_directories(self):
        for directory in SKILLS.iterdir():
            if directory.is_dir():
                with self.subTest(skill=directory.name):
                    content = (directory / 'SKILL.md').read_text(encoding='utf-8')
                    opening, frontmatter, _ = content.split('---\n', 2)
                    self.assertEqual(opening, '')
                    self.assertEqual(yaml.safe_load(frontmatter)['name'], directory.name)

    def test_port_by_contract_requires_explicit_invocation(self):
        config = SKILLS / 'port-by-contract/agents/openai.yaml'
        policy = yaml.safe_load(config.read_text(encoding='utf-8'))['policy']
        self.assertIs(policy['allow_implicit_invocation'], False)
