# Shared CV YAML contract

Use the same YAML for `modern` and `classic`. Both layouts traverse the same
content. Modern uses wider content, generous section/list spacing, company-first
experience headings and teal rules; classic uses wider side margins, compact
spacing, role-first headings and monochrome text. Both align dates to the right,
keep the contact header compact, and allow natural pagination without fixed
page breaks. HTTP(S) links and email addresses remain clickable, with their full
visible text available for extraction. All names in the example are
fictional. All free text is literal text, never evaluated as Typst markup.

```sh
python3 /path/to/cvgen-reference/scripts/render.py --cv /path/to/cv.yaml --template modern --output /path/to/cv.pdf
```

Requires Python 3.9+, PyYAML (`python3 -m pip install PyYAML`), and the Typst CLI
on PATH. `--paper letter` (default) and `--paper a4` are supported. Modern uses
Carlito for body text and Montserrat for the name; classic uses Carlito.
Both explicitly fall back to Liberation Sans and then DejaVu Sans. Install the
preferred fonts for the intended appearance; fonts are not bundled. PDF text
extraction tests additionally require Poppler's `pdftotext`.

The script works from any working directory, including through a script symlink.
It compiles a temporary copy containing only packaged assets and validated CV
content. It never modifies the YAML or imports private CVGen files. The output
parent must exist; an existing output PDF is replaced only after compilation
succeeds. Input/output collisions, including symlinks and hardlinks, are rejected.

## Fields

Only `basics.name` is required. Omit unused optional fields and sections rather
than providing null or empty strings. Unknown fields are rejected so a misspelled
or unsupported field cannot silently disappear. All scalar content must be a
non-empty string: quote years and dates. Lists can be empty.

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
a paragraph or bullet; `>` folds lines according to YAML rules. Section order
is profile, skills, experience, projects, education, additional sections. Entries
retain input order. No fixed page breaks or assumed number of jobs are imposed.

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
