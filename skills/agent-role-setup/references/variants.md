# Tune any role for a client or model

Keep one base file per role. Use extra UTF-8 Markdown files for specific
guidance you want to test. For example, if a model often confuses industry
practice with requirements, try “For each requirement, cite the normative
section and identify the version. Label deployment examples separately.”
Compare results before keeping the change. No model-specific preference is
assumed by default.

## Build a snapshot

1. Choose `--builtin architect`, `--builtin challenger`, `--builtin experimenter`,
   `--builtin researcher` or `--builtin teacher`.
   Each supplies a default name. The installer combines `assets/<role>.md`,
   `assets/delegation.md` and, outside Codex, `assets/clients/<target>.md`
   in that order. Renaming a variant changes none of these instructions.
2. Alternatively, `--prompt FILE` uses your own complete role verbatim.
   A raw built-in file used this way also omits the shared rules and client
   guidance. To opt in, append `--extra-prompt "$skill/assets/delegation.md"`
   and any desired client file explicitly. The rules alone do not give a
   custom role Architect's authority to coordinate other sessions.
3. Each `--extra-prompt FILE` adds one file in argument order. The installer
   inserts two LF bytes between parts and performs no template expansion.
   Antigravity wraps the result in native frontmatter. Review the combined
   instructions for conflicts. For a substantially different prompt, use
   a complete `--prompt` instead of adding contradictory rules.

Use a distinct slug and title for each variant. The installer lists the
sources during preview. It never searches nearby directories for extra
instructions. To apply or check, repeat exactly the same command with
`--apply` or `--status`. Changed sources normally cause a conflict at an
existing destination. Codex can reuse recognized older snapshots when
adding an action. Check which prompt was preserved. Use a new slug and
title to compare the updated instructions without replacing the original.

For example, set `skill` to the absolute setup skill directory and `tuning` to
a trusted folder with the Markdown files you prepared. These are independent
preview examples.

```sh
python3 -EsB "$skill/scripts/install.py" --target codex --scope user --no-action \
  --builtin architect --name architect-a --extra-prompt "$tuning/model-a.md"

python3 -EsB "$skill/scripts/install.py" --target antigravity --scope project --project "$PWD" \
  --builtin architect --name architect-b --extra-prompt "$tuning/model-b.md"

python3 -EsB "$skill/scripts/install.py" --target gemini-cli --scope project --project "$PWD" \
  --builtin architect --name architect-c --extra-prompt "$tuning/model-c.md"

python3 -EsB "$skill/scripts/install.py" --target claude-code --scope user \
  --name api-review-d --prompt "$tuning/api-review.md" \
  --extra-prompt "$skill/assets/delegation.md" \
  --extra-prompt "$tuning/claude-code.md" --extra-prompt "$tuning/model-d.md"
```

## Select the matching model separately

The slug identifies a prompt snapshot. Selecting or switching the model
does not change the snapshot. Use the client's model picker or, for CLI
sessions, supply the supported model ID at launch. Confirm access and cost
with the user before changing models. Keep the normal inherited selection
if the user did not request a specific model.

After applying the matching example above, set `model` to a supported ID
for that client and choose one command.

```sh
codex --profile architect-a --model "$model"
agy --agent architect-b --model "$model"
GEMINI_SYSTEM_MD="$PWD/.gemini/roles/architect-c.md" gemini --model "$model"
claude --system-prompt-file "$HOME/.claude/roles/api-review-d.md" --model "$model"
```

For a useful comparison, hold the task and workspace fixed. Compare the
base role and the variant on the same model in separate fresh sessions.
Record the actual model, tool availability, source quality, delegations
and file changes. A fallback or an account restriction can affect results.
