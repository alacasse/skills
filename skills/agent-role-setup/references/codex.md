# Codex profiles and Linux Desktop actions

Architect is the default. For other roles, add `--builtin challenger`,
`--builtin experimenter`, `--builtin researcher` or `--builtin teacher` to
each preview, install and status command. On Linux Desktop, guide the user
through Run with the selected title. For example, Experimenter uses
**Run: Experimenter** or `$experimenter`. With a personal CLI profile,
use `codex --profile challenger`, `codex --profile experimenter`,
`codex --profile researcher` or `codex --profile teacher`.

New Linux Desktop launchers for all five built-ins, including renamed
variants, keep the model's native base and independent developer instructions.
They send the full role and any extras as one retained developer message
(`thread/inject_items` with `alwaysInThread`). The message stays with the
parent on resume. Subagents can see references in shared history, so state
the task, limits and reporting instructions in every assignment.
An active `model_instructions_file` conflicts with this launch. If the server
rejects retention, stop and report the failure. A thread may already exist.
Never relaunch automatically. A successful `--check` tests no injection.

Personal CLI profiles, including `codex --profile architect`, still use the
role as the base. On Desktop, `--prompt FILE` also uses the role as the base,
even under a built-in name. Existing chats and installed snapshots keep
their original delivery. To try the new behavior, install the built-in under
a distinct name and title and open a fresh chat.

Bundled roles default to a `workspace-write` sandbox. Challenger's read-only
scope, Experimenter's protocol-only default and Researcher's read-only
default are prompt instructions. Opening Experimenter grants no permission
to execute a trial. The user must authorize it and its effects directly
in that conversation.
Use `--sandbox read-only` for a read-only role. Keep model, approval policy
and other preferences inherited. Reasoning effort also inherits unless
requested for one Linux Desktop launch. Append e.g. `--effort=high` to the
launch command, not the installer. The launcher checks the effort returned
by the server at creation. Older launchers preserved during repair may lack
this flag. Use a fresh name for a new installation. Preserve personal read-only
settings with `--sandbox read-only`. If a named permissions profile is active,
report the incompatibility. Do not disable it to make the launcher work.
The profile keeps the session's existing tools and agents. It does not
register the role as a subagent or enable Plan Mode. Some Codex versions
require explicit delegation instructions from the user, AGENTS.md or a skill.
When testing delegation, ask directly for subagents. The shared delegation
instructions cannot override client policy. An older recognized prompt
keeps its original rules even when adding a new action succeeds.

## Choose where files go

For a Linux Desktop install, explain that the role opens a separate chat
through a project action. If the scope is unclear, ask one question such as
“Do you want Teacher in this project or across your current local projects?”
For “here” use the exact Desktop project root, which may be inside a larger
Git checkout. Explain when a project install creates files that can be
committed. Honor personal-only, CLI-only and preview requests.

Check for an existing profile, launch skill and project action separately.
Installing the setup skill globally only makes the installer discoverable.
A personal role alone does not put an action in any project.

| Request | Installer arguments | Result |
| --- | --- | --- |
| This project | `--scope project --project "$project"` | Portable files under `.codex/roles/`, launch skill in `.agents/skills/`, local action. Files can be shared through Git. |
| Personal profile and launch skill only | `--scope user --no-action` | Native CLI profile, launcher and prompt under `$CODEX_HOME` (default `~/.codex`), launch skill under `~/.agents/skills/`. No project edits. |
| Personal plus a button here | `--scope user --project "$project"` | Same personal files, add an action only here. Repeat for named projects. |
| All registered projects | `--scope user --all-projects` | Shared personal environment for eligible local projects. Use only when requested. See below. |
| Specific location | `--scope custom --root "$base"` plus `--project "$project"` or `--no-action` | Profile, prompt and launcher under that base. Skill under `$base/skills/`. Add `--skills-dir DIR` for a specific skill parent. |

