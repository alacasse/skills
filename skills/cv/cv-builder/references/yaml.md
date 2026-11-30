# Shared CV YAML contract

Reference and job CVs use the same schema. Each application owns its selected
content YAML; `career.md` retains the whole factual record. A workspace design
controls section order and appearance without requiring facts to be re-entered.

```sh
python3 /path/to/cv-builder/scripts/render.py --workspace /path/to/workspace --design /path/to/workspace/designs/selected/main.typ --cv /path/to/workspace/jobs/employer/role/draft.yaml --output /path/to/workspace/jobs/employer/role/preview.pdf
```

Requires Python 3.9+, PyYAML (`python3 -m pip install PyYAML`), the Typst CLI
on PATH, and any fonts used by the chosen design. Fonts and Typst designs are
not bundled. PDF text extraction additionally needs Poppler's `pdftotext`;
visual verification needs a PDF page renderer or viewer.

All path arguments are absolute or relative to the invocation's working
directory, including when the script is invoked through a symlink. Keep the
YAML, design, imported Typst modules and local assets inside `--workspace`, the
Typst compilation root. The output must end in `.pdf` (case-insensitive) and
its parent directory must exist. Keep previews outside a dedicated design directory. The renderer validates YAML and replaces an
existing output only after successful compilation. Use a separate preview to
preserve an accepted PDF until review. Input/output collisions are rejected.

## Workspace design interface

The default design location is `designs/<name>/main.typ`. Its entry point reads
`yaml(sys.inputs.at("cv"))` and accepts `sys.inputs.at("paper")` (`letter` by
default, or `a4` with `--paper a4`). The renderer supplies the YAML path for the
compilation root. Keep imports and assets relative to the workspace design.
Use the installed `cv-design` skill when creating or extending that design.

Render free text literally rather than evaluating it as Typst markup. Preserve
selected populated fields, visible link text and clickable HTTP(S)/email
links. Emit optional headings only when their section has content; an empty
custom section has neither paragraphs nor bullets. Inspect the generated PDF
for selected fields a design failed to render: valid YAML and a successful
compile cannot detect such omissions.

## Fields

Only `basics.name` is required. Omit unused optional fields and sections rather
than providing null or empty strings. Unknown fields are rejected so a misspelled
or unsupported field cannot silently disappear. Text fields require non-empty
strings. Quote years and dates in YAML. Use a boolean for `ongoing`.
Lists may be empty. Omit a skills group heading when its items are empty. A custom `sections` entry may have empty or omitted paragraph/bullet lists;
its heading is omitted when both contain no content.

| Field | Structure |
| --- | --- |
| `locale` | `en` (default) or `fr`; localizes standard headings and date labels |
| `basics` | `name`; optional `email`, `phone`, `address`, `linkedin`, `github`, `website`; `languages` list of strings |
| `professional_profile` | Text; blank lines separate paragraphs, single newlines are explicit line breaks |
| `summary` | List of `{heading: text, items: [text, ...]}` |
| `experience` | List of `{title: text, company: text}` with optional `location`, `start`, `end`, `ongoing`, `bullets` |
| `personal_projects` | List of `{name: text}` with optional `description`, `url`, `start`, `end`, `ongoing`, `bullets` |
| `education` | List of `{degree: text, institution: text}` with optional `field`, `location`, `year`, `bullets` |
| `sections` | List of `{title: text}` with optional `paragraphs: [text, ...]`, `bullets: [text, ...]`; use for certifications, volunteering, publications, etc. |

`bullets` are lists of strings. YAML `|` preserves meaningful line breaks within
a paragraph or bullet; `>` folds lines according to YAML rules. The design
chooses section order and pagination. Preserve entry order unless an editorial
change is intentional. Do not assume a fixed number of jobs.

## Dates and factual limits

`start` and `end` are display strings (e.g. `"2024"`, `"May 2024"`, or
`"Date to confirm"`). Their precision must match the evidence. They are not
parsed, completed, translated, or inferred. `ongoing: true` is the only way to
show `Present` / `En cours` without a start date, or `Since` / `Depuis` with
a known start; it cannot coexist with `end`. A lone start or end is explicitly
labelled `Start` / `Début` or `End` / `Fin`. Completely unknown dates are omitted
from the PDF. Keep unresolved date questions in `career.md` instead of publishing
placeholders. `ongoing: false` does not invent an end date. Education shows its
literal `year`, or no date when omitted.

This intentionally small public schema is not a compatibility promise for
private CVGen YAML. Migrate unsupported fields explicitly and inspect the PDF;
do not delete facts merely to satisfy validation. The renderer validates shape,
not the truth of claims. Optional custom sections preserve supported facts
without adding experience or qualifications.
