---
name: cv-builder
description: Turn a job posting into a tailored CV and, when requested, a cover letter (lettre de présentation). Use for a posting supplied as a link, file or pasted text, for a letter added to an existing application, or to build, revise or resume a reference or job CV.
---

# Build a CV

Converse in the user's language. Write each CV or letter in the language the user requests for that document, even when the conversation, posting or source CV uses another language. For a new document with no language specified, use the language of the request. When revising an existing document, keep its language unless the user asks to change it.

Work in the user's private workspace. If the current folder is the toolkit checkout, ask where to keep their files. Keep personal material out of the toolkit and public examples. Do not publish, commit, or send it as part of this workflow.

For “Voici une offre, fais-moi un CV”, coordinate the application through a checked CV preview. Add a complete letter when requested, in the same turn or later. The user supplies the posting once. Run the companion skills at the steps below and continue here with their results.

When handing the user a CV, a cover letter, or both, briefly remind them in the accompanying message to reread before sending. Point them to a concrete question relevant to the draft, such as whether the opening gives a fair impression of their experience, a contribution is attributed to the right role, a stronger example was left out, or the letter uses wording they would never say in an interview. Explain that even after an AI review, writing quality and an interview are never guaranteed.

## Resume or choose the application

Read `career.md`, the relevant `reference/` or application files, and their `status.md`. When resuming, use that reference or application's own draft, or its accepted YAML if the draft is missing. Keep existing paths, chosen layout, editorial decisions, provenance and accepted files. Older workspaces may keep status in `career.md`; carry those decisions forward when first writing a separate status file.

On resumption, reconcile the draft and any presented versions with the latest explicit facts and corrections in `career.md`, for either a reference or a job CV. Carry confirmed corrections into the editable draft and explain the changed wording; keep earlier labeled passages and accepted files intact. A correction that supersedes an earlier claim is resolved evidence, not a question to ask again. Keep genuinely unresolved contradictions open and clarify those that affect the requested CV.

Use `reference/draft.yaml`, `reference/status.md` and `reference/cv.yaml`/`cv.pdf` for a reusable reference CV. For a job, keep its own YAML, status and PDF under `jobs/<employer>/<role>/`, following existing workspace conventions. Record which design renders that candidate.

Set the YAML `locale` to the language of each CV. Use a language tag such as `fr` or `en` when the user asks for that language generally. Use a regional tag when requested or already selected for that edition.

When multiple languages are requested, deliver each requested document in all the languages specified for it. Share the evidence, research and selected facts. Give each CV edition its own YAML and PDF. Keep existing paths for an established edition. Use distinct paths for new editions, such as `en/draft.yaml` and `en/preview.pdf` under the application or reference directory. Keep letters, wording alternatives and accepted files distinct by language too. Track paths, selections, reviews and acceptance by document and language in the existing status. Adding an edition preserves earlier files and their acceptance.

When importing a document or recalling experience, use the installed `career-record` skill in the same workspace, then continue here as soon as facts support a draft. Establish whether a supplied CV is a factual source, a layout reference, or both. If a companion skill is unavailable, describe that missing capability and continue with facts or designs already available.

## Draft and clarify

For CV and letter wording, use a writer in the current tool with the full conversation so far, including the candidate's own corrections and examples. Once the user chooses a writer, recommend selecting that model in the coordinating chat and matching its reasoning effort when the tool supports it. In Codex, use the `writer` role when available and consistent with the user's model choice. Return to the same writer session for revisions and forward new editorial requests verbatim. If the tool cannot share history, prefer drafting in the conversation that already has it. When a separate writer is needed, pass the original messages verbatim with the current draft, decisions and source files. Use the same starting context for writers in a comparison and keep their drafts independent.

Read [the YAML contract](references/yaml.md) before editing. Use [the fictional example](assets/example.yaml) for structure only. In reference and job CVs, write employment start and end dates as month and year by default. Include known days when the user requests them. For each date, use only the precision supported by the career record: if only the year is known, show the year. Honor any date wording the user has chosen for that CV and keep the full source dates in the career record.

Preserve individual versus team contributions. Keep a standalone skill unattributed to an employer unless the user confirms the link.

For a job, establish the target from the user's request. Read the complete posting or recruiter brief and any application research already available. When both a message and a posting are supplied, keep track of which source establishes each priority. If their connection is uncertain, follow the user's stated target and ask which to use only when the choice is unclear and would change the CV.

For a new target, invoke the installed `job-research` skill before choosing experiences or writing either document. Give it the posting, full available career record and private application directory. Read the note it saves beside the posting and follow its sources when selecting examples. On resumption, reuse that note and invoke the skill for a missing first pass or a lead that could change the CV or letter. If the skill is unavailable, tell the user and continue from the posting, career sources and existing research, identifying any unverified employer context.

