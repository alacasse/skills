# One launch policy for installed roles

**Decision:** Architect, Researcher, Challenger, Experimenter, Teacher,
renamed built-ins and custom roles follow the same first-message policy.
Skills owns the role definitions, setup generator and launch procedure.
A downstream installer may select and pin them, but must not maintain its
own prompt or launcher implementation.

**Previous release.** Skills `1864a8c` combined the shared launch procedure
with Desktop discovery and preserved known snapshots when adding actions.
The downstream `codex-config` release at `37b90a0` distributes Architect and
opt-in Teacher from that revision.

**Current direction.** Skills `d9f645a` added Researcher and `7f2f28e`
added Challenger and supervision by Architect. The generator now includes
Experimenter for controlled comparisons and a shared delegation policy
for all built-ins.
See [research, alternatives and decision](agent-role-research.md). A source
change does not upgrade installed snapshots or a downstream pin.

## Observable contract

| Request | Expected result |
| --- | --- |
| How do I start this role? | Explain the available entry points. Do not install or launch anything. |
| Set up or restore a role | Check the profile, shortcut and project action separately. After setup, explain how to open a new conversation. Do not open one as a test. |
| Run action, new chat request, title or topic alone | One new conversation in the requested role and project, with no first turn. The original conversation keeps its role. |
| Open a role and give it an explicit task | Open once and pass only the authorized task, at most once, through the verified destination's supported mechanism. |
| In this chat, ask Architect to use the sessions needed for a defined assignment and supervise their work | Choose useful installed roles without requiring a list. Reuse relevant conversations, launch new ones as needed and follow the results through verification during the active turn. Send briefs and follow-ups only as covered by the user's request and each tool's rules. |
| Permission covers only part of the work, is withdrawn, or the assignment expands | Stay within the remaining scope. Ask only for missing authorization before taking an uncovered action. |
| Message delivery is unavailable | Return the existing link and task for manual entry when possible. Never substitute a regular chat. |
| Creation or delivery is uncertain | Inspect the existing result if possible. Report uncertainty; do not resend or relaunch. |

`agent-role-setup` generates the profile, prompt, launcher and shortcut.
`agent-role-launch` owns consent, destination selection and delivery.
Shortcuts supply the guarded command, not another copy of the handoff rules.
Desktop buttons and the Python launcher never send a message. On Desktop,
only a successful launch's returned thread ID can receive its task. Never
infer authorization from another thread. Keep host checks, permissions,
project selection and the prohibition on simulated Codex variables intact.
Retain client-specific instructions and safe manual fallbacks outside Desktop.

An explicit delegation request can cover a whole assignment, not future
unrelated work. It does not grant permission to implement a design, install a
role, cross a client boundary or pass the assignment on to more chats.
Distinguish the first task from a new, authorized follow-up in the same
chat. A missing confirmation is not an invitation to reissue the first
task as a follow-up.

## Primary conversations and local subagents

**User decision.** Only Architect orchestrates independent conversations.
Every primary role can use its own subagents when that helps and the client,
role and assignment allow it. These are different operations:

| Situation | Who does what |
| --- | --- |
| A person opens Teacher directly or asks to open a specific role | No Architect intermediary is required. Honor the explicit launch within the rules above. A requested launch does not turn Teacher into a supervisor of other chats. |
| Architect commissions three independent Researcher conversations | With the necessary mandate, Architect assigns and follows the three leads. Each may use local subagents or work alone. Each checks sources and posts its synthesis in its own conversation. Architect reads the three reports, verifies decisive evidence and resolves disagreements. |
| A local subagent needs another opinion or broader access | It reports the gap to its own lead. It cannot delegate again, open a chat, message peers or report directly to another conversation. No automatic forwarding is needed or authorized. |
| A client lacks subagents or the person disallows them | The lead does what it can directly and explains material limits. Another conversation is not a fallback for a denied tool. |

The lead passes the limits and reporting route in each brief. This matters
when the recipient is an ordinary implementation chat, an old installation
or a subagent that does not inherit its parent's instructions. A brief can
restrict the work but cannot override stricter rules at the destination.

**Implementation choice.** The generator includes the
[shared instructions](../skills/agent-role-setup/assets/delegation.md)
in every built-in, including future additions and renamed variants. A name
does not confer Architect's authority. A complete custom prompt stays
verbatim; opt in explicitly as described in the
[variant guide](../skills/agent-role-setup/references/variants.md).
These are prompt instructions, not a change to client permissions or
registration of the roles themselves as subagents.

