---
name: cv-design
description: Create or adapt a reusable Typst CV design from a rendered style reference or an original brief, using editable YAML content and a checked PDF preview. Use for layout work, including extending an existing design to render new sections.
---

# CV Design

Create the person's reusable design in their private CV workspace. The skill
ships instructions, not a bundled Typst template. The deliverables are editable
YAML, local Typst sources, the compilation command, and a checked preview PDF.
Keep career facts separate from typography and section placement. Rendering requires
the Typst CLI and the fonts used by the design. Use a PDF viewer or rasterizer for
visual review and a text extractor such as Poppler for the content check.

## Choose the starting point

Use supplied workspace and design paths. Otherwise use
`designs/<name>/main.typ` within the private workspace, with additional `.typ`
files alongside it when useful. Inspect an existing design before proposing a
replacement: reuse or extend it when that meets the request. Preserve deliberate
choices about section order, typography, margins and density during ordinary
content edits.

- **Rendered style reference:** inspect the actual reference pages for hierarchy,
  spacing, date alignment, section order and pagination. Establish whether its
  claims are also factual sources or whether only its appearance is relevant.
  Preview with the person's own facts or clearly fictional data. Compare the
  resulting PDF with the reference and report material visible differences.
- **Original brief:** use stated preferences and representative content to choose
  hierarchy, section order, page size and typography. Ask only about consequential
  missing choices; otherwise make a concrete first preview for review.

Keep personal documents, YAML, previews and generated designs in the private
workspace. The person owns the generated design. Reuse it across applications;
save application content in separate YAML files. Reference access does not
authorize uploading personal documents to an external service.

## Content and coordination

When working with `cv-builder`, use its available YAML contract and examples as
the shared content interface. Discover those resources through the installed
skill or the supplied project, rather than assuming sibling installation paths.
This contract is closed: represent selected content using its supported fields,
including `sections` for publications or other custom content; adding a renderer
does not make a new top-level field valid in `cv-builder`. Preserve the source
structure and facts when mapping to a separate builder-compatible draft.
Use the application's existing YAML first. `cv-builder` owns selection and
editorial acceptance; `career-record`, when available, owns reusable career facts
and provenance. This skill owns layout and rendering support. Layout approval
does not establish acceptance of the CV's claims.

When used alone, preserve the supplied YAML structure and facts, including custom
structured fields such as a `publications` list. Extend the local design to render
them and compile directly with Typst; the builder validator is not a requirement
for a standalone design. If there is no content yet, this fictional starting
point is enough to exercise the design:

```yaml
locale: en
basics:
  name: Alex Example
  email: alex@example.com
professional_profile: Backend developer building reliable services.
experience:
  - title: Backend developer
    company: Example Company
    start: "2023"
    ongoing: true
    bullets:
      - Built and maintained service integrations.
sections:
  - title: Volunteering
    bullets:
      - Maintained a community group's website.
```

Document any additional supported fields with the editable example. Adapt the
design to existing content rather than requiring facts to be re-entered. Make
unsupported populated fields explicit: implement their rendering or ask about an
intentional editorial omission. A successful compile alone cannot establish
that the CV's content survived.

## Implement the design

Read YAML directly through the shared compilation inputs:

```typst
#let cv = yaml(sys.inputs.at("cv"))
#let paper = sys.inputs.at("paper", default: "letter")
#assert(("letter", "a4").contains(paper), message: "paper must be letter or a4")
#set page(paper: if paper == "letter" { "us-letter" } else { "a4" })
```

The `cv` input is a leading-slash path relative to the Typst project root,
such as `/applications/example/cv.yaml`, not a host absolute path. Keep local
imports and other design resources inside that workspace. The resulting design
must compile without the installed skill checkout or private author files.

Render user text literally, without evaluating it as Typst code. Use conditional
section renderers: absent or empty content produces no heading or spacing.
Handle supported custom sections as well as standard sections; add a structured
renderer when the content needs one. Respect the selected section order and
allow content to reflow rather than assuming a fixed job count or page count.

Preserve the precision of display dates: years, months and exact days remain as
supplied. Follow the shared contract when present for ongoing entries, lone
start/end dates and localized labels. Use the YAML locale for every label the
design supplies, including headings and date prefixes. Extend an existing design
for a newly requested language while preserving the editions it already renders.
Check a rendered example for each requested language, including glyphs and text
direction where relevant. Preserve clickable contact and project
links and their visible text. Choose available fonts and report substitutions
that affect the requested appearance.

From the private workspace root, a compilation command looks like:

```sh
typst compile --root . --input cv=/applications/example/cv.yaml --input paper=letter designs/my-design/main.typ applications/example/cv.preview.pdf
```

Substitute actual paths and quote shell arguments as needed. Use a new draft PDF
path distinct from the inputs and accepted PDF. Preserve the accepted source and
PDF while iterating; replace them only after successful compilation and review.
Record a usable command with the deliverables so the person can regenerate the
PDF after editing YAML.

## Verify and deliver

Check the design with realistic content variations: longer entries and bullets,
omitted and empty optional sections, custom sections, links, and dates with
different precision and ongoing status. Exercise each paper size claimed as
supported. Use fictional variants or draft copies rather than changing accepted
facts for a layout test.

Extract PDF text and compare all selected populated sections and substantive
values with the YAML. Inspect every rendered page for clipping, missing glyphs,
awkward breaks, spacing and hierarchy. Fix omissions in the design rather than
silently dropping source content. For a reference-based design, include the
visual comparison before calling the result faithful.

When comparing designs, render the same YAML with each one. Save the checked
previews and keep the selected design until the user chooses another.
Deliver the chosen editable sources and preview with
the compilation command, supported content and any remaining visible limits.
If compilation, text extraction or visual inspection is unavailable, state the
exact unfinished check and retain the editable draft; describe only the checks
actually performed.