When the user adds only a letter to an existing application, go directly from the research note and current career facts to [writing the letter](references/cover-letter.md).

For a new application, search the person's available CVs, including prior applications and imported CVs, following their instructions on which sources to use. Unless they choose a base, start from the CV whose actual passages best demonstrate the target responsibilities. Compare the work described, even across different titles or industries. If no prior application fits, use the reference CV if available, otherwise draft from the career record. Link the chosen base and why it fits in the new application's status.

Build on that base in the new application's own draft. Keep accurate, relevant passages in their existing wording and order where the requested language permits. Remove former-target details and change, move or add passages where the new offer or a factual correction warrants it. Search other CVs for stronger passages and the full career record and supporting sources for examples the base overlooked, including earlier roles and personal projects. Check reused claims against the latest explicit facts and corrections. Reconcile newly discovered facts with their source through `career-record` so later applications can use them.

Give the employer’s stated priorities prominence in the profile and experience examples. Build the skills section from the candidate’s documented range, including useful capabilities the posting leaves unmentioned. Compare the draft with the candidate’s reference CV when available and with the career record, especially if the base was tailored to a narrower role. Start with the headings in the candidate’s chosen reference when available. Use headings that describe every entry beneath them. Group skills when their relationship helps the reader understand the work the candidate can do. Keep a single-entry heading when it makes a distinct capability easy to find. Preserve qualifiers such as professional use or limited exposure and respect the candidate’s editorial choices.

Distinguish a demonstrated contribution, a related example, a skill listed without an example, and a gap. In the job status, link the target and evidence behind the main choices. Keep material gaps or questions there. An editorial cut applies only to this application.

Lead the profile with the strongest supported fit for the work. Give space to the examples that show it: what problem mattered, what the person proposed, decided or implemented, with whom, and what changed. Choose the details that explain the contribution. Keep background roles brief when they explain the timeline. Include a project when it supplies relevant evidence, identify its setting, and distinguish what was built, tested or used in production.

Use the posting's terminology at the precision the facts support. If it asks for PostgreSQL and the record says SQL, keep “SQL”. Ask which database only if the answer would change the application. Record factual corrections with their source in `career.md`.

For a reference CV, check every substantive source section and resolve unexplained omissions before acceptance. For either kind of CV, if selected content cannot be represented, adapt the YAML/design or ask whether to omit it.

Save the editable draft, show it early, and work through material questions one at a time. Keep pending editorial questions in `status.md`. Link factual questions there to `career.md` and close them when answered. Before presenting the draft for acceptance, check it against the latest explicit facts again. Preserve the accepted YAML and PDF throughout revision.

If the request includes a letter, [draft and check the letter](references/cover-letter.md) from the same evidence. Deliver it alongside the CV preview even when the choice of CV passages or final acceptance is still open.

## Offer wording for a job application

For each new application, offer at least two wording options for the tailored content in each requested CV language. Give the writers the same selected base and evidence and specify the language of their drafts. Focus alternatives on the passages that need tailoring and present shared text once. On resumption, use the versions already shown. Apply a specific revision directly unless the user asks for alternatives.

Before drafting, read the private workspace's existing editorial preferences file (default `redaction.md` at its root). Use the entry for this tool and the requested kind and language of CV. Respect the user's stated scope for other writing preferences.

- **No preferred writer here.** Discover the writers or model choices the current host can actually call. Include the [suggested writer for this tool](references/writer.md) in the first comparison when available. Have distinct writers draft independently from the same posting, facts, language and brief. If only one is available, have that writer produce the alternatives and explain how they were produced.
- **Preferred writer.** Give that writer alone the drafting task for all wording variants. If unavailable, disclose which available writer is filling in for this application and keep the saved preference.
- **Writer comparison.** Compare again on request. At the start of a new application, if the preferred writer and a distinct alternative are available, offer an optional comparison when a calendar month has elapsed since the last completed comparison for this tool and scope, or if the host exposes a new relevant model or version since then. If the saved preference predates comparison records, offer a first comparison when possible. Use the preferred writer unless the user opts in; a declined offer applies to the whole application. An unchanged alias with no visible version leaves the monthly check in effect.

Keep comparisons inside the current host. When presenting a comparison, identify the writer behind each label so the user can explicitly choose one for future applications. In the preferences file, record the date of the completed comparison, the tool and scope, and the relevant options and versions visible at the time. Treat an incomplete catalog or an opaque alias as unknown when checking for changes. Ordinary drafting, reviews and declined offers do not reset the comparison date.

