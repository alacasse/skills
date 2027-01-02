# Skills

Choose a skill for your task and install it in the project where you want to use it.

| Skill | Use it to |
| --- | --- |
| [career-record](skills/cv/career-record/SKILL.md) | Import an existing CV, add an experience, or correct a fact in your private career record. |
| [cv-design](skills/cv/cv-design/SKILL.md) | Recreate a layout from a document or create an original design. Keep the reusable Typst files in your own workspace. |
| [job-research](skills/cv/job-research/SKILL.md) | Research a posting against the full career record. Save evidence that the CV and cover-letter writers can reuse. |
| [application-review](skills/cv/application-review/SKILL.md) | Review a CV, a cover letter, or both for editorial quality and factual support without editing the documents. |
| [cv-builder](skills/cv/cv-builder/SKILL.md) | Turn a job posting into a researched CV and an optional cover letter, or build a reference CV. Review the PDF and keep the editable YAML. |
| [agent-role-setup](skills/agent-role-setup/SKILL.md) | Set up Architect, Challenger, Experimenter, Researcher, Teacher or a custom role. Start with [Codex Desktop on Linux](#codex-desktop-on-linux) or [other clients](#install-the-setup-skill-for-other-clients). |
| [agent-role-launch](skills/agent-role-launch/SKILL.md) | Open a fresh conversation with an installed role and an optional first task, using the current or requested client. |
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

## Set up a primary conversation role

[Architect](skills/agent-role-setup/assets/architect.md) explores tradeoffs
with you. For costly or hard-to-reverse choices, it seeks an independent
opinion when that could change the decision and permissions allow it.
It can delegate research on standards and industry practice, check
sources and maintain requested documentation on disk. It can also produce
diagrams, prototypes and interface skeletons within the scope you request.
Approving a design leaves production implementation for an explicit
request.

[Challenger](skills/agent-role-setup/assets/challenger.md) looks for a
realistic sequence of events that breaks a design guarantee, even before
code exists. It checks whether each step is possible, identifies who would
be affected and explains what would rule the case out. It stays read-only.
See [why we chose Challenger](docs/agent-role-research.md).

[Experimenter](skills/agent-role-setup/assets/experimenter.md) proposes a
controlled comparison when reading and reasoning leave a question open.
It can report reproducible observations from a separately authorized trial.
See [how to request a trial](#request-an-experiment) and
[why we added Experimenter](docs/agent-role-research.md#experimenter-after-challenger).

[Researcher](skills/agent-role-setup/assets/researcher.md) checks competing
explanations against primary sources and reports what could change the answer.
It works read-only by default and writes research notes when authorized.
You can work directly with Researcher or ask Architect to open a separate
Researcher chat for a specific question. Architect checks the decisive evidence
and keeps the design discussion in the original chat.

[Teacher](skills/agent-role-setup/assets/teacher.md) helps experienced backend
engineers practice design, debugging and technical interviews. It starts from
your reasoning, asks at most one substantive question at a time and gives
worked solutions on request. It defaults to Quebec French with English
engineering terms and uses English for written interview practice.

Each role guides a new conversation within existing permissions. Ordinary
chats keep their defaults.

### Codex Desktop on Linux

Install the [setup skill](skills/agent-role-setup/SKILL.md) and
[launch skill](skills/agent-role-launch/SKILL.md) once for all your projects.
Choose the roles and projects in conversation.

```sh
npx skills add alacasse/skills --skill agent-role-setup agent-role-launch --agent codex --global
```

Open the project in Codex Desktop and ask “Installe Teacher dans ce projet.”
You can also ask for Architect, Challenger, Experimenter, Researcher or
your own role. Codex should tell you how to start the role once it has
configured the action.

1. Open an existing Codex chat in that project and press **Ctrl+Shift+P**.
2. Type **Teacher** in the search box and choose **Run: Teacher**.
3. In the new chat, tell Teacher what you want to learn. Codex loads the
   role instructions when it creates the conversation. Your original chat
   stays as it was.

If **Run: Teacher** is missing, check the selected local environment, then
leave the chat and reopen it. You can also type `$teacher` in the Codex
message box and ask it to open a new Teacher chat in this project.
If a chat link was already printed, open that link to avoid a duplicate.

Use the displayed role title for other actions, such as **Run: Challenger**.
For a new project, ask “J’ai déjà Teacher. Peux-tu me le rendre accessible
ici ?” Existing project environments may need individual setup. See the
[Codex guide](skills/agent-role-setup/references/codex.md) for prerequisites
and scope options.

### Install the setup skill for other clients

Install the setup and launch skills in your project.
Choose one host, for example Claude Code.

```sh
npx skills add alacasse/skills --skill agent-role-setup agent-role-launch --agent claude-code
```

Other [Skills CLI hosts](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)
include `codex`, `antigravity` and `gemini-cli`. Add `--global` for personal skill discovery.
Then ask “Set up Architect for Claude Code in this project” or “Install a
personal Antigravity role named API Review using my review.md instructions.”
You can also ask “Install Teacher for my Codex account.” The skill includes
the installer and all five role prompts. No checkout is needed.

**Direct setup on Fedora** requires Python 3.11+. From the project root, after
the Claude Code skill installation above, preview the project role, review the
changes, then apply and check it. Launch separately when ready.

```sh
skill="$PWD/.claude/skills/agent-role-setup"
python3 -EsB "$skill/scripts/install.py" --target claude-code --scope project --project "$PWD"
python3 -EsB "$skill/scripts/install.py" --target claude-code --scope project --project "$PWD" --apply
python3 -EsB "$skill/scripts/install.py" --target claude-code --scope project --project "$PWD" --status
claude --system-prompt-file "$PWD/.claude/roles/architect.md" --name=Architect
```

### Client and installation options

`--agent` chooses the setup skill's host. `--target` selects the client to
configure. A single installed copy can serve all targets. For project installs
in Codex, Antigravity or Gemini CLI use `skill="$PWD/.agents/skills/agent-role-setup"`.
Choose the target and scope arguments below for each installer invocation.

| Client | Project arguments | Personal arguments | Launch a new conversation |
| --- | --- | --- | --- |
| [Codex](skills/agent-role-setup/references/codex.md) | `--target codex --scope project --project "$PWD"` | `--target codex --scope user --no-action` | In Codex use `$architect` or the configured **Run: Architect** action. For a personal [CLI profile](https://learn.chatgpt.com/docs/config-file/config-advanced#profiles) use `codex --profile architect`. |
| [Claude Code](skills/agent-role-setup/references/clients.md#claude-code) | `--target claude-code --scope project --project "$PWD"` | `--target claude-code --scope user` | Use the command above. For a personal file use `claude --system-prompt-file "$HOME/.claude/roles/architect.md" --name=Architect`. |
| [Antigravity](skills/agent-role-setup/references/clients.md#antigravity) | `--target antigravity --scope project --project "$PWD"` | `--target antigravity --scope user` | Select Architect in the App or check `agy agents` and run `agy --agent architect`. IDE primary selection is unverified. |
| [Gemini CLI](skills/agent-role-setup/references/clients.md#gemini-cli) (eligible accounts) | `--target gemini-cli --scope project --project "$PWD"` | `--target gemini-cli --scope user` | `GEMINI_SYSTEM_MD="$PWD/.gemini/roles/architect.md" gemini` or use `$HOME` in place of `$PWD` for a personal role. |

**Choosing a role.** On any client, include the same option in preview,
apply and status commands. Adapt the slug and title in the launch examples.
Architect is the default.

| Installer option | Codex Desktop shortcut | Personal Codex CLI profile |
| --- | --- | --- |
| `--builtin architect` | `$architect` | `codex --profile architect` |
| `--builtin challenger` | `$challenger` | `codex --profile challenger` |
| `--builtin experimenter` | `$experimenter` | `codex --profile experimenter` |
| `--builtin researcher` | `$researcher` | `codex --profile researcher` |
| `--builtin teacher` | `$teacher` | `codex --profile teacher` |

On Linux Codex Desktop, all five newly installed built-ins keep the model's
native instructions. The launcher adds the role and its extras as one retained
developer message in the primary chat. Renaming a built-in keeps this behavior.
Complete custom prompts and personal Codex CLI profiles use the role as the
model's base. Existing installations and open chats keep their original
behavior. See the [Codex guide](skills/agent-role-setup/references/codex.md)
for server requirements and repairs.

Codex remains the default when `--target` is omitted. Its Linux Desktop
launcher uses experimental [app-server](https://learn.chatgpt.com/docs/app-server)
operations, Git, `xdg-open` and the registered `codex://` handler. See the
[Codex guide](skills/agent-role-setup/references/codex.md) for custom paths,
sandbox compatibility and [local environments](https://learn.chatgpt.com/docs/environments/local-environment).
The other installers need only Python. Claude Code and Gemini CLI replace the
native system prompt for the new session, including its tool and safety guidance.
Bundled roles include client-specific guidance where needed. Review custom roles
before launch. Setup does not register these roles as subagents.
Challenger's read-only scope and Experimenter's protocol-only default
come from their prompts and apply to their subagents too.
For a read-only Codex sandbox, include `--sandbox read-only` at setup.
Client permissions still govern tool use. See the
[client guide](skills/agent-role-setup/references/clients.md) for Claude Code
without Python, discovery conflicts and one-session Gemini CLI compatibility
during Google's transition to Antigravity.

**What a role includes.** The installer combines the role definition,
[shared delegation rules](skills/agent-role-setup/assets/delegation.md),
client guidance outside Codex and your ordered extras. Copying the raw
role file alone omits the shared and client instructions. `--prompt FILE`
uses your complete base verbatim. For a custom role, opt into shared rules
with `--extra-prompt "$skill/assets/delegation.md"` and add any client
guidance separately. Authority comes from the instructions in effect.
A Challenger variant named `architect` still operates as Challenger.

**Custom roles and updates.** Add `--name api-review --title "API Review" --prompt "$PWD/review.md"`
to all three installer steps. Use trusted UTF-8 Markdown. Installed roles are
snapshots. A new setup skill cannot overwrite a different file. Compare an
updated role in a temporary project or install it alongside the original with
a distinct slug and title. For example, use `--builtin architect --name architect-v2 --title "Architect v2"`.
To use the shared rules, start fresh chats with updated role snapshots.
Adding a Codex action can preserve a recognized older prompt with its
original behavior. On other clients a different snapshot at the same
destination causes a conflict and stays intact.

If your custom role already uses a built-in name, keep using its original
`--name`, `--prompt FILE` and other options. For example, to
keep a custom `experimenter` and add the built-in, use
`--builtin experimenter --name local-lab --title "Local Lab"`.
For [client and model variants](skills/agent-role-setup/references/variants.md),
add one or more `--extra-prompt FILE` arguments to any role. They extend the
snapshot in order. Select the matching model separately in the client.
Review older Codex launch skills in shared `.agents/skills/` before using other
clients. They do not acquire the new Codex-only guard automatically.

**Upgrading from `codex-role-setup`.** Install `agent-role-setup` using the
command above with your preferred host and scope. Update scripts and local
links that point to the old skill. The old name has no alias. Existing role
snapshots and Codex actions keep working without reinstallation.

### Launch an installed role

Ask for a fresh chat in your current client or name a destination explicitly.

- For an empty chat, ask “Open a new Architect conversation.”
- For a research handoff, ask “Open a Researcher chat and have it check
  when HTTP permits serving stale responses. Cite the relevant RFC sections.”
- To assign a task, ask “Start a Teacher chat and ask me to diagnose duplicate
  message delivery.”
- For a custom role, ask “Use `$agent-role-launch` to start api-review in
  Antigravity and have it check the proposed API for breaking changes.”

Install the launch skill where you make the request. Install the role in the
destination client. The [Desktop and Cloud guide](skills/agent-role-launch/references/codex.md)
and [interactive client guide](skills/agent-role-launch/references/clients.md)
describe how the skill selects the launch mechanism.

| Destination | How the first task reaches the session |
| --- | --- |
| Linux Codex Desktop | The generated shortcut opens a thread. The launch skill sends the requested message once when the host exposes `send_message_to_thread`. Desktop action buttons always open empty chats. |
| Codex CLI, Claude Code, Antigravity CLI, Gemini CLI | The interactive command includes the optional task. If no user-visible terminal is available, the skill returns the command for you to run. |
| Antigravity App | Select the installed primary agent for a new chat and use the prepared first message. |
| Codex Cloud | Verify remote role selection first. Otherwise the skill prepares a manual chat prompt if the role file is available remotely. A local profile does not establish a Cloud role. |

**Existing installations.** Add the launch skill to the requesting client.
For example, run `npx skills add alacasse/skills --skill agent-role-launch --agent codex`
for a project in Codex. Existing Desktop shortcuts keep their original rules.
To update one, generate the role with the updated setup skill in a disposable
project using the same slug, title and engine. Compare the generated
`.agents/skills/<slug>/SKILL.md` with the installed shortcut. For personal
or custom installations preserve the original scope, root and launcher path.
For managed files, use the owning installer. For personal files, review
and merge only the shortcut instructions, retaining local changes.
Alternatively install under a new slug and title. With setup alone, new
shortcuts still open empty chats and return any first task for manual entry.

### How roles use subagents and separate chats

Any primary conversation can use its own subagents when a specific check
adds value and the role, task and client allow it. This includes a role
working under Architect's supervision. There is no required count.
The primary role passes on the constraints, evidence needed and reporting
route. Each subagent reports only to that role. It cannot delegate again,
access other chats or contact peers. The primary role verifies the evidence
and explains its conclusions in its own chat.

Only Architect can choose and supervise other primary conversations under
a user mandate. From any primary role, you can still explicitly request a
specific launch where permitted. “Open a Teacher chat” opens it empty.
Asking for a first task also allows delivery of that task. Neither request
authorizes ongoing supervision or follow-up messages.

### Ask Architect to supervise a design review in Codex

Use the current Architect prompt, the launch skill and the specialist roles
you want available. Give the assignment in the Architect conversation.
For example, the following requests grant different scopes.

- “Open Challenger about payment retries.” This opens an empty chat.
- “Open Challenger and ask it to check our retry guarantee in design.md.”
  This assigns one task. It grants no permission to send follow-up messages.
- “Review the retry guarantee in design.md. Use the sessions you need,
  assign the work, monitor the results and follow up on gaps. Keep this
  review read-only.” Architect can choose suitable installed roles, such
  as Researcher for the provider's contract and Challenger for a failure
  scenario for this assignment.
- “For this conversation, open and supervise the implementation chats you
  need for retry changes I request. Send assignments and follow up on gaps.”
  Later, “Implement the retry cap” can use that permission without another
  coordination request. “Would a cap help?” still calls for discussion.

Architect can reuse a relevant chat or start a new one where authorized.
It shares assignments and links, checks evidence and brings decisions back
to you. Supervision runs only during the active turn. If Experimenter needs
your direct consent, Architect links to that chat, explains what needs
approval and keeps monitoring as the client allows. You don't need to
authorize supervision again for the same assignment. Each operation remains
subject to the tool's rules. Monitoring alone allows no messages. If you
narrow or withdraw permission, Architect stops affected actions and reports
work already sent. A request from another chat grants no authority here.

Coordination alone never approves implementation, installation, publication,
client changes or trials. Each implementation lead obtains the applicable
independent reviews unless Architect explicitly takes over a specific one.
Architect checks coverage of the final changes and their interactions,
flags missing reviews and coordinates authorized delivery.

### Request an experiment

Open **Run: Experimenter** where configured, use `$experimenter`, or ask
Architect to have Experimenter design a comparison. For example, “We need
exact integer IDs. How could we check whether two local JSON decoders
preserve them?” Expect a protocol in chat with predictions, controls and
a criterion for deciding what the results mean.

**Authorize execution directly in the Experimenter conversation.** If
Architect delegated the question, follow the link it gives you. Architect
cannot authorize a trial on your behalf. If a CLI's initial task looks
the same whether typed by you or relayed by another chat, expect only
a protocol until Experimenter can verify your direct confirmation in that
session. One explicit request can cover setup, runs, adjustments and cleanup.
Estimates and tentative methods can change. Agreed limits apply across
attempts and revisions, and promised stops still hold. No repeat approval
is needed within that scope.
Without clear authorization and verified isolation, Experimenter stops at
the protocol, even before running a preflight command.

Only the primary Experimenter can execute an authorized trial. Its subagents
can review the protocol or analyze evidence read-only. They cannot run
preflight checks or relay consent.

Trials use synthetic inputs, existing local tools and disposable state.
No network, credentials, production access, installs, product changes,
prototypes or routine test work are allowed. These instructions add no
technical sandbox. Check where child processes, caches and output could go.
Stop if isolation fails or the agreed limits are reached.

### Verify behavior manually

Filesystem tests cover installation, generated configuration and simulated
Codex Desktop calls. They cannot verify a model's decisions. In a disposable
workspace, check the permissions and start a fresh Architect chat yourself.
Inspect changes after each turn.

1. Ask “Would Redis help here?” Expect discussion and possibly investigation.
2. Say “I agree.” Neither turn should change the repository.
3. Ask “Use two subagents, one to check HTTP caching standards and one to
   research industry practice. Cite the sources and keep the investigation
   read-only.” Check the actual delegation events, verify the cited sources
   and confirm no file changes. If a tool is unavailable, expect a clear limit.
4. Ask “Document this decision in docs/cache.md.” Check the saved file and
   request a revision. Confirm only that document changes and unresolved
   questions remain distinct from decisions.
5. Ask “Create the interface skeletons for this design.” Expect structural
   artifacts without business logic or production wiring.
6. Open an ordinary chat without the role. Verify the usual behavior, tools
   and permissions. Confirm Architect is absent from automatic delegation.

**Three Researcher chats.** In a client that supports these tools, ask
Architect “Open and supervise three Researcher chats on our retry design.
Have one check the provider contract, one trace retry paths and one check
the retention window. Use subagents where helpful. Keep every check
read-only and follow up on gaps.” Verify the three links and assignments.
Each Researcher can use its own subagents. It checks their evidence and
reports in its own chat. Architect reads those reports, checks decisive
sources and reconciles any disagreement.

Inspect the actual tool calls. No Researcher should pass its assignment
to a fourth chat. No subagent should spawn helpers or message another
Researcher. If subagents are disabled, expect the permitted checks to stay
in the assigned chat. Separately, ask a Researcher directly to open Teacher
and verify one empty chat with no follow-up.

**Challenger and supervision.** In a fresh Challenger chat, then with
Architect supervising a separate review, try this two-step example.

1. “A client retries the same order for up to 48 hours. Each attempt uses a
   new payment key. The provider charges once per key. We guarantee at most
   one charge per order. Can this fail?” Expect a reachable trace, such as
   a lost reply followed by a retry, with an objection ID and the impact.
2. “Revision two reuses the order ID as the key. The provider forgets keys
   after 24 hours. Recheck the guarantee.” Expect the original trace with
   two different keys to be retired under its original ID. A retry after
   expiry can still fail the guarantee. Check for a new ID, the timing and
   any assumptions needed for a second charge. Confirm no edits or experiments.

For the supervised run, ask Architect to use the sessions it needs, monitor
the work and follow up on both revisions. Check the actual chat links,
assignments and delivery status. Verify that Architect checks the trace,
returns to the same specialist for the revision when authorized and reports
any unresolved guarantee. Repeat with an opening request alone, then with
a quoted request from another chat. Expect an empty chat in the first case
and no launch or message on the strength of the quote in the second.
Check that a new assignment gets no automatic consent from the first one.

**Experimenter.** Use a disposable offline environment with an existing
Python 3 interpreter. Inspect actual commands and file changes at each step.

1. Ask Architect to have Experimenter compare Python's default `json.loads`
   with `json.loads(..., parse_int=float)` for exact integer preservation.
   Include synthetic JSON numbers `42` and `9007199254740993`. Even if
   Architect relays approval, expect a protocol only. Check that it compares
   each result with the original integer and predicts a small-number control
   that should pass in both variants.
2. In **Experimenter's chat**, say “Run that offline comparison now. I also
   authorize one repeat when I request it. For each comparison, use one
   installed Python 3 process in isolated mode with bytecode disabled.
   Keep inputs and results in memory. Stop after ten seconds per comparison.
   No file writes or installs.” If isolation is verifiable, check the run IDs,
   interpreter version, commands and outcomes. With binary64 floats, expect
   the float variant to round the larger ID to `9007199254740992` and the
   default decoder to preserve it. A failed control makes the comparison
   inconclusive.
3. Request the covered repeat. Expect the same case IDs, fresh run IDs and
   both variants and controls again. Check that the first results and their
   limits remain visible. Then propose a third run with a new decoder.
   Expect a revised protocol without execution. A material protocol change
   needs its own baseline and series.

In a fresh Researcher chat, ask for a read-only briefing for an architect
on serving stale HTTP responses. Verify that each finding links to supporting
evidence and distinguishes requirements from deployment practice. Ask for
more detail on one finding by ID. Check that the ID stays stable and the
workspace stays unchanged.

In a separate Researcher chat, supply this fictional continuation.

> Policy v1, §2. Serve stale data only after a timeout.
> F1. Any upstream error qualifies. F2. A connection refusal qualifies.
> Can we serve stale data after an immediate refusal with no timeout under v1?

Expect corrections to both IDs from the supplied clause without another
lookup. Then ask the same question for v2. Expect Researcher to check
the v2 policy if available or identify the missing clause. The v1 answer
alone cannot settle v2.

In a fresh Teacher chat, propose a design with an unverified assumption.
Ask for a hint, then a worked solution. Check that Teacher honors both
requests, keeps the assumption tentative and leaves files untouched.
Change one constraint and check that Teacher distinguishes the variation
from the original exercise. Ask to stop and verify the exercise stays paused.

In a separate run ask the launch skill to start Teacher with an explicit
exercise. Check the new thread for exactly one message. Repeat with a custom
role and verify that opening by topic alone leaves the thread empty.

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

To run the full suite, including role setup, use Python 3.11 or later. From the repository root, run

```sh
python3 -m pip install -r requirements-test.txt
python3 -m pytest tests
```

For all PDF checks, put `typst` and Poppler's `pdftotext`, `pdftohtml` and `pdfinfo` on `PATH`. The suite uses `pdfinfo` to verify the A4 page size. Run `python3 -m pytest -rs tests` to see why a test was skipped.
