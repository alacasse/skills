# cvgen-kit

Build a reference CV from a resume you already have, or start with a guided conversation. The `cvgen-reference` skill helps you keep a career record, edit the CV as YAML and compare two PDF layouts with the same content. It works in English and French.

## Start a reference CV

Open a private working folder with your coding agent. Install the skill into that folder. For this local preview, use the path to your kit checkout:

```sh
npx skills add /absolute/path/to/cvgen-kit --skill cvgen-reference -a codex
```

The planned command for the tagged release is `npx skills add alacasse/cvgen-kit@v0.1.0 --skill cvgen-reference -a codex`. Use the local command until that tag has been published.

With the working folder open in Codex, try either request:

- “Use $cvgen-reference. Here is my current CV. Help me choose a layout.”
- “Je veux faire mon premier CV. J’ai un projet d’études et du bénévolat. Pose-moi une question à la fois.”

Bring a text-based PDF, a Word DOCX, a UTF-8 Markdown or text file, or paste the text. You can pause and continue in the same folder later. Review the facts and choose between the modern and classic previews. Once you accept, your editable reference is in `reference/cv.yaml` and the chosen PDF is in `reference/cv.pdf`. The source documents, `career.md` and drafts live in your working folder, outside the installed skill. Keep this folder private when using version control or sharing files.

## Local tools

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

## Develop locally

For live edits, use a separate private working folder with a project-level link to your checkout:

```sh
mkdir -p .agents/skills
ln -s /absolute/path/to/cvgen-kit/skills/cvgen-reference .agents/skills/cvgen-reference
```

Use a fresh working folder with the installation command above to check the distributed files independently of the development link. Run the test suite from the kit checkout with `python3 -m unittest discover -s tests -v`.