Review in both directions before presenting job wording, including a revised draft. Check claims against their sources, using an independent factual reviewer when available, and correct unsupported claims. Then read each version against the target. If a priority appears only as a keyword, or a bullet describes the symptom but leaves the person's contribution unclear, revisit the underlying example. Restore the strongest relevant detail the record supports. Treat an outside critique as a lead to check against the target, sources and user's decisions before adopting its wording or factual corrections.

Save the versions in the application's directory with stable labels and identifiable passages (for example, profile A and bullet B2). Keep the text behind each presented label when preparing another version. Link them from its `status.md` so a later conversation can resolve the same labels. Show the options together and invite the user to pick a whole version, mix passages or request another wording.

Before applying the user's selection, check the selected passages against the latest explicit facts in `career.md`. Apply the selection to the application draft YAML, preserving its wording and order except for factual corrections and adjustments needed to join passages coherently. Explain any corrected wording and record it alongside the original labels in `status.md`, keeping the previously shown passages intact. Clarify unresolved factual contradictions that affect the selection instead of treating the selection as factual confirmation. Check the result against the request. Record the selected passages and any reason the user actually gave in the application's `status.md`. Show the assembled CV for review before recording acceptance.

Store a preferred writer or other cross-application preference only on the user's explicit choice. Manual and conversational edits use the same file. Returning a scope to automatic removes its writer preference and keeps other scopes intact. Picking even a whole draft for one application leaves the project preference as it was.

## Reuse or create the design

Reuse the selected workspace design, normally `designs/<name>/main.typ`. Use the installed `cv-design` skill to create a design from a reference or brief, extend it for selected content, or compare alternatives. Designs belong in the private workspace; the toolkit distributes no `.typ` templates. Ordinary content edits reuse the same design.

If the selected design's editable source is missing and its PDF is available, use that PDF as the reference for `cv-design` and report any visible differences. When resuming a comparison, keep the existing previews and use the same YAML for each alternative. Keep the selected layout until the user chooses another. Confirm content acceptance separately.

## Render, check and accept

Check [rendering prerequisites and the design interface](references/yaml.md). Create the output directory, then run the bundled script (use its absolute path when outside the skill directory):

```bash
python3 scripts/render.py --workspace WORKSPACE --design WORKSPACE/designs/selected/main.typ --cv WORKSPACE/reference/draft.yaml --output WORKSPACE/reference/preview.pdf
```

Every path is absolute or relative to the invocation's working directory. Replace the reference paths with the job's draft and preview for an application. Render to a candidate path while accepted files exist. Follow [the preview and accepted path workflow](references/yaml.md#preview-and-accepted-paths) when choosing output and copy destinations, including when `main.typ` is beside the application YAML.

For each requested edition, check the wording, section headings and date labels in the rendered document against its requested language. Extend the workspace design through `cv-design` if it lacks those labels. Compare extracted PDF text with every selected substantive section and populated field, including custom sections, dates, contact details and link text; check hyperlink targets too. Compilation and schema validation alone do not establish content coverage. Flag any populated selected content absent from the PDF and resolve it by fixing the design or obtaining an explicit editorial omission. Omitted or empty optional sections must have no heading.

Inspect the actual PDF pages for clipping, broken characters, awkward breaks and pagination. Adjust length when the rendered pages reveal a readability problem or exceed a page limit the candidate requested. Rerender any corrections before presenting a checked preview. When comparing layouts, explain the differences visible in the previews. If rendering, text extraction or visual inspection is unavailable, save the editable work and state the exact unchecked step; do not describe it as verified.

For a job CV, run the [final application review](#final-application-review) on the assembled draft and its current preview before presenting them for acceptance. Include a requested letter in the same review when both are ready.

Once content is accepted, the design is selected, and omissions are resolved, copy the draft and its reviewed preview to the designated accepted paths (normally `cv.yaml` and `cv.pdf` in the reference or application directory). Record acceptance, design path and editorial decisions in its status. Link the PDF and YAML and retain the reusable design. If paused, link the draft and identify the next open question.

## Final application review

Invoke the installed `application-review` skill as the coordinator. Follow its dispatch instructions to start a fresh read-only subagent, give it the application evidence and wait for its verdict. For a letter added later, give the reviewer the current CV as context for the letter and preserve its acceptance. If CV wording is still open when a letter is ready, review the letter with the available draft, then review the assembled CV and its fit with the letter once the user selects passages.

Check material findings against the sources and the user's decisions. Return supported wording changes to the original writer. Correct any rendering issues, rerender affected exports and have the reviewer recheck the affected passages, pages or relationship between documents. Refer decisions that require the user's judgment to them. Record the reviewed files or versions, independent or local review, verdict, corrections and any outstanding findings in the application's existing `status.md`. Keep the user's acceptance separate for each document. If the skill is missing, disclose it and use the builder's own content and presentation checks, recording which checks were possible.
