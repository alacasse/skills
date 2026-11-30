---
name: cv-builder
description: Create, revise, or resume a reference CV or a CV tailored to a job. Select supported career facts into editable YAML, render with a reusable workspace design, and review the PDF before acceptance.
---

# Build a CV

Work in the user's language in their private workspace. If the current folder is the toolkit checkout, ask where to keep their files. Keep personal material out of the toolkit and public examples. Do not publish, commit, or send it as part of this workflow.

## Resume or choose the application

Read `career.md`, the relevant `reference/` or application files, and their `status.md`. Resume an existing draft; otherwise start from the accepted YAML. Keep existing paths, chosen layout, editorial decisions, provenance and accepted files. Older workspaces may keep status in `career.md`; carry those decisions forward when first writing a separate status file.

Use `reference/draft.yaml`, `reference/status.md` and `reference/cv.yaml`/`cv.pdf` for a reusable reference CV. For a job, keep its own YAML, status and PDF under `jobs/<employer>/<role>/`, following existing workspace conventions. Record which design renders that candidate.

When importing a document or recalling experience, use the installed `career-record` skill in the same workspace, then continue here as soon as facts support a draft. Establish whether a supplied CV is a factual source, a layout reference, or both. If a companion skill is unavailable, describe that missing capability and continue with facts or designs already available.

## Draft and clarify

Read [the YAML contract](references/yaml.md) before editing. Use [the fictional example](assets/example.yaml) for structure only. Preserve date precision and individual versus team contributions. Keep a standalone skill unattributed to an employer unless the user confirms the link.

For a job, identify the responsibilities, requirements and preferences in the posting. Build the YAML from the strongest examples in `career.md` for those priorities. Keep background roles brief when they explain the timeline. Include an optional project, activity or bullet only when you can say what it demonstrates for this job. In the job's status, link the posting and the evidence for the main choices. An editorial cut applies only to this application.

Use the posting's terminology at the precision the facts support. If it asks for PostgreSQL and the record says SQL, keep “SQL”. Ask which database only if the answer would change the application. Record factual corrections with their source in `career.md`.

For a reference CV, check every substantive source section and resolve unexplained omissions before acceptance. For either kind of CV, if selected content cannot be represented, adapt the YAML/design or ask whether to omit it.

Save the editable draft, show it early, and work through material questions one at a time. Keep pending questions in `status.md`. Preserve the accepted YAML and PDF throughout revision.

## Reuse or create the design

Reuse the selected workspace design, normally `designs/<name>/main.typ`. Use the installed `cv-design` skill to create a design from a reference or brief, extend it for selected content, or compare alternatives. Designs belong in the private workspace; the toolkit distributes no `.typ` templates. Ordinary content edits reuse the same design.

Resume existing comparisons and retain both comparable PDFs and the chosen layout. If an older session records only a name such as `modern` or `classic`, use its existing PDF preview as the reference to recreate an editable workspace design with `cv-design`; disclose visible differences rather than silently choosing a new layout. When two alternatives are being compared, render the same substantive YAML through both. A selected layout remains selected until the user changes it; layout selection alone does not accept content.

## Render, check and accept

Check [rendering prerequisites and the design interface](references/yaml.md). Create the output directory, then run the bundled script (use its absolute path when outside the skill directory):

```bash
python3 scripts/render.py --workspace WORKSPACE --design WORKSPACE/designs/selected/main.typ --cv WORKSPACE/reference/draft.yaml --output WORKSPACE/reference/preview.pdf
```

Every path is absolute or relative to the invocation's working directory. Replace the reference paths with the job's draft and preview for an application. Render to a candidate path while accepted files exist.

Compare extracted PDF text with every selected substantive section and populated field, including custom sections, dates, contact details and link text; check hyperlink targets too. Compilation and schema validation alone do not establish content coverage. Flag any populated selected content absent from the PDF and resolve it by fixing the design or obtaining an explicit editorial omission. Omitted or empty optional sections must have no heading.

Inspect the actual PDF pages for clipping, broken characters, awkward breaks and pagination. Fix and rerender before presenting a checked preview. When comparing layouts, inspect both and explain differences visible with this content. If rendering, text extraction or visual inspection is unavailable, save the editable work and state the exact unchecked step; do not describe it as verified.

Once content is accepted, the design is selected, and omissions are resolved, copy the draft to the accepted `cv.yaml` and the reviewed preview to `cv.pdf` in that reference or application directory. Record acceptance, design path and editorial decisions in its status. Link the PDF and YAML and retain the reusable design. If paused, link the draft and identify the next open question.
