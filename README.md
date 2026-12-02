# Skills

Choose a skill for your task and install it in the project where you want to use it.

| Skill | Use it to |
| --- | --- |
| [career-record](skills/cv/career-record/SKILL.md) | Import an existing CV, add an experience, or correct a fact in your private career record. |
| [cv-design](skills/cv/cv-design/SKILL.md) | Recreate a layout from a document or create an original design. Keep the reusable Typst files in your own workspace. |
| [job-research](skills/cv/job-research/SKILL.md) | Research a posting against the full career record. Save evidence that the CV and cover-letter writers can reuse. |
| [cv-builder](skills/cv/cv-builder/SKILL.md) | Build a reference CV or a job application from selected facts. Review the PDF in your chosen design and keep the editable YAML. |
| [dead-surface-audit](skills/dead-surface-audit/SKILL.md) | Investigate code kept alive by tests and identify callers that still depend on it. |
| [port-by-contract](skills/port-by-contract/SKILL.md) | Capture the behavior a port or rewrite needs to preserve. Invoke this skill explicitly. |
| [test-quality-review](skills/test-quality-review/SKILL.md) | Review tests for regression coverage, weak assertions and redundant cases. |

## Install a skill

Use Node.js 22.20 or later and npm. Run the command in the project where you want to use the skill. For example, install the four CV skills in your private CV workspace to go from an old CV or an interview to a finished PDF:

```sh
npx skills add alacasse/skills --skill career-record cv-design job-research cv-builder
```

Choose your agent in the installer, or pass `--agent` with its name (for example, `claude-code` or `codex`). To install the whole CV kit from a local checkout, point the CLI at its subdirectory:

```sh
npx skills add /path/to/checkout/skills/cv --skill '*'
```

The CLI installs each skill under its own name in the selected agent. Add `--global` to make the selected skills available across projects.

## Use the CV kit

In your private working folder, describe the task in your own words:

- “Here is an older CV. Add any missing experience to my career record.” You can also add a project or correct a date through conversation.
- “I like the layout of this document. Make a reusable CV design from it.” You can also describe an original design or compare two designs using the same CV.
- “Use my design and highlight my relevant projects for this job.” Each application has its own YAML.
- “Use profile A, the first two bullets from B, and the last one from A.” The builder saves your choice with the application and shows you the assembled CV for review.
- “For future French CVs in this tool, keep using the writer behind profile B.” That writer produces the alternatives on later applications. After a month, or when a new relevant model version becomes visible, the builder can offer another comparison.
- “Voici mon ancien CV. Fais-moi un nouveau CV à partir de ça.” With the kit installed, one request covers import, drafting and layout selection. If you have no CV yet, start with an interview, one question at a time.

Bring a text-based PDF, a Word DOCX, a UTF-8 Markdown or text file, or paste the text. The originals and extracted text live under `sources/`; the reusable facts and corrections live in `career.md`. You can stop after updating that record.

The generated design lives in your workspace and can be reused across applications. A reference CV keeps its accepted YAML and PDF in `reference/`. Keep each application draft and export in its own directory. Personal documents belong in the private working folder.

### CV tools

The importer uses Python and needs Poppler's `pdftotext` for PDF inputs. The renderer uses Python 3.9+, PyYAML and the Typst CLI. Use `pdftotext` to check content and a PDF viewer or `pdftoppm` to inspect the exported pages. Install the fonts used by your design on the machine doing the rendering.

For example, after creating a design and reference draft, run this from the private workspace. Set `builder` to the installed skill directory for your agent.

```sh
builder=.agents/skills/cv-builder
python3 "$builder/scripts/render.py" --workspace . --design designs/editorial/main.typ --cv reference/draft.yaml --output reference/preview.pdf
```

The [YAML guide](skills/cv/cv-builder/references/yaml.md) documents the shared content fields. The [fictional example](skills/cv/cv-builder/assets/example.yaml) can be used when trying a new design.

## Local development

To try live edits to any skill, open a separate working folder and link the skill from your checkout. For example:

```sh
mkdir -p .agents/skills
ln -s /absolute/path/to/skills/skills/cv/career-record .agents/skills/career-record
ln -s /absolute/path/to/skills/skills/cv/job-research .agents/skills/job-research
ln -s /absolute/path/to/skills/skills/cv/cv-design .agents/skills/cv-design
ln -s /absolute/path/to/skills/skills/cv/cv-builder .agents/skills/cv-builder
```

Use a fresh working folder with the installation command above to check the published files. From the repository root, run `python3 -m unittest discover -s tests -v` to check skill metadata, CV imports and rendering. Install PyYAML to run the suite, and put `typst` and `pdftotext` on `PATH` to run all PDF checks.
