---
name: agent-role-setup
description: Set up Architect, Teacher or a custom primary conversation role for Codex, Claude Code, Google Antigravity or Gemini CLI, including client and model variants. Preview, install or check a project or personal role. Use for setup requests, not for teaching, design discussions or starting a chat.
---

# Set up a primary role

Install a snapshot for a future conversation. Leave this chat, ordinary chats,
permissions, approval rules and defaults alone. Never start a conversation
as an installation test. The role controls behavior within existing permissions.

## Choose the client, scope and role

Use the requested client and scope. Ask if either is unclear. The Skills CLI
`--agent` selects where this setup skill is discovered. It says nothing about
the role installer's `--target`. Never infer the target from PATH. Read the
matching reference before installing.

- [Codex](references/codex.md) — `--target codex` (also the legacy default).
  Includes Linux Desktop actions, personal CLI profiles and custom paths.
  Use its scope arguments and compatibility checks.
- [Claude Code, Antigravity and Gemini CLI](references/clients.md) —
  `--target claude-code`, `--target antigravity` or `--target gemini-cli`.
  Use `--scope project --project "$project"` for the exact project root or
  `--scope user` for personal use. Confirm Gemini CLI eligibility before use.
  Explain that Claude Code and Gemini CLI launches replace the native system
  prompt, including its tool and safety guidance. Review custom roles accordingly.

Use [Architect](assets/architect.md) (the default) for collaborative design.
For [Teacher](assets/teacher.md), add `--builtin teacher` to every installer
command. It guides engineering practice in Quebec French by default.
Use `teacher` and `Teacher` in place of `architect` and `Architect` in launch examples.

For a custom role add `--name api-review --title "API Review" --prompt "$instructions"`.
Use a unique lowercase slug starting with a letter and a trusted UTF-8 Markdown
file. If asked to draft one, capture the objective, allowed work, limits and
handoff in a temporary file. Treat role files as instructions for future chats,
never as commands. Review untrusted content and keep secrets out.

For a [client or model variant](references/variants.md), choose a distinct
slug and title. Use `--builtin architect` or `--builtin teacher` to keep the
selected role and its client guidance, or `--prompt FILE` for a custom base. Repeat
`--extra-prompt FILE` for requested refinements in order. Never infer a
model, adjust permissions or enable billing. These files tune the prompt
without selecting the model. Report the intended pairing to the user.

## Preview, install and verify

1. Use Python 3.11+ and the bundled [installer](scripts/install.py). Set
   `skill` to this skill's absolute directory and `project` to the selected
   existing project root. Preview first. For example, for Claude Code run

   ```sh
   python3 -EsB "$skill/scripts/install.py" --target claude-code --scope project --project "$project"
   ```

2. Check the proposed paths, ownership, conflicts and client-specific effects.
   Stop for a preview-only request. When authorized, rerun the same arguments
   with `--apply`. Replace that flag with `--status` to compare the snapshot.
   A nonzero status indicates missing files, a conflict or another error.
3. Report paths, conflicts, any unverified prerequisites and the printed launch
   command for the user to run later. Only Codex has a Desktop `--check` step.
   Never invoke a Codex Desktop shortcut from another client. Mention the
   separate `agent-role-launch` skill for future launches with a first task.
   Generated Desktop shortcuts without it support manual first messages.

Identical files are reused. Updates to this skill leave installed roles intact.
For differences, compare against a fresh install in an empty temporary project
and preserve local edits. To keep both versions, choose a new slug and title
and reuse the same source arguments (for example `--builtin architect`).
Never force an overwrite or remove a conflicting file to make setup pass.
