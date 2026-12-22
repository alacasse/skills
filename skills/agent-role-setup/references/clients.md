# Claude Code, Antigravity and Gemini CLI

Use Python 3.11+ for installation. No client or Git installation is needed
to create the files. The following POSIX shell examples assume the
current directory is the project root. Set `skill` to the installed setup
skill directory. Other targets here are `antigravity` and `gemini-cli`.
For a different role, add `--builtin challenger`, `--builtin experimenter`,
`--builtin researcher` or `--builtin teacher` to all three installer commands.
Replace `architect` and `Architect` in the launch examples with the chosen
slug and title, including in the manual Claude Code command. For example,
Challenger uses `challenger.md` and
`--name=Challenger` in Claude Code and `agy --agent challenger` in Antigravity.
Respect each role's limits even when client guidance describes additional
tools. Challenger stays read-only. Experimenter defaults to a protocol
until the user authorizes a specific isolated trial and its effects in
that conversation. If the origin of an initial CLI task is unclear, keep
the protocol-only default until the user confirms directly in that session.
Both may use subagents within their limits. Only Experimenter itself may
execute a permitted trial. Its subagents can review the protocol or analyze
the evidence read-only.

```sh
target=claude-code
python3 -EsB "$skill/scripts/install.py" --target "$target" --scope project --project "$PWD"
# After reviewing the preview and authorizing installation
python3 -EsB "$skill/scripts/install.py" --target "$target" --scope project --project "$PWD" --apply
python3 -EsB "$skill/scripts/install.py" --target "$target" --scope project --project "$PWD" --status
```

For personal use replace `--scope project --project "$PWD"` with `--scope user`
in all three commands. No project files are touched. Repeat the same role
and variant arguments each time. Keep the original instructions for later
comparisons. The installer copies their
bytes, including CRLF and Markdown dividers. Antigravity adds a header.
Client parsers may normalize text when loading it.

## Claude Code

The role lives in `.claude/roles/<name>.md` or `~/.claude/roles/<name>.md`.
These are installer conventions. Claude reads the file only when given its
path. Launch a **new** interactive session in the intended project. Choose
one command according to scope.

```sh
claude --system-prompt-file "$PWD/.claude/roles/architect.md" --name=Architect
claude --system-prompt-file "$HOME/.claude/roles/architect.md" --name=Architect
```

**Without Python**, combine the role, shared delegation rules and client
guidance in a new temporary snapshot. With the project setup skill installed,
run the following in a POSIX shell. For a complete custom prompt, pass the
file directly instead.

```sh
skill="$PWD/.claude/skills/agent-role-setup"
role=$(mktemp) &&
  {
    cat "$skill/assets/architect.md" &&
    printf '\n\n' &&
    cat "$skill/assets/delegation.md" &&
    printf '\n\n' &&
    cat "$skill/assets/clients/claude-code.md"
  } > "$role" &&
  claude --system-prompt-file "$role" --name=Architect
```

[Replacement](https://code.claude.com/docs/en/cli-reference#system-prompt-flags)
removes the default coding instructions and their guidance on tools and safety.
The bundled role supplies its own boundaries and a short Claude Code tool guide.
Review custom prompts for both. If you specifically want Claude's normal coding
instructions too, use `--append-system-prompt-file` instead. A resumed session
can retain its previous prompt. Start fresh to compare variants.

Claude Code still controls [permissions](https://code.claude.com/docs/en/permissions)
and [available tools](https://code.claude.com/docs/en/tools-reference). The
launcher sets no tool list, model, permission mode or approval exception.
The role can call `Agent` for independent research, use available web tools
and request `Edit` or `Write` for authorized documents. Tool availability
depends on provider, account, settings and active mode. A policy denying
`Agent` blocks delegation. Plan mode can prevent requested edits. Report
those constraints without trying to bypass them.

[Named agents](https://code.claude.com/docs/en/sub-agents) under `.claude/agents/`
can also run as the primary session via `--agent`, but they become candidates
for delegation. This installation registers no such agent. The primary role
can still delegate to other agents. The title names the session.

## Antigravity

Project agents go in `.agents/agents/<name>.md`. Personal agents go in
`~/.gemini/config/agents/<name>.md`. The Markdown body supplies the system
prompt. The [frontmatter](https://antigravity.google/docs/subagents/)
allows primary selection (`mainAgent: true`). The title goes in the description.
`subagent: false` keeps other agents from delegating to the installed role.
As the primary agent, the role can still
request other agents through `invoke_subagent` when available. The installer
leaves model, command policy and tool list unset. Google's [plugin guide](https://antigravity.google/docs/build-plugins/#subagents)
lists all tools as the default while the custom agent table shows an empty
list. Verify delegation, web access and document editing in the installed
client. Avoid guessing a restrictive allowlist.

- In the [App](https://antigravity.google/blog/introducing-custom-agents/),
  select the agent in the dropdown for a fresh chat.
- In the [CLI](https://antigravity.google/docs/cli/reference/), run
  `agy agents` in the intended workspace to check discovery. Start with
  `agy --agent architect`. The `/agents` panel also lists agents.
- IDE and extensions share some customization features. Primary selection
  there is unverified. Use the App or CLI for this workflow.

**Check for shadowing.** The installer checks standard single-file and
`<name>/agent.md` layouts, including personal definitions during project
setup, repository ancestors and alternate workspace folder names. It also
detects simple matching `name:` lines under other filenames. It rejects
conflicts, even when a project could override a personal agent. User setup
cannot audit every workspace. A project can still override a personal agent.

Review [discovery precedence](https://antigravity.google/docs/customization-discovery/)
in the intended workspace. Repository-specific personal folders can take
priority over workspace definitions, which outrank personal ones. Check
manifests, plugins, additional roots and complex YAML manually. The installer
does not resolve those sources. A passing status confirms the snapshot only.

Antigravity also discovers [skills](https://antigravity.google/docs/skills/)
under `.agents/skills/`. A Codex launch skill there is separate from the
native agent. Never run that Desktop command in Antigravity, even for a check. Use
`agent-role-launch` with the native Antigravity agent instead. Before sharing,
review any older Codex launch skill lacking the Codex thread guard. Preserve
local changes and compare with a newly generated skill in a temporary project.

## Gemini CLI

Only for users who already have eligible access. Google [moved individual
free, Pro and Ultra accounts](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)
to Antigravity on June 18, 2026. [Existing Code Assist subscriptions](https://docs.cloud.google.com/gemini/docs/codeassist/sunset)
and paid API-key access have different eligibility during the
[transition](https://geminicli.com/). Verify the account first. Do not
switch credentials or enable billing during setup.

Use `--target gemini-cli` for an optional snapshot with Gemini-specific tool
and subagent discovery instructions. The installer uses `.gemini/roles/` or
`~/.gemini/roles/` for storage only. Start a fresh session with one of

```sh
GEMINI_SYSTEM_MD="$PWD/.gemini/roles/architect.md" gemini
GEMINI_SYSTEM_MD="$HOME/.gemini/roles/architect.md" gemini
```

For manual use, point the variable at any reviewed plain Markdown file with
an absolute path. This [replaces the built-in prompt](https://geminicli.com/docs/cli/system-prompt/).
Gemini expands `${SubAgents}`, `${AvailableTools}` and `${AgentSkills}` at
runtime in the bundled variant. [Subagents](https://geminicli.com/docs/core/subagents/)
and tools still depend on session configuration. Verify access in the client.
The command sets the variable only for the launched process. Leave shell
profiles, environment files, credentials and persistent settings alone.