For a custom path outside skill discovery, explain that the skill is stored
there but won't appear automatically. Choose a discoverable parent with the
user if needed. A project or custom profile is read by its launcher. Only the
user profile supports `codex --profile NAME` directly. Never change CODEX_HOME
just to point at a role, or modify config.toml, AGENTS.md or other defaults.

## What to tell the user

After setup or when asked how to start, give the steps directly in chat.
For example, for a configured Teacher action in a Linux Desktop project:

> Ouvre une conversation existante du projet, appuie sur **Ctrl+Shift+P**, tape
> **Teacher** dans le champ de recherche et choisis **Run: Teacher**.
> Codex charge les instructions de Teacher à l’ouverture d’une nouvelle
> conversation. Écris-y ce que tu veux apprendre. La conversation actuelle
> reste intacte.

Use the actual action title, including spaces, for each role. Distinguish
configured actions from what you saw in the UI. For a profile without an
action, say so and give the available launch method. For partial installs,
name the affected projects and what still needs attention.

## When a role is missing in a project

- Check the Run menu and **Ctrl+Shift+P → Actions** in an existing local
  Codex chat. Check the project root and the selected environment against
  the file containing the action. If the file was added while the chat was
  open, switch away and reopen the chat to let Desktop reload the list.
- If the action is configured but still missing, give the user a way to
  start the role immediately. With the launch skill installed, ask Codex
  in that project to “Open a new Teacher chat with `$teacher`”. Alternatively,
  the user can run the verified launch command printed by the installer from
  the project root in Desktop's terminal. Omit `--check` only for a requested
  launch.
  Reuse any printed chat link. A successful direct launch verifies the
  launcher independently of the menu. Avoid reinstalling a matching role
  solely because search omitted the action.
- For an existing personal role, reuse the original role, title, sandbox,
  engine and prompt options. To enable it only here, preview e.g.
  `python3 -EsB "$skill/scripts/install.py" --builtin teacher --scope user --project "$project"`.
  For an existing project role, keep `--scope project`. Preserve custom
  locations. Follow the checks below for conflicts or existing environments.
- Adding an action preserves recognized snapshots, including manual-only
  shortcuts, older Architect handoffs and shortcuts using `agent-role-launch`.
  Report any retained prompt, launcher or shortcut and its original rules.
  Give the walkthrough even when the older shortcut lacks it. Treat an
  upgrade as a separate request. Route managed links to their installer.
  Preserve local edits and report mismatches.
- For each built-in, reuse the original source and ordered extras. Setup
  checks the shortcut and preserves recognized older prompt and launcher
  pairs. An older role that replaced the model base needs its original
  launcher. Setup can recreate a missing launcher for a recognized
  retained-message prompt. A profile or shortcut alone cannot establish
  the original delivery method. For an ambiguous or incompatible pair,
  preview, `--apply` and `--status` report a conflict before writing. Restore
  the matching files from a trusted backup or choose a new name and title.
- New shortcuts record the original `--builtin` selector or `--prompt FILE`
  without the custom file path. Setup rejects a different source even when
  the prompt text matches. Older shortcuts remain unchanged. If the launcher
  is missing and the shortcut does not identify the source, identical text
  cannot distinguish a custom role from a built-in. Confirm the original
  options before repair. If unknown, restore a backup or use a distinct name.
- For a new project after a bulk install, offer to add just that project.
  A new local action is independent of the shared environment. Rerun bulk
  setup only for a request covering all eligible projects.

## Install and verify

1. Check Python 3.11+, Git, and Linux Desktop. The tested engine is
   `/usr/lib/chatgpt/resources/codex` 0.177.1 with Desktop 26.1209.22210.
   For a different installation use `--engine /absolute/path` to its verified
   compatible Desktop executable. Check `xdg-open` and the `codex://` handler.
   The project and injection APIs are experimental. If Desktop is unavailable,
   explain the limitation. Offer the personal CLI profile without project
   actions when appropriate. Do not claim a functioning Desktop launch.