**Paper check.** An ordinary chat interpreted six scenarios covering the
three Researcher leads, a subagent inheriting its parent's prompt, a direct
Teacher request, Challenger renamed `architect`, an Experimenter preflight
and unavailable or disallowed subagents. It initially questioned whether
“open Challenger about retries” should send a task. After clarification,
it treated this as an empty launch and correctly traced the reporting
restriction through an ordinary implementation chat to its reviewer.
No chats or subagents were launched by that simulation. The
[manual checks](../README.md#verify-behavior-manually) cover actual routing.

## Experimenter execution boundary

Opening [Experimenter](../skills/agent-role-setup/assets/experimenter.md)
and requesting a comparison from Architect yields a protocol, not permission
to run it. If execution is needed, Architect points the person to that
conversation. Only a direct user request there can authorize the trial and
its effects, including setup and cleanup. One request can cover a bounded
series. Recheck coverage on revision; stop if withdrawn or exceeded.
Local subagents can check the protocol or analyze supplied results
read-only. Only the Experimenter lead may conduct an authorized trial.

Client permissions remain necessary. The prompt is not an isolation mechanism.
If the role cannot establish isolation before the first trial command, it
reports the missing condition instead of trying the command. Neither consent
nor an available tool extends this role to production, installation or
product changes. See [design challenges and comparison criteria](agent-role-research.md#experimenter-after-challenger).

## Experimenter and shared delegation verification in Skills

Temporary user and project installations covered all five built-ins on
Codex, Claude Code, Antigravity and Gemini CLI (40 combinations). The
manual Claude Code recipe matched the generated prompt using a stub.
For each of the four built-ins from `7f2f28e`, Codex reused the snapshot
when adding an action. The other three targets refused replacement without
changing the old files. These checks do not upgrade previous instructions.

The tests also cover a custom role named `experimenter`, renamed roles,
ordered extras and conflicts with local changes. The
[paper exercise](agent-role-research.md#paper-trial-batch-readers)
used a draft, not a live profile.

The next check is the [manual comparison](../README.md#verify-behavior-manually)
in a disposable, isolated client. Inspect the actual recipient, consent,
commands, side effects and replay. Generation tests cannot establish these.

## Challenger verification in Skills

In temporary projects, Skills CLI 1.10.1 copied both skills byte for byte.
The copied setup generated Challenger for Codex, Claude Code, Antigravity and
Gemini CLI. Adding a Codex action preserved existing Architect files from
`915e47e`, `07847f8`, `1864a8c` and `d9f645a`, both with the standard role
and a variant with two extra prompts. These checks concern generated files,
not live client behavior.

The [booking exercise](agent-role-research.md#paper-trial-three-revisions-of-a-booking-design)
used a candidate prompt in an ordinary chat. The remaining check is to
[exercise the installed roles](../README.md#verify-behavior-manually) in a
disposable project: verify the actual role, recipients, message counts,
revision follow-up and absence of unauthorized work. No downstream release
or local profile update is implied.

## Historical migration plan for Architect and Teacher

The following steps document the earlier release plan. They do not describe
the deployment status of any installation or a rollout plan for Researcher.

### 1. Reconcile Skills before changing the installation

Preserve a recoverable snapshot of all local edits, including untracked
work. Recheck the remote tip and reconcile in an isolated checkout based on
it. The initial comparison was local `efbfead` against published `50a9d98`.
Resolve the README, setup skill and `scripts/role_setup/codex.py` together:
keep the published generic launch procedure and the local discovery guidance.
Keep the Teacher prompt byte-for-byte. Review the setup metadata, Codex guide
and tests even where Git merges cleanly.

Separate **adding a project action** from **upgrading a role**. Reusing an
exact known snapshot must not rewrite it or change its first-message policy.
Cover the old manual Teacher shortcut and launcher, the previous Architect
handoff shortcut and the published generic shortcut. Reject local variations
instead of guessing from a role name. Route managed links to their installer;
do not relax the setup generator's refusal to write through symlinks.

Run the complete Skills suite and independently review the resolved diff
against both inputs. After authorized publication, verify the remote SHA,
fast-forward local main only after accounting for all saved work, and verify
equal tips and a clean tree. If either side advanced, reconcile again. No
forced push or destructive reset.

### 2. Build one reviewed release in codex-config

Extend the verified Architect bundle rather than introducing another
installer. Reuse the manifest's `requires` mechanism: both the existing
`architecture-profile` and a Teacher feature depend on one shared feature
providing `agent-role-setup` and `agent-role-launch`. Generate both built-ins
from the same clean checkout as those skills. Custom roles use the same
generator without becoming automatically managed. Leave unrelated skill
pins and local configuration changes out of the release.

Prepare a reviewable revision and file-hash diff from a published Skills
commit. Keep generator approval explicit; a manifest edit must not authorize
arbitrary code. Verify the complete artifact inventory before use and on
cache reuse. Keep the previous bundle available. Update the installer,
ownership reporting, status, version, changelog and upgrade instructions
together. Future upgrades repeat this process, not edits to installed files.
Preview all installed consumers of the shared feature before a partial
upgrade; refuse a mixed release or explicitly upgrade them together.

### 3. Prove the upgrade and rollback in isolation

Use temporary homes and disposable projects. Exercise a cold install from
the published commit, upgrade from the previous managed Architect and
unmanaged Teacher, repeat installation, then restore the previous state.
Check dry-run accuracy, ownership, cache tampering, conflicting files,
duplicate discovery, missing launch skill, and interruption between link
updates and installed-state recording. Link updates are not atomic.

Validate all targets before switching. Make shared skills available before
dependent shortcuts. Save prior link destinations, personal files, project
actions and installer state outside discovery. On failure restore the prior
shortcuts before withdrawing dependencies, restore personal files and
reconcile recorded state. Verify status and inspect stale links individually;
do not rely on a global prune. Publish the reviewed configuration only after
this rehearsal succeeds.

### 4. Migrate and verify the real installation

Inspect ownership and every active discovery root first. Compare the
personal Teacher files against the saved versions. Explicitly migrate its
manual-only shortcut to the generic one; keep a recoverable copy outside
discovery. Stop on unexpected edits. Use a persistent configuration checkout
for managed links. Preserve existing project environments and custom actions.
Register actions only in intended projects, passing Teacher's required title.

Verify one effective shortcut per role and one copy of each shared skill in
a fresh session. Check the actual Desktop menu, not just files or `--check`.
For both built-ins exercise **Run**, the shortcut and the CLI profile.
Compare effective prompts and permissions. Exercise a disposable custom role
and a renamed built-in. Check empty launches and explicit tasks separately,
including direct use of the shared skill. Verify the recipient and message
count in the resulting conversation, not just the returned link. Record
unavailable clients and unverified behavior separately from passing checks.
