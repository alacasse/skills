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
its parent directory must exist. The renderer validates YAML and replaces the output
after a successful compile. Input/output collisions are rejected.

## Preview and accepted paths

Keep the preview in the application directory when using `designs/<name>/main.typ`.
The renderer protects the whole directory tree containing the entry point when
that directory is below the workspace root. If an existing design sits beside
`draft.yaml`, keep both in place. Create a separate preview directory outside
that tree within the private workspace, such as `previews/<employer>/<role>/`,
and record the candidate PDF path in the application status.

Use a candidate path distinct from accepted files and design assets. After
approval, copy the reviewed YAML and PDF to the application's accepted paths.
If a destination is also a design resource or links to one, keep that resource
and record a distinct accepted output path before copying.

## Workspace design interface

The default design location is `designs/<name>/main.typ`. Its entry point reads
`yaml(sys.inputs.at("cv"))` and accepts `sys.inputs.at("paper")` (`letter` by
default, or `a4` with `--paper a4`). The renderer supplies the YAML path for the
compilation root. Keep imports and assets relative to the workspace design.
Use the installed `cv-design` skill when creating or extending that design.

Each YAML file contains content already written in its target language. The
renderer passes `locale` through unchanged; it does not translate content or
supply labels. The design owns localized standard headings and date labels.
It must explicitly support the requested locale (including any intentional
regional fallback, such as `fr-CA` to French) or fail with an unsupported-locale
error. An unknown locale must not silently select English. Existing workspace
designs may need additional labels before rendering another language.

Render free text literally rather than evaluating it as Typst markup. Preserve
selected populated fields, visible link text and clickable HTTP(S)/email
links. Emit optional headings only when their section has content; an empty
custom section has neither paragraphs nor bullets. Inspect the generated PDF
for selected fields a design failed to render: valid YAML and a successful
compile cannot detect such omissions.

## Fields

Only `basics.name` is required. Omit unused optional fields and sections rather
than providing null or empty strings. This is the closed contract used by the
builder renderer, not a restriction on standalone `cv-design` YAML. Unknown fields are rejected so a misspelled
or unsupported field cannot silently disappear. Text fields require non-empty
strings. Quote years and dates in YAML. Use a boolean for `ongoing`.
Lists may be empty. Omit a skills group heading when its items are empty. A custom `sections` entry may have empty or omitted paragraph/bullet lists;
its heading is omitted when both contain no content.

| Field | Structure |
| --- | --- |
| `locale` | Language tag, e.g. `en` (default when omitted), `fr`, `fr-CA`, `es`, `pt-BR`, `zh-Hant-TW`; design selects localized labels |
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

Locale syntax is 2–8 ASCII letters followed by zero or more hyphen-separated
subtags of 1–8 ASCII letters or digits. Quote tags such as `"no"` (Norwegian)
that a YAML reader may interpret as booleans. Case is preserved; designs should match
tags case-insensitively. Underscores, whitespace, empty subtags and non-string
values are rejected. This lightweight syntax check does not verify registered
language tags or guarantee support in the chosen design.

## Dates and factual limits

`start` and `end` are display strings. For employment starting on May 14, 2024,
write `"May 2024"` by default or `"May 14, 2024"` when the user requests days
for that CV. A source that gives only `"2024"` supports only that year. For
other dates, preserve the supplied precision. The renderer passes these strings
to the design without parsing, completing or translating them. `ongoing: true` is the only way to
show the design's localized ongoing label (e.g. `Present` / `En cours`) without a start date, or `Since` / `Depuis` with
a known start; it cannot coexist with `end`. A lone start or end is explicitly
labelled `Start` / `Début` or `End` / `Fin`. Completely unknown dates are omitted
from the PDF. Keep unresolved date questions in `career.md` instead of publishing
placeholders. `ongoing: false` does not invent an end date. Education shows its
literal `year`, or no date when omitted.

When importing another schema, identify any unsupported fields and preserve
their content and original structure in the source; create a separate compatible
draft when conversion is needed. For example, map a structured `publications`
list to `sections` with a Publications title and complete paragraph/bullet strings
for the selected entries. Extend the design to render that supported section;
adding a top-level `publications` renderer alone will still fail validation.
If the supported structure cannot preserve the selected meaning, resolve the
representation before rendering or ask about an intentional omission. Validation
checks the field structure. Inspect the rendered PDF to confirm the selected content appears.
