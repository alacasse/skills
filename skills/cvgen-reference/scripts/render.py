#!/usr/bin/env python3
"""Validate shared CV YAML and render either Typst layout from any working directory."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import sys

import yaml

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


def validate(cv):
    """Reject unrendered fields and ambiguous dates instead of silently losing facts."""
    def fields(value, allowed, path, required=()):
        if not isinstance(value, dict):
            raise ValueError(f'{path}: expected mapping')
        unknown = value.keys() - set(allowed)
        if unknown:
            raise ValueError(f'{path}: unsupported fields: {sorted(unknown)}')
        for key in required:
            if key not in value:
                raise ValueError(f'{path}.{key}: required')
    def string(value, path):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f'{path}: expected non-empty string (quote years and dates)')
    def strings(value, path):
        if not isinstance(value, list):
            raise ValueError(f'{path}: expected list')
        for item in value:
            string(item, path)
    fields(cv, ['locale', 'basics', 'professional_profile', 'summary', 'experience', 'personal_projects', 'education', 'sections'], 'cv', ['basics'])
    if cv.get('locale', 'en') not in ('en', 'fr'):
        raise ValueError('locale: expected en or fr')
    fields(cv['basics'], ['name', 'email', 'phone', 'address', 'linkedin', 'github', 'website', 'languages'], 'basics', ['name'])
    for key, value in cv['basics'].items():
        (strings if key == 'languages' else string)(value, f'basics.{key}')
    if 'professional_profile' in cv:
        string(cv['professional_profile'], 'professional_profile')
    schemas = {
        'summary': (['heading', 'items'], ['heading', 'items']),
        'experience': (['title', 'company', 'location', 'start', 'end', 'ongoing', 'bullets'], ['title', 'company']),
        'personal_projects': (['name', 'description', 'url', 'start', 'end', 'ongoing', 'bullets'], ['name']),
        'education': (['degree', 'field', 'institution', 'location', 'year', 'bullets'], ['degree', 'institution']),
        'sections': (['title', 'paragraphs', 'bullets'], ['title']),
    }
    for section, (allowed, required) in schemas.items():
        entries = cv.get(section, [])
        if not isinstance(entries, list):
            raise ValueError(f'{section}: expected list')
        for i, entry in enumerate(entries):
            path = f'{section}[{i}]'
            fields(entry, allowed, path, required)
            for key, value in entry.items():
                if key == 'ongoing':
                    if not isinstance(value, bool):
                        raise ValueError(f'{path}.ongoing: expected boolean')
                elif key in ('items', 'bullets', 'paragraphs'):
                    strings(value, f'{path}.{key}')
                else:
                    string(value, f'{path}.{key}')
            if section == 'summary' and not entry['items']:
                raise ValueError(f'{path}: skills group must contain at least one item')
            if section == 'sections' and not (entry.get('paragraphs') or entry.get('bullets')):
                raise ValueError(f'{path}: section must contain paragraphs or bullets')
            if entry.get('ongoing') and 'end' in entry:
                raise ValueError(f'{path}: ongoing and end are mutually exclusive')
    return cv


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cv', required=True, type=Path)
    parser.add_argument('--template', choices=['modern', 'classic'], required=True)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--paper', choices=['letter', 'a4'], default='letter')
    args = parser.parse_args(argv)
    try:
        source, output = args.cv.resolve(), args.output.resolve()
        if source == output or (output.exists() and source.samefile(output)):
            raise ValueError('output must not overwrite the input CV')
        if output.suffix.lower() != '.pdf':
            raise ValueError('output must have a .pdf extension')
        cv = validate(yaml.safe_load(source.read_text(encoding='utf-8')))
        if not shutil.which('typst'):
            raise ValueError('Typst CLI is required; install it and add typst to PATH')
        if not output.parent.is_dir():
            raise ValueError('output parent directory must already exist')
        with tempfile.TemporaryDirectory(prefix='cvgen-render-') as temp:
            root = Path(temp)
            shutil.copyfile(ASSETS / 'render.typ', root / 'render.typ')
            (root / 'cv.json').write_text(json.dumps(cv, ensure_ascii=False), encoding='utf-8')
            subprocess.run(['typst', 'compile', '--root', str(root), '--input', f'template={args.template}', '--input', f'paper={args.paper}', str(root / 'render.typ'), str(root / 'output.pdf')], check=True)
            # Stage on the destination filesystem so os.replace is atomic.
            staged = None
            try:
                with tempfile.NamedTemporaryFile(dir=output.parent, prefix='.cvgen-', suffix='.pdf', delete=False) as handle:
                    staged = Path(handle.name)
                    handle.write((root / 'output.pdf').read_bytes())
                os.replace(staged, output)
            finally:
                if staged is not None:
                    staged.unlink(missing_ok=True)
    except (ValueError, OSError, yaml.YAMLError, subprocess.CalledProcessError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
