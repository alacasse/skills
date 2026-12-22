# Choosing the next partner for Architect

**Decision.** The user chose **Challenger** first and asked for the same
supervision workflow to work with Researcher, Challenger and future roles.
Experimenter is the next candidate, not part of this change. The
[launch contract](agent-role-reconciliation.md#observable-contract) governs
delivery. The [Architect](../skills/agent-role-setup/assets/architect.md) and
[Challenger](../skills/agent-role-setup/assets/challenger.md) prompts own the
working instructions. This note records the evidence and tradeoffs.

## What was missing?

At Skills revision `d9f645a`, two independent Researcher conversations
examined the local tools and published engineering cases. Architect checked
the decisive sources and asked the local investigator to challenge both
leading candidates. No role was evaluated in a controlled comparison.

**Local findings**

- **L1 — Implementation was already covered.** Architect sends authorized
  coding, prototypes and tests to ordinary Codex chats and verifies the
  results. A codebase investigator answers bounded questions about existing
  code; a diff reviewer looks for regressions in changes. Neither needs to
  be a new primary conversation. See the [implementation boundary](../skills/agent-role-setup/assets/architect.md#codex-delegation).
- **L2 — General criticism was already covered too.** Architect weighs
  alternatives and failure modes. [Researcher](../skills/agent-role-setup/assets/researcher.md)
  seeks contrary evidence and revises findings. [Teacher](../skills/agent-role-setup/assets/teacher.md)
  varies a problem to develop the learner's judgment. The available
  domain-modeling and grilling skills can surface edge cases or question a
  plan. A generic Design Reviewer would have an unclear job.
- **L3 — Experimenter was the initial local recommendation.** When reading
  is insufficient, compare alternatives under the same conditions and report
  the protocol, observations, counterexamples and limits. The available
  prototype skill focuses on a throwaway demonstration. [Port by Contract](../skills/port-by-contract/SKILL.md)
  preserves behavior across rewrites and [Test Quality Review](../skills/test-quality-review/SKILL.md)
  evaluates tests. None specifically owns a series of controlled comparisons.
- **L4 — The local recommendation changed on follow-up.** A good brief and
  an ordinary chat could already run the [manual role checks](../README.md#verify-behavior-manually).
  A role cannot supply access to an unavailable client. A [separate reader
  reused after revision](cv-builder-distribution.md#independent-application-review--2026-12-02)
  also worked with a skill and subagent. The same objection applies to
  Challenger: a Researcher with a scenario-analysis skill is a credible
  alternative. Continuity alone does not establish a need for a new role.

**Why keep Experimenter on the list?** In the [two-design trial](cv-builder-distribution.md#two-design-experiment-2026-11-30),
both Typst layouts preserved all 52 values in the revised fixture, yet both
silently omitted a custom volunteering section in a separate probe. A
[follow-up](cv-builder-distribution.md#job-specific-content-with-one-design)
varied which sections were present and included an empty control. The value
was in choosing what to vary and inspect, not in producing another PDF. The
historical probe is in `849c9a0:prototypes/cv-designs/probe.py`; the current
[builder](../skills/cv/cv-builder/SKILL.md) explicitly checks selected content.
Similarly, [SQLite's BLOB comparison](https://www.sqlite.org/fasterthanfs.html)
shows why workload, caching and hardware matter when transferring a result.
Revisit this role if repeated trials need dedicated experimental discipline.
Running experiments would require its own authorization.

## What changed real designs?

The external investigation recommended a narrower role: **follow a specific
guarantee through design revisions and actively try to falsify it**.

| Evidence | Design lesson |
| --- | --- |
| **E1.** [AWS, Newcombe et al., p. 9](https://lamport.azurewebsites.net/tla/formal-methods-amazon.pdf#page=9): a reviewed fix still allowed the bug through a different execution trace. A second fix was checked. | Replaying the original trace is necessary but insufficient. Look for another route to the same failure. |
| **E2.** [MongoDB, Oplog commitment rule](https://www.mongodb.com/company/blog/technical/rapid-prototyping-safe-logless-reconfiguration-protocol-mongodb-tla-plus): a committed entry in the first configuration was not committed in the second before moving to a third. The team added a precondition. | Follow the guarantee across transitions, not just each adjacent pair. State the missing condition. |
| **E3.** [Figma, Syncing trees of objects](https://www.figma.com/blog/how-figmas-multiplayer-technology-works/): concurrent moves can make two objects each other's parent on a client. The team accepted temporary disappearance until server rejection. | Specify who observes the violation and for how long. A deliberate tradeoff is not automatically a defect. |

The [SEI's scenario-based analysis](https://www.sei.cmu.edu/library/scenario-based-analysis-of-software-architecture/)
and [quality attribute workshops](https://www.sei.cmu.edu/library/quality-attribute-workshops/)
also connect concrete scenarios to properties stakeholders care about.
These sources support a method, not a staffing rule. AWS and MongoDB used
model checkers. Reasoning in a chat is not a substitute for model checking,
an experiment or evidence about a deployed system.

## Calibration case: sending the first task

Consider the **proposed** guarantee “an explicit task reaches the right role
exactly once, even if confirmation is lost.” After opening the intended chat,
two histories can look identical to the sender:

1. The request is lost before acceptance. There is no confirmation and no
   delivery.
2. The recipient accepts the request but the confirmation is lost. There is
   no confirmation and the request may already be running.

The [Desktop procedure](../skills/agent-role-launch/references/codex.md)
allows one initial send to the verified destination. On uncertainty, inspect
the existing conversation if possible and do not resend or relaunch. History
1 contradicts the proposed guarantee, **not** the actual contract. A proposed
blind retry would risk duplicate work in history 2. [AWS's discussion of
idempotent retries](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)
illustrates why safe retries need additional guarantees; none are assumed
here. These are hypothetical traces, not observed delivery failures.

In the actual investigation, a request relayed from another chat did not
provide local authorization. After direct confirmation, two Researcher chats
accepted separate briefs and the original local investigator answered
follow-ups. That demonstrates the earlier supervised workflow, not the new
Challenger behavior or recovery from a lost acknowledgment.

## Why select a role anyway?

The user wants an independent interlocutor that Architect can call without
re-explaining the method. Its useful output is a short, reviewable account
of which promise fails, under which reachable conditions, and what remains
unresolved after a revision. Architect owns the tradeoff. A one-off question
does not require a separate chat.

### Paper trial: three revisions of a booking design

A fresh ordinary Codex chat read the candidate Challenger prompt and
simulated its response to one revision at a time. The contract limited
confirmed bookings to the slot's fixed capacity at server acceptance.
Displayed availability was advisory; the designer's wish for an always
current display was not a commitment.

| Proposal | Observed response |
| --- | --- |
| V1. Read the count and insert a booking in separate atomic operations. | **C1:** two processes read zero, then both insert into a slot of capacity one. The display wish was kept out of the verdict. |
| V2. Serialize transactions per slot. Atomically consume a free place on confirmation. Each cancellation delivery cancels the booking and restores a place. Delivery is at least once. | Retired C1. **C2:** delivering one cancellation twice restores two places. Two new confirmations can now exceed capacity. |
| V3. Restore a place only on an actual confirmed-to-cancelled transition in the same transaction. No other operations or ID reuse. | Kept C1 closed and retired C2. Starting empty, free places stay nonnegative and free places plus confirmed bookings equal capacity across all allowed operations. No further defect claimed. |

This exercise checked reasoning and continuity in one conversation. It did
not exercise an installed role, an actual booking service, a client launch
or automatic supervision. See [manual checks](../README.md#verify-behavior-manually)
for a separate end-to-end exercise.

**Open evaluation.** Give Challenger and a well-briefed Researcher the same
proposal and revision independently. Check whether each distinguishes the
real contract from the stronger claim, retracts an objection when warranted,
detects the alternate failure introduced by a retry and avoids inventing
defects. Compare the useful findings and redirection needed, not the number
of objections. This is a proposed comparison, not a measured advantage.
