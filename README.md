# Skills

Install individual skills for Codex from this repository.

| Skill | Use it to |
| --- | --- |
| [cvgen-reference](skills/cvgen-reference/SKILL.md) | Build a reference CV in English or French, edit its YAML and render two PDF layouts. |
| [dead-surface-audit](skills/dead-surface-audit/SKILL.md) | Investigate code kept alive by tests and identify callers that still depend on it. |
| [port-by-contract](skills/port-by-contract/SKILL.md) | Capture the behavior a port or rewrite needs to preserve. Invoke this skill explicitly. |
| [test-quality-review](skills/test-quality-review/SKILL.md) | Review tests for regression coverage, weak assertions and redundant cases. |

## Install a skill

Use Node.js 22.20 or later and npm. Run the command in the project where you want to use the skill. For example, install the CV skill in your private CV workspace:

```sh
npx skills add alacasse/skills --skill cvgen-reference -a codex
```

Replace `cvgen-reference` with any skill name in the table. Add `--global` to make the selected skill available across projects.

## Start a reference CV

With the working folder open in Codex, try either request:

- “Use $cvgen-reference. Here is my current CV. Help me choose a layout.”
- “Je veux faire mon premier CV. J’ai un projet d’études et du bénévolat. Pose-moi une question à la fois.”

Bring a text-based PDF, a Word DOCX, a UTF-8 Markdown or text file, or paste the text. You can pause and continue in the same folder later. Review the facts and choose between the modern and classic previews. Once you accept, your editable reference is in `reference/cv.yaml` and the chosen PDF is in `reference/cv.pdf`. The source documents, `career.md` and drafts live in your working folder, outside the installed skill. Keep this folder private when using version control or sharing files.

### CV tools

- Install Node.js 22.20 or later and npm for the Skills CLI.
- Use Python 3.9+ with PyYAML available to the interpreter running the renderer. For an isolated environment, create and activate a virtual environment, then run `python -m pip install PyYAML`.
- Install the Typst CLI and Poppler. The importer uses `pdftotext` for PDFs. Word and plain-text imports use the Python standard library. Use `pdftoppm` for visual inspection.
- Modern uses Montserrat and Carlito. Classic uses Carlito. Liberation Sans or DejaVu Sans can provide fallbacks. Installed fonts affect wrapping and pagination.

To try the installed renderer from the private working folder:

```sh
kit=.agents/skills/cvgen-reference
python3 "$kit/scripts/render.py" --cv "$kit/assets/example.yaml" --template modern --output modern.pdf
python3 "$kit/scripts/render.py" --cv "$kit/assets/example.yaml" --template classic --output classic.pdf
```

The [YAML guide](skills/cvgen-reference/references/yaml.md) describes what each template renders. The [fictional example](skills/cvgen-reference/assets/example.yaml) can be used to check your setup before importing personal material.

## Local development

For live edits, use a separate private working folder with a project-level link to your checkout:

```sh
mkdir -p .agents/skills
ln -s /absolute/path/to/skills/skills/cvgen-reference .agents/skills/cvgen-reference
```

Use a fresh working folder with the installation command above to check the distributed files independently of the development link. Run the test suite from the kit checkout with `python3 -m unittest discover -s tests -v`.
