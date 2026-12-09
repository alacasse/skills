# CV kit distribution and beta verification

## Accepted distribution design

The CV kit must be portable across agents. Package its skills using the [Agent Skills format](https://agentskills.io/specification). The recommended installation path selects the CV skills together from the catalog and lets the recipient choose their agent.

The distributed skill ships without Typst templates. When someone asks for a design, the agent creates a directory in their CV workspace and writes one or more `.typ` files there. The person owns that design and can reuse it with editable YAML content. Both a reference document and a request for an original design are valid starting points.

Each application has its own content, with a separate YAML and PDF for each requested CV language. The user can request different languages for the CV and cover letter. The [builder](../skills/cv/cv-builder/SKILL.md#resume-or-choose-the-application) tracks the editions in the same application. `career-record` retains the full set of career facts, `cv-builder` selects the content for that application, and `cv-design` creates or extends the reusable Typst design. The design renders sections with content and omits empty headings. Before delivering the PDF, `cv-builder` flags any populated section missing from the output.

The [job research skill](job-research-skill.md) saves sourced findings for writers before experience selection. The catalog groups the five skills under `skills/cv/`. The directory is an installation source for the whole kit. Each skill keeps its own name and entry point. The design defaults to `designs/<name>/main.typ` under the private workspace and can import additional local Typst files. Existing workspace paths take precedence. The renderer accepts the selected workspace design and application YAML. The generated design can also be compiled with Typst directly.

## First use with the CVGen roles · 2026-12-09

**Public installation.** A fresh agent given only the candidate README installed all five skills from GitHub in an empty Codex project. Skills CLI 1.10.1 recorded revision `4c5e6414`. That public revision predates the writer guide and role files. The trial used noninteractive installation on a machine with the prerequisites already present. In separate dependency checks, importing a text CV worked with only the Python standard library. Rendering stopped when PyYAML or Typst was missing.

**Local candidate.** A new Codex CLI 0.165.0 session used the five locally installed skills and the two role files copied into the test project's `.codex/agents/`. Given only a fictional old CV and posting, it produced a French one-page Letter PDF. On the second turn, the candidate chose variant A and corrected the old CV's attribution. The same writer revised the text. The new YAML and extracted PDF credited the candidate with diagnosing duplicate imports and writing the regression tests, and a colleague with applying the fix. A fresh editorial reviewer checked each version. A separate reader given only the revised PDF correctly identified both contributions. The PDF remained a draft.

**Writer history.** The ordinary request selected GPT-6.1 Sol at medium effort and allowed both roles. The recorded writer call used `fork_turns="none"`. A repeat with the same request and an explicit `fork_turns="all"` instruction in a temporary copy of the skill also used `none`. Both sessions read the skill before dispatch. This host's personal Codex instructions also direct configured specialists to start in separate contexts. In a separate two-turn wording trial, explicitly requesting `fork_turns="all"` in the user's message produced a full-history writer and a follow-up to that same agent. Use that explicit request on this setup when the writer and parent model and effort match. Automatic full-history dispatch on a stock user profile remains unverified.

Claude Code and Gemini CLI installation targets also received the candidate skill files in this trial. Live drafting and review were exercised in Codex. The README exercise simulated a first-time user with an agent.

## Document languages · 2026-12-02

In fresh Codex trials with a fictional career record, a request in French for an English reference CV produced an English PDF. A request for both languages produced two editable CVs and two PDFs with the same facts and localized headings and dates. A separate workspace started with an accepted English edition. After adding a French draft, the English YAML and PDF retained their original hashes. These trials used a short reference CV and a workspace-owned Typst design. The [YAML contract](../skills/cv/cv-builder/references/yaml.md#fields) describes the language tag and the design's responsibility for localized labels.

## Independent application review · 2026-12-02

The candidate chose a separate [application-review skill](../skills/cv/application-review/SKILL.md) for a job CV, a cover letter or both. The [builder's final review](../skills/cv/cv-builder/SKILL.md#final-application-review) calls a fresh subagent in the current host. The reviewer reads the evidence and rendered documents and returns findings. The builder owns corrections and records the verdict. The candidate decides whether to accept each document.

In the fictional prototype, four fresh readers reviewed two versions of the same application. The first brief surfaced the strongest omitted experience but missed the letter's repetition of the CV. Asking what the letter added surfaced both issues on the weak version. The reader of the corrected pair recommended sending it and explained what the letter contributed. The trial exercised one reading per combination of brief and application version.

**Installed workflow.** Skills CLI 1.9.1 copied all five skills into fresh Codex and Claude Code workspaces. In a Codex trial starting at the assembled drafts, the installed builder dispatched a fresh reader. It identified the omitted experience and the letter's repetition. The coordinator corrected both documents, rendered the PDF again and returned the changes to the same reader. The reader checked the new page and recommended acceptance. The application status recorded both verdicts and left each document open for the candidate's decision.

A second Codex trial added a plain-text letter to an accepted CV. A fresh reader reviewed the letter using the accepted CV as context. The CV's YAML and PDF stayed byte-identical and only the letter awaited a decision. The Claude Code check covered installation only.

## Starting from a posting · 2026-12-01

The user wants one request with the posting to trigger research, produce the tailored CV and include a cover letter when requested. In the local kit, [`job-research`](../skills/cv/job-research/SKILL.md) owns the shared evidence and [`cv-builder`](../skills/cv/cv-builder/SKILL.md) coordinates the application. The builder also owns [the editable letter](../skills/cv/cv-builder/references/cover-letter.md), which can be added later using the saved research. A CV preview and a letter draft can be reviewed together before the user selects final CV wording.

**Local verification.** Skills CLI 1.9.1 installed all four skills in two fresh workspaces with the same fictional career record and selected design. Two Codex agents received ordinary French requests and the installed catalog. Both used `job-research` and produced editable YAML and a checked PDF preview. Only the request for both documents produced a letter. A further CV request supplied [a Grafana Labs posting by URL](https://job-boards.greenhouse.io/grafanalabs/jobs/6227875004). Its research note connected the posting to official product documentation and kept employer technologies separate from the candidate's experience. These trials exercised one writer per application and left final acceptance with the user.

A separate letter-only trial used an existing fictional application. The agent added the French letter and linked it in the status. File hashes confirmed that the accepted CV files, career record, posting, research note and writing preferences stayed intact. The trial used a placeholder PDF and exercised the editorial workflow only.

For the reconciled checkout, Skills CLI 1.9.1 installed all seven catalog skills by name and the four CV skills from the local kit directory into empty Codex and Claude Code projects. The installed files matched their source bytes for both targets. All 28 repository tests passed in offline Docker with Typst and Poppler.

Earlier local tests used Skills CLI 1.5.22 to install both agent targets and render fictional YAML with a workspace design in Docker. The beta verification below covers the current installer and agent trials.

## Design decision for CV drafting · 2026-12-01

For each application, the proposed workflow gives the user several drafts based on the same posting and career facts. The coordinating agent discovers which writers or models the current tool can call. The [writer guide](../skills/cv/cv-builder/references/writer.md) suggests a starting point for the first comparison. The user chooses whether to save a preference. A reviewer may check each draft against the sources and flag factual errors for correction before the user sees it.

The user can choose a whole version or select passages across versions. The coordinator assembles the selections, smooths the transitions, and shows the complete CV for acceptance. Record the selections with the application and include the user's reason when they give one. An earlier selection still leaves the user a choice of versions on the next application. Save a preference for future applications when the user asks for it to apply again.

The local [cv-builder skill](../skills/cv/cv-builder/SKILL.md) implements this workflow for job CVs. It uses the application’s existing status file for passage selections. Verification of the new workflow began in Codex. A live Claude Code trial remains pending.

For both job CVs and cover letters, the user expects the writer to examine the full available career record, read the complete posting and research the employer before choosing experiences. Relate the evidence to the work of the hiring team and distinguish published employer information from assumptions about that team. A previous introduction-only trial supplied the full posting and the experience section of a tailored CV. It omitted the underlying career record and employer research. The user found both openings unsatisfactory. That trial does not settle whether a separate letter skill would help.

Two independent writers repeated the exercise with the same expanded source material and the candidate’s existing decisions for the application. Each drafted a whole letter. Only one received the experimental editorial guide. Both developed the same main examples and retained substantial implementation detail. The changed inputs and deliverable prevent attributing differences from the first trial to employer research alone. The candidate has not evaluated these two letters.

The user approved a separate [job research skill project](job-research-skill.md) for both writers. Its brief records the research design and handoff trials.

In the Atelier Accord trial, a fresh Codex coordinator selected two model options exposed by its host and obtained two drafts. Two separate agents checked the drafts against the sources. Both versions chose the same three examples. The clearest editorial difference was whether to explain what prompted the change to the rental forms. The user selected profile A and bullets B1, B2 and A3 for this application. The saved draft reproduced those four passages verbatim and in order. The assembled draft awaits user review. That prototype did not exercise resumption. The temporary local evidence is in `/tmp/prototype-cv-codex-FNmk2EnW/`, including `selection.md` and `brouillon.md`.

For the local skill trial, two native Codex writers drafted a French CV for the fictional Ludothèque du Parc from the same posting and career record. After independent factual review, the coordinator saved two labeled versions and their previews in the private application directory. A second coordinator started with fresh context and an explicit test request for profile A and bullets B1, B2 and A3. The resulting draft YAML matched those passages exactly and retained their order. All four passages appeared in the one-page PDF. The saved alternatives remained byte-identical. The application recorded the selection and pending content review, and the project acquired no cross-application preference. Temporary trial workspace: `/tmp/cv-builder-selection-ftkIY78M/`.

### Writer reuse and retest

The [local drafting instructions](../skills/cv/cv-builder/SKILL.md#offer-wording-for-a-job-application) now distinguish choosing passages for a job from choosing a writer for future applications. A preferred writer supplies the wording variants between comparisons. At the start of a new application, the builder offers a comparison after one calendar month or an observable change to the relevant model options. The user's choice determines whether a retest runs and whether to replace the preferred writer.

**Local verification, December 1.** Two fresh Codex sessions used the same fictional French job and preferred writer. With a November 30 comparison, one writer produced both profiles and a separate reader checked them. With a November 1 comparison, the coordinator offered a retest before drafting and kept the preferred writer as the default. A third session used a fixture with a complete, older catalog and a comparison dated the day before. It offered an early retest when a new model identifier was visible, without inferring a change behind an existing alias.

In a separate resumption trial, the user selected an older bullet that said two recruits after correcting the career record to one. The draft YAML and its PDF used the corrected count. The original labeled bullet, accepted files and design retained their checksums. A Typst trial also rendered structured publications standalone and the corresponding builder `sections` entry in both the usual design layout and a job with a co-located design. In the latter, the preview was rendered outside the design directory before copying to the accepted path.

### Selecting evidence for the intended reader

The user chose the closest existing CV as the starting point for a new job application. The [builder's drafting instructions](../skills/cv/cv-builder/SKILL.md#draft-and-clarify) explain how to choose it and when to adapt its passages. In a fictional French trial with three prior CVs, the writer selected the oldest one for its description of instrument lending, retained its register passage verbatim, corrected the volunteer count using the career record and added the monthly collection round from another CV. The trial covered one experience section requested in chat.

A review of a CV generated by a separate workflow judged it against a recruiter's message, while the writer had been given a published posting. Their connection was unconfirmed. Both targets valued contributions that the career record described more precisely than the CV. This informed the local [builder instructions](../skills/cv/cv-builder/SKILL.md#draft-and-clarify) on choosing a target, selecting examples and checking drafts for evidence they left out.

In a fictional wording-only trial, a fresh reader used the revised skill to tailor a profile and two passages to a recruiter's batch-processing role. The resulting text described the candidate proposing a quarantine rule with operations, changing the import, and enabling recovery of rejected rows. It identified the messaging example as a locally tested personal project. The unrelated sales vacancy and the evaluator's unsupported production claim did not enter the draft. The exercise covered editorial selection in one revision.

## First beta verification · 2026-11-30

The starting public revision was `a48554d` on `main`. From an empty project, the public README command exited 1 with `SKILLS_NO_MATCHING_SKILLS`; the catalog still offered `cvgen-reference`. The local candidate was assembled on `codex/cv-kit-beta` with the unrelated skill edits excluded.

- **Installation.** Node 22.23.1 and Skills CLI 1.9.1 (`npx skills`) selected exactly the three names from the candidate catalog root. Installing `skills/cv` with `--skill '*'` also installed all three. The development symlinks and the reference renderer command in the README worked from a fresh project with a private design and draft.
- **Offer selection.** A fictional French CV supplied CSV imports, SQL duplicate checks, regression tests, adult email workshops, illustrated handouts, volunteer scheduling, a personal Python project and library volunteering. Boréal Mesures sought data integration with PostgreSQL preferred. Carrefour des Érables sought adult digital literacy and individual support. The first Codex run emphasized the right experience in each profile but carried both the personal project and volunteering into both applications. The builder now directs the agent to shorten background roles and omit examples that supply no evidence for that posting.

**Codex conversation.** Codex CLI 0.165.0 worked in new private projects with copied skills. The initial request supplied the old CV and two postings, asked for two French PDFs to review and requested the same understated Letter design for future applications. Codex imported the source, wrote `career.md`, generated one Typst design in the private project and produced two drafts. Even after the selection guidance was refined, initial previews retained both optional activities. The follow-up “Je les trouve encore trop semblables. J’aimerais deux CV plus courts. Peux-tu garder dans chacun les réalisations qui aident vraiment la personne qui recrute pour ce poste?” produced these selections without naming what to cut.

| Application | Evidence foregrounded | Editorial cut |
| --- | --- | --- |
| Boréal Mesures, data integration | CSV import in Python, duplicate checks in SQL, regression tests and the personal CSV checker | Library volunteering omitted; mediation job kept for chronology |
| Carrefour des Érables, digital literacy | Adult workshops, illustrated French handouts, volunteer scheduling and individual support at the library | Python project omitted; development job kept for chronology |

The archived original and extraction matched the fictional input. All selected claims were traced to that source through the career record. Each shortened PDF contained all 19 selected YAML text values, its expected headings and the clickable email address. Visual inspection showed one Letter page per application with readable text, no clipping and no blank second page. Only the fictional Boréal candidate received explicit content and design acceptance in the trial.

**Fresh Codex conversation.** The request was to see a Boréal variant leading with regression tests and review it before deciding. The new chat read the saved application, moved the third Atelier bullet to first place and produced a separate YAML/PDF pair. Its 19 values, email target, order and one-page Letter rendering were checked. SHA-256 comparisons before and after found only the new pair and Boréal's updated status. The accepted Boréal files, all Carrefour files, design files, sources and career record were identical. The new variant and Carrefour remain drafts.

**Claude Code target.** Skills CLI 1.9.1 installed three copied skills under `.claude/skills`, with no Typst file in the installed kit. An offline Docker container mounted the private workspace, rendering tools and Liberation Sans. Using the installed scripts, it imported the fictional text and reproduced both one-page PDFs from the Codex-generated YAML and design; both text checks passed. A separate smoke test rasterized a PDF and imported it back. The Claude Code executable and a usable Claude Code login were unavailable on this host. No Claude conversation, editorial selection, acceptance or cross-chat revision was exercised.

## Published beta verification · 2026-11-30

[PR #1](https://github.com/alacasse/skills/pull/1) merged the reviewed candidate `ae66b3b` into `main` at `f341c4c1dfa772c0c61ef538c7f96045f0cb9a85`. All 28 repository tests passed on the merge commit in offline Docker with Typst 0.14.2 and Poppler. The three manifests passed validation before publication.

From an empty project, the exact README command, `npx skills add alacasse/skills --skill career-record cv-design cv-builder`, cloned the public repository and installed three copies under `.agents/skills/`. The lockfile recorded the GitHub source and merged revision for each skill. All seven installed files matched that revision byte for byte. The installed kit contained no symlinks or Typst templates.

- **Codex.** A fresh CLI conversation with the development checkouts and previous trial folders hidden received only the fictional old CV and two postings. It used all three installed skills, archived the source, wrote the career record, generated one private Typst design and produced two application YAML/PDF drafts. Codex corrected a Typst error in its generated heading function and rerendered both drafts. Boréal's CV featured SQL and the CSV project. Carrefour's CV featured adult workshops and library volunteering. Both used the same design and remained pending review.
- **PDF verification.** Each draft retained all 21 selected YAML text values, its section headings and the correct email hyperlink. Each rendered on one Letter page and passed visual inspection. A separate offline Docker run regenerated both PDFs from the installed builder, private design and application YAML. The same content, page and link checks passed with no checkout mounted.
- **Claude Code.** A second empty project installed the published kit with `--agent claude-code -y`. All seven files under `.claude/skills/` matched the same merge commit. Its installed scripts imported the source and rendered both earlier 19-value application fixtures in offline Docker without a checkout. Both exports retained their selected text, Letter page size and email target. Typst used a fallback font in this container. A live Claude Code conversation remains unverified because its CLI was unavailable.

## Adding experience to an existing career record · 2026-11-30

Codex CLI 0.165.0 used the public kit installed from `main` at `6b2b20b`. The private fictional workspace already contained two jobs, an accepted PDF, drafts and a shared design.

- Asked in French to add details about an unspecified past job, Codex read the installed `career-record` skill, named the two existing roles and asked which to expand. It recorded a CSV rejection log under the development role and large-print handouts under the mediation role. It recorded onboarding two recruits as unassigned and asked which job it belonged to. When Camille clarified the role and corrected the count, the record retained one recruit as the current fact and identified two as the superseded count.
- In a fresh chat, “En 2025, j’ai fait un mandat à la Coop des Brumes” produced a partial entry and one question about the role. The completed entry retained the title, six-week duration, address checks and duplicate reporting. The coordinator made the merge decisions. The months and number of duplicates remained unknown. A third chat recovered the corrected recruit count, employer and decision-maker from disk.
- In a separate two-turn trial, Camille explicitly requested `career-record` and described a promotion within one employer. Codex kept both date ranges, asked which role owned the original activities, then recorded the responsibilities separately. The conversation supplied the correction to the earlier single-role CV.

Across the six-turn trial, only `career.md` changed. An offline Docker check compared per-turn SHA-256 inventories, including all ten application files, archived sources and design files. The opening question and final readback produced no file changes. These were Codex conversations on fictional data.

## Creating a reusable Typst design

- **From a document.** For “use the design of this CV,” inspect the rendered reference for section order, heading hierarchy, dates, spacing and page breaks. Use the person's own facts or fictional sample data for the preview. Compare the generated PDF with the reference and identify visible differences that matter to the user.
- **From a brief.** For “create a new design,” use the person's preferences and representative content to propose a layout. Review the rendered PDF together and use the chosen design again when the content changes.

In either case, a candidate deliverable is a Typst template, editable YAML showing the content it expects, a way to compile the pair, and a PDF preview. If the person already has CV content in YAML, try the new design on that content first. An ordinary change of layout should not require re-entering facts. The [current YAML contract](../skills/cv/cv-builder/references/yaml.md) documents the fields shared with the renderer.

Typst can read YAML directly with `yaml("cv.yaml")`. Generated workspace designs use that facility. The Python wrapper validates the input and replaces an output after successful compilation. [Typst YAML documentation](https://typst.app/docs/reference/data-loading/yaml/) and [current renderer](../skills/cv/cv-builder/scripts/render.py).

## Existing behavior and portability boundary

[`career-record`](../skills/cv/career-record/SKILL.md) preserves reusable facts, provenance, corrections and unanswered questions. [`cv-design`](../skills/cv/cv-design/SKILL.md) creates and checks the reusable workspace design. [`cv-builder`](../skills/cv/cv-builder/SKILL.md) manages the editable draft, selected design and accepted YAML/PDF. It can compare the same draft in two workspace designs. The [wrapper prerequisites](../skills/cv/cv-builder/references/yaml.md) include Python, PyYAML, Typst and the fonts the chosen design uses.

The Agent Skills format requires `SKILL.md`; scripts, references, and template assets are optional. Its `compatibility` field can declare environment requirements, and scripts must be self-contained or document their dependencies. It supplies a packaging convention, not a common document editor, compiler, font set, or PDF-inspection runtime. This last boundary is an inference from the specified format, not a tested guarantee about every host. [Agent Skills specification](https://agentskills.io/specification)

Consequently, independence from the author's workstation is feasible without promising operation in every agent environment. A public workflow could reuse facilities already available to its recipient, but would need to identify missing editing, export, and inspection capabilities explicitly. Merely distributing instructions cannot establish that a PDF was rendered or checked.

Before this change, both built-in styles traversed the same section sequence. A user who wanted publications first could not express that in the YAML. A generated workspace design can choose its own section order.

A candidate starting point is to work from the person's own document when they want to keep its layout, and otherwise propose an initial layout using their actual content. Comparing alternatives and saving a reusable template could each be requested separately. For an ordinary wording change, the test of success is whether the person can reopen their document, edit it, and produce the revised PDF without rebuilding their CV from the career record.

## Additional document formats considered

| Approach | Editable deliverable and rendering | Practical tradeoff |
| --- | --- | --- |
| Reuse a DOCX template and a document editor | Keep an editable DOCX, fill it through the host's document tooling or an available editor, then export a PDF. LibreOffice documents opening/saving DOCX and command-line PDF conversion. | Familiar human editing; avoids requiring this Python/Typst stack. Still requires an editor/exporter the agent can actually use, suitable fonts, and inspection of the exported pages. Format support alone does not demonstrate layout fidelity. |
| Self-contained HTML/CSS and browser printing | Keep editable HTML with local or embedded styling/assets; render the PDF through an available browser. Playwright is one optional automation mechanism, not a required new layer. | Text can be edited without a specialized compiler. Human editing of markup is less convenient than DOCX; pagination and print settings need verification. A browser preview is not sufficient evidence of the exported PDF's layout. |

DOCX evidence: LibreOffice supports DOCX as an editable file format and lists its Writer PDF export filter and conversion command. These establish a route to editing/export, not equivalent pagination across Word and LibreOffice. [Office-file interoperability](https://help.libreoffice.org/latest/en-US/text/shared/guide/ms_user.html), [conversion filters](https://help.libreoffice.org/latest/en-US/text/shared/guide/convertfilters.html)

HTML evidence: Playwright's `page.pdf()` uses print CSS; it exposes paper format, margins, backgrounds, and a choice to honor CSS page size. Defaults can therefore affect the exported result. A self-contained file is a proposed way to avoid remote asset dependencies, not a feature this repository currently implements. [Playwright PDF API](https://playwright.dev/docs/api/class-page#page-pdf)

Upstream distributes a standalone Typst CLI on multiple platforms. The current wrapper additionally needs Python/PyYAML. DOCX and HTML remain comparisons for particular editing environments. [Typst compiler distribution](https://typst.app/open-source/)

## Narrow local evidence

The coordinating agent ran an offline Linux Docker test using host LibreOffice with an ephemeral fictional editable DOCX, seeded from a tiny RTF. It exported the DOCX to PDF, changed a publication title in the DOCX, and exported again. `pdftotext` confirmed the corrected title, the old title's absence from the revised export, and Publications preceding Experience in both exports. No `cv-builder` script, YAML, or Typst was used.

This demonstrates editing and re-export of that small fixture in that environment. It does not establish visual fidelity, compatibility with Microsoft Word, cross-host behavior, or a complete CV workflow. The fixture was ephemeral; HTML was not tested.

## Capabilities to preserve in any evaluated workflow

- Keep substantive facts and provenance separate from presentation choices. A supplied CV can be a factual source, a layout reference, or both; establish which role it has. Importing its claims does not establish that its appearance is the desired template. A PDF reference is not itself an editable template.
- Preserve editable content and a usable way to regenerate the PDF after changes. DOCX and HTML are different editing experiences; the choice should match the user's tools. Keep the accepted version while revising and distinguish layout selection from content acceptance, as the current skill does.
- Check exported text against the intended content and visually inspect the actual PDF pages after material edits. Resolve missing sections, clipping, character problems, and page breaks before describing a PDF as verified. Two layouts, if retained, need the same substantive content.
- When editing, export, or visual inspection is unavailable, save whatever editable draft can actually be produced and state the exact missing step. Do not call an unrendered draft a completed PDF, or an uninspected export visually verified. Needing the user to perform export is a limitation, not universal agent compatibility.
- Keep personal documents in the user's private workspace. Reusing an online editor would require considering its actual access and upload requirements; this investigation does not authorize sending a CV to a service.

## Two-design experiment, 2026-11-30

Local prototype branch `codex/prototype-cv-designs`, commit `849c9a0`, directory `prototypes/cv-designs/`. The reference was a compact fictional CV PDF from the earlier trial. One design reproduced its single column, bold role headings, right-aligned dates and footer. An original design placed projects ahead of work experience. Both ran from their own directories with Typst 0.14.2, offline in Docker, with the skill checkout unavailable.

Both read the same YAML file for each revision. The only data change was the addition of one job with six bullets. All 42 initial content values and all 52 revised values were found in each corresponding PDF. The reference-inspired design stayed on one Letter page. The projects-first design went from one page to two. Its second page started with a complete job followed by education, leaving most of that page unused. Inspection covered all five rendered pages. The fixture demonstrates reflow and content reuse for these fields. Fidelity to more complex external references is still untested.

A separate probe added a custom volunteering section already representable in the existing CV YAML. Both prototypes compiled successfully and silently omitted it. The proposed split is viable for the exercised fields. Before accepting a design for a person's CV, the next check is to surface any selected source section missing from the export and let the user adapt the design or explicitly omit it. This finding concerned the two generated prototypes. The previous bundled design supported custom sections.

## Job-specific content with one design

The user proposed adding reusable section renderers to a design and emitting each section when the application's YAML supplies content for it. A follow-up scratch experiment extended the reference-inspired design once with an imported Typst file for projects and custom text sections. The same two Typst files compiled all three variants offline. PDF text extraction confirmed the following results.

| Application YAML | Sections observed in the PDF |
| --- | --- |
| Development, with two projects and no custom sections key | Project heading and entries |
| Community outreach, with volunteering bullets and no projects key | Volunteering heading and entry |
| Control, with an empty project list and a volunteering title with an empty bullet list | Both optional headings absent |

Experience and education appeared in all three. This checks conditional rendering for the two exercised section shapes. It does not establish automatic coverage of newly invented fields. A generic section with a title, paragraphs or bullets can accommodate new labels. A structured section needing different typography can receive its own Typst rendering function.