2. Run the bundled script from this skill's folder using its absolute path.
   Set `skill` to that folder and `project` to the exact selected root.
   Preview by default. Examples follow.

   ```sh
   python3 -EsB "$skill/scripts/install.py" --scope project --project "$project"
   python3 -EsB "$skill/scripts/install.py" --scope user --no-action \
     --name api-review --title "API Review" --prompt "$instructions" --sandbox read-only
   ```

3. Inspect the paths and the preview. Follow the local ownership rules for
   managed files before writing. If the active Codex home provides
   `bin/codex-owner`, inspect affected home targets with it and route managed
   changes to their owner. Preserve conflicts and foreign links. Never overwrite
   a different prompt, skill, launcher or action. Offer a distinct slug and title.
   For an existing environment, review its setup, actions and Git status. Use
   `--environment NAME.toml` to select a local file and `--extend` to append an
   authorized action. Explain any tracked edits, machine-specific paths or shared
   effects first. Leave inherited environments alone.
4. For an authorized installation, rerun the same arguments with `--apply`,
   then replace that flag with `--status`. For preview-only requests stop
   before applying. New personal/custom environment files receive a local Git
   exclusion where needed. Project files are left visible for review. Nothing
   is staged. Repeating identical inputs reuses matching files.
5. For verification in local Linux Codex Desktop, first read the Linux
   Desktop procedure through **Launcher permissions** in the installed
   `agent-role-launch` skill's `references/codex.md`. Use the generated
   shortcut's `CODEX_THREAD_ID`-guarded command from the exact project root
   with **`--check` appended**. This verifies the project and configuration
   without creating a thread.

   If that section is missing, verify the destination, command, resolved
   paths, launcher and engine against trusted sources. Stop on any doubt.
   Only if the sandbox blocks Codex home writes and approvals are allowed,
   set `sandbox_permissions="require_escalated"` on the first `--check` tool
   call with a `justification` for that specific role and project check.
   Omit `prefix_rule` to keep approval specific to this call.
   If required approval is forbidden, unavailable or denied, stop. Offer
   the verified manual check only where permitted. Never launch as a test.

   Report installed paths, conflicts, skipped roots,
   unverified prerequisites and the exact launch choices. A successful check
   does not test UI opening or the first resumed turn. For zero matches, have
   the user open that exact folder as a local project in Desktop and recheck.
   For multiple matches, use the printed list to identify the requested
   project. Ask if unclear. Append `--project-id "$id"` to both the check
   and launch commands. The ID must match an exact root in the local server.
   Bulk actions still skip shared roots.

Never run a Codex launcher or its check from another client. When configuring
Codex there, leave Desktop verification to the user in Codex. Generated launch
skills in shared discovery directories require a Codex thread ID. If absent,
use the Desktop action or manual command in a trusted terminal. This guard
helps prevent mistakes. Environment variables do not authenticate a caller.
Review older launch skills for this guard before sharing a workspace.

A user explicitly requesting a new chat can also invoke the launch skill
(e.g. `$architect`) in Codex. The launcher creates a named thread, persists the
retained role or a profile marker, closes its server, then opens the printed
link. Reuse that
link if opening fails to avoid duplicate chats.

The launcher itself never starts a user turn. New shortcuts supply the guarded
command to the separately installed `agent-role-launch` skill for all roles.
Ask for an empty chat or explicitly request a first task. Buttons and new
shortcuts without the launch skill leave the first message to the user.
Existing shortcuts are snapshots. Compare the generated SKILL.md before
updating, preserving the scope, launcher command and any local changes.
Cloud and CLI launches use their own procedures in `agent-role-launch`.

## All projects only

Preview with `--scope user --all-projects` before applying. Discovery uses the
active Desktop app-server and may initialize its local state. Check the list.
This adds the role to `$CODEX_HOME/role-setup/environment.toml`, affecting every
project already linked to that file, including stale links. It links eligible
roots, preserves existing environments and records ownership in
`role-setup/projects.json`. Check individual outcomes even on success.
Rerun for new projects. To clean up stale links only when requested, preview
`--scope user --all-projects --prune`, then add `--apply` for the authorized
cleanup. This keeps installed roles and active project links.
