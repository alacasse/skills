# Skills

Choose a skill for your task and install it in the project where you want to use it.

| Skill | Use it to |
| --- | --- |
| [career-record](skills/cv/career-record/SKILL.md) | Import an existing CV, add an experience, or correct a fact in your private career record. |
| [cv-design](skills/cv/cv-design/SKILL.md) | Recreate a layout from a document or create an original design. Keep the reusable Typst files in your own workspace. |
| [job-research](skills/cv/job-research/SKILL.md) | Research a posting against the full career record. Save evidence that the CV and cover-letter writers can reuse. |
| [application-review](skills/cv/application-review/SKILL.md) | Review a CV, a cover letter, or both for editorial quality and factual support without editing the documents. |
| [cv-builder](skills/cv/cv-builder/SKILL.md) | Turn a job posting into a researched CV and an optional cover letter, or build a reference CV. Review the PDF and keep the editable YAML. |
| [codex-role-setup](skills/codex-role-setup/SKILL.md) | Install Architect or a custom role with its own launch skill and a new-chat action for Linux Codex Desktop. |
| [dead-surface-audit](skills/dead-surface-audit/SKILL.md) | Trace callers and compatibility commitments to decide whether an alias, wrapper or entrypoint still serves a supported behavior. The audit reports evidence and a recommended action for each surface. |
| [port-by-contract](skills/port-by-contract/SKILL.md) | Document the behavior a rewrite must preserve, design a target from those contracts, or check an implementation against them. Invoke explicitly with `$port-by-contract`. |
| [test-quality-review](skills/test-quality-review/SKILL.md) | Find weak assertions, redundant tests and missing regression cases in a diff, a named feature or a broader suite. Get findings with risks and suggested fixes. |

## Install a skill

Use Node.js 22.20 or later and npm. For the CV kit, choose a private folder dedicated to your CVs and applications. Reuse your existing CV folder or create one as shown below. Run the installer inside that folder so the skills, your career record and your application drafts are available in the same project.

```sh
mkdir -p "$HOME/mon-cv"
cd "$HOME/mon-cv"
npx skills add alacasse/skills --skill career-record cv-design job-research application-review cv-builder
```

Choose your agent in the installer, or pass `--agent` with its name (for example, `claude-code` or `codex`). Open that same folder as a project in your chosen agent. For your first application, put your old CV and the posting there and ask “Voici mon ancien CV et l’offre. Prépare mon CV en français et donne-moi un PDF à relire.” Return to the same project for the next posting so the agent can reuse your career record and design. To generate the PDF, see [CV tools](#cv-tools).

To install the whole CV kit from a local checkout, point the CLI at its subdirectory:

```sh
npx skills add /path/to/checkout/skills/cv --skill '*'
```

The CLI installs each skill under its own name in the selected agent. Add `--global` to make the selected skills available across projects.

## Set up a Codex role

Install the setup skill once for your user with Node.js 22.20+ and npm.

```sh
npx skills add alacasse/skills --skill codex-role-setup --agent codex --global
```

In Codex, try “Use `$codex-role-setup` to install Architect in this project” or “Install a personal read-only role named API Review using my review.md instructions and add its action here.” The setup skill includes the Architect prompt and all installer scripts. No separate configuration repository is required.

Run `$architect` or choose **Run: Architect** in the project to open an empty role chat. Send your first message there. A personal [CLI profile](https://learn.chatgpt.com/docs/config-file/config-advanced#profiles) also works with `codex --profile architect`. Ordinary chats keep their settings.

The launcher targets Linux Desktop with Python 3.11+, Git, `xdg-open` and the registered `codex://` handler. It uses experimental [app-server](https://learn.chatgpt.com/docs/app-server) operations. See [setup and compatibility](skills/codex-role-setup/SKILL.md) for custom paths, [local environments](https://learn.chatgpt.com/docs/environments/local-environment) and all-project installation.

## Example requests for a codebase

- “Use `$dead-surface-audit` to find out whether anything outside the tests still uses the old CLI wrapper. Which callers would break if we removed it?”
- “Use `$port-by-contract` to extract the retry and recovery rules from our Python worker before we port it to Go.”
- “Use `$test-quality-review` on this diff. Would the new tests catch a second charge if a payment request were retried?”

## Use the CV kit

The [writer and reviewer guide](skills/cv/cv-builder/references/writer.md) includes model suggestions and two reusable roles from CVGen. The writer follows your corrections through revisions. A fresh editorial reviewer reads the result as a recruiter or hiring manager would.

Before sending your CV or cover letter, read it alongside the posting. Is your strongest relevant work easy to find? Could someone mistake a short assignment or a personal project for years of professional experience? Check who did what and where. Read the wording aloud and rewrite anything you would have to explain or would never say in an interview. Even after an AI review, the kit cannot guarantee the quality of the writing or an interview.

In your private working folder, describe the task in your own words:

- “Voici l’offre d’emploi. Fais-moi un CV et une lettre de présentation.” Paste the posting, attach it, or give its URL. The builder runs `job-research` against your career record, uses the findings to tailor the CV, and delivers a checked PDF preview, editable YAML and the requested letter. Ask for just the CV to receive it on its own. You can add the letter later in the same application.
- “Review my CV and cover letter before I send them.” Use `application-review` for findings and suggested fixes. When available, the builder asks a fresh, independent reviewer to run it on the draft before delivery.
- “Prépare mon CV en français et en anglais, et la lettre en anglais seulement.” You receive an editable CV and PDF preview in each requested language, plus one English letter. You can also ask for another language edition of an existing CV.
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
ln -s /absolute/path/to/skills/skills/cv/application-review .agents/skills/application-review
ln -s /absolute/path/to/skills/skills/cv/cv-builder .agents/skills/cv-builder
```

Use a fresh working folder with the installation command above to check the published files.

To test skill metadata, CV imports and rendering, use Python 3.10 or later. From the repository root, run

```sh
python3 -m pip install -r requirements-test.txt
python3 -m pytest tests
```

For all PDF checks, put `typst` and Poppler's `pdftotext`, `pdftohtml` and `pdfinfo` on `PATH`. The suite uses `pdfinfo` to verify the A4 page size. Run `python3 -m pytest -rs tests` to see why a test was skipped.
