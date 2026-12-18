# Codex profiles and Linux Desktop actions

The role replaces the base instructions in new profile chats.
For Teacher, add `--builtin teacher` to each install, preview and status
command. Launch with `$teacher`, **Run: Teacher** when configured, or
`codex --profile teacher` for a personal CLI profile.

Both bundled roles default to a `workspace-write` sandbox for requested artifacts.
Use `--sandbox read-only` for a read-only role. Keep model, reasoning effort,
approval policy and other preferences inherited. Preserve personal read-only
settings with `--sandbox read-only`. If a named permissions profile is active,
report the incompatibility. Do not disable it to make the launcher work.
The profile keeps the session's existing tools and agents. It does not
register Architect as a subagent or enable Plan Mode. Some Codex versions
require explicit delegation instructions from the user, AGENTS.md or a skill.
When testing delegation, ask directly for subagents. A role prompt alone
cannot override the client's policy.

## Choose where files go

Distinguish **role storage**, **skill discovery** and **Desktop actions**.
The installer skill's own location does not determine any of these. Use the
user's requested scope. For “here” use the current Desktop project root. If the
choice between project and personal is genuinely unclear, ask a single question
explaining the difference. Do not assume a parent Git checkout is the project.

| Request | Installer arguments | Result |
| --- | --- | --- |
| This project | `--scope project --project "$project"` | Portable files under `.codex/roles/`, launch skill in `.agents/skills/`, local action. Files can be shared through Git. |
| Personal, available across projects | `--scope user --no-action` | Native CLI profile, launcher and prompt under `$CODEX_HOME` (default `~/.codex`), launch skill under `~/.agents/skills/`. No project edits. |
| Personal plus a button here | `--scope user --project "$project"` | Same personal files, add an action only here. Repeat for named projects. |
| All registered projects | `--scope user --all-projects` | Shared personal environment for eligible local projects. Use only when requested. See below. |
| Specific location | `--scope custom --root "$base"` plus `--project "$project"` or `--no-action` | Profile, prompt and launcher under that base. Skill under `$base/skills/`. Add `--skills-dir DIR` for a specific skill parent. |

For a custom path outside skill discovery, explain that the skill is stored
there but won't appear automatically. Choose a discoverable parent with the
user if needed. A project or custom profile is read by its launcher. Only the
user profile supports `codex --profile NAME` directly. Never change CODEX_HOME
just to point at a role, or modify config.toml, AGENTS.md or other defaults.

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
5. For Desktop verification in Codex, from an intended registered project root,
   run the printed launch command
   with **`--check` appended** to validate project assignment and configuration
   without creating a thread. Report installed paths, conflicts, skipped roots,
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

To launch later in Codex, invoke `$architect` (or the new skill name) or use the
project's **Run: Architect** action. If discovery lags, refresh Codex and check
the selected environment. The launcher creates a named thread, persists a
profile marker, closes its server, then opens the printed link. Reuse that
link if opening fails to avoid duplicate chats.

The launcher itself never sends a message. “Open an Architect chat” leaves
the first turn to the user. “Open an Architect chat and have it review the
agreed design” explicitly authorizes the generated Architect skill to send
that task to the new chat via `send_message_to_thread` when available.
For multiple chats, specify the task for each. Desktop actions, Teacher and
custom prompt roles still start without a message. Existing launch skills
are snapshots: review the generated SKILL.md diff before updating them.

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
