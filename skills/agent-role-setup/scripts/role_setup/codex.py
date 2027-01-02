"""Codex profiles, launch skills and Linux Desktop actions."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import tomllib
from pathlib import Path

from .files import checked, pending_files, read_prompt, role_prompt, write_new
from .launch import ENGINE, check_permissions
from .project_actions import existing_environment, sync
from .project_exclude import TARGET, inspect_git

SHARED = Path("role-setup/environment.toml")
# Immutable fingerprints of previously generated files, never installation sources.
PREVIOUS_LAUNCHERS = {
    "37c64f53f1659c083c8abe523b1c2dfc4e01e8e8130ebbb99d99e0e3220427de": "profile marker",
    "70b52234b3e04f41a5b40b300126a8e3ffb0ea33c93f82942225b3c2e1b3b338": "pre-catalog",
    "e6855b988300a4268789021aab6299a8429de11f2f05605ccbe3f7e098da8885": "title required",
}
# From 1414cd1 through f5acba2, only built-in Architect retained the role.
ARCHITECT_RETAINED = "1dbb6376c01c7f89198b8a4b0129705236557ab4e4b8089f9b1bbf181ca7386d"
SPECIALIST_OR_CUSTOM_BASE = "64e3dedf272c732e3323fd49fdbaf7983f6d595885751a0b81d47e325e0f6a99"
# Prompt sizes and digests by Desktop delivery. Match requested extras separately.
PREVIOUS_RETAINED_PROMPTS = {
    "architect": (
        (16772, "44df967f200cf1f720fb20dd0f2e50a714f0fd4f172549f64491b90c9b4307e8"),
        (15259, "752aaf1e818f15b70f31c35ab3dcac27a3335bb2586fdf18455295d84d69dfab"),
        (14598, "6a4eca199fe6faa9f5cb4f4557558406b156cbe4b6211aeaf236720a151f9eb6"),
        (14028, "4f987a30c9ad0676a7586a1fc82725e70762d5bac0b4841232365b79d0c1753a"),
        (12458, "1dbf651dd0aea1f18fed75e747a99f02c56a42bfa5c4cd4e8918a2014cae7359"),
    ),
    "experimenter": (
        (6451, "157b77a586b994a34c41efbf271b615d8ccfffe081895dd117205c49d8c46223"),
    ),
    "researcher": (
        (6088, "0e7e0e00724139617260cf82c5e926839cc36885e9876751b9848604f18b18a4"),
    ),
}
# These snapshots and LEGACY_PROMPTS replaced the model base.
PREVIOUS_PROMPTS = {
    "architect": (
        (16287, "2557d42c7966fea26507d289133237579c1226402b5e772d833e4479b7ff43af"),
        (13001, "1e5ca4cca3383789dd8ff8c60267c7856e7ce869238d20ad9462ff9c3f739aa3"),
        (11307, "4aa038437e283de5f8950b773d81ab449910f3c8c0580aa3eeccf0f01f2a942b"),
        (9936, "b04d708421e2d4525f8091b12491368eac2fc97489d1a15c081f89a89231936a"),
    ),
    "challenger": (
        (5069, "80c83e54da46e4b88d523c166c937e480b5f9fb44ea2680f78021c8a54d8303d"),
        (3236, "b0c5205183bada7098f363644bba347b3ee4fb564bcad79b869402b70f454c85"),
    ),
    "researcher": (
        (5570, "f53eb19fcd5e27649d144f660def6820c080b15de47d36617826ef4cd9ab592a"),
        (3712, "11125003f1f079877730e53d5874a50321ddf89db47e8dbd3c0ffbb0a557ec33"),
    ),
    "teacher": (
        (12425, "cf48d0b003af0031b2194fe46207c0e4b309f3dafe53cdc1466e9a4bcd4db757"),
        (10651, "d3950a5d04348db7555438f6731c9306a0d9892443df08d1f081edeb847c0e56"),
    ),
    "experimenter": (
        (5885, "b7e2f683f4089a8e435574f319eb59e487606a2ae8d06ba403651fb8f9a644ad"),
    ),
}
# These older prompts were accepted only with a previous shortcut.
LEGACY_PROMPTS = {
    "teacher": (8726, "ac286a506a1b653fe5c50ef48bf330530fd4cff24f3ad59f7c6b288ad6ba7041"),
    "architect": (7608, "cddf106f6e0c59166bf99cc22d1f4788c799bdffd1d4fbc33ba70f030bd86a81"),
}
# Everything after the guarded block, including the final newline.
MANUAL_SHA256 = "18641832a4c98289aff19e75f4c24d134cafbe8304f3895eb2c75677d7f57622"
HANDOFF_SHA256 = "c4bbd9e54d1d8fe94cddb3955e62dc87405e7a3db46368cac7281bd2fb074f33"


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", type=Path, help="Storage base for custom scope")
    parser.add_argument("--skills-dir", type=Path, help="Parent of the generated skill")
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument("--project", type=Path, help="Exact Desktop project root")
    destination.add_argument(
        "--no-action", action="store_true", help="Skip project registration"
    )
    destination.add_argument(
        "--all-projects", action="store_true", help="Distribute shared user actions"
    )
    parser.add_argument(
        "--extend",
        action="store_true",
        help="Append to a selected existing environment",
    )
    parser.add_argument("--environment", help="Local environment TOML filename")
    parser.add_argument(
        "--sandbox", choices=("workspace-write", "read-only"), default="workspace-write"
    )
    parser.add_argument(
        "--engine", default=ENGINE, help="Absolute path to Linux Desktop's Codex binary"
    )
    parser.add_argument(
        "--prune", action="store_true", help="Clean up stale bulk links only"
    )


def validate(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if args.scope == "project" and args.skills_dir:
        parser.error("Use custom scope for an external skill directory")
    if args.scope == "project" and not args.project:
        parser.error("Project scope requires --project")
    if (args.scope == "custom") != bool(args.root):
        parser.error("Use --root with custom scope only")
    if args.all_projects and args.scope != "user":
        parser.error("--all-projects requires user scope")
    if args.prune and (not args.all_projects or args.status):
        parser.error("--prune requires --all-projects without --status")
    if (args.extend or args.environment) and not args.project:
        parser.error("--extend and --environment require a specific --project")
    if args.environment and (
        Path(args.environment).name != args.environment
        or not args.environment.endswith(".toml")
    ):
        parser.error("--environment must be a local .toml filename")
    if not Path(args.engine).is_absolute() or not args.engine.isprintable():
        parser.error("Use an absolute engine path")


def launcher_script(builtin: str | None) -> bytes:
    # Bind the delivery method to the selected source, never the editable
    # title, slug or prompt. Desktop actions also run this file directly.
    script = Path(__file__).with_name("launch.py").read_bytes()
    if builtin is None:
        return script
    flag = b"RETAIN_ROLE = False\n"
    if script.count(flag) != 1:
        raise ValueError("Cannot configure the built-in Desktop launcher")
    return script.replace(flag, b"RETAIN_ROLE = True\n")


# d0e0777 delivered every built-in as a retained message and custom roles as base.
PRE_EFFORT_RETAINED = "343e166ae5759cb75541ecf6cd13a68bd921e4a84d740ec02e40b31fb8be23c7"
PRE_EFFORT_CUSTOM = "4bfd2baf9fab93c777ae3c660842fc70df4adebb08d85d8bc99292e4e5f16c8c"


def compatible_launcher(path: Path, builtin: str | None, delivery: str) -> bytes:
    """Preserve an exact older launcher only for its original delivery method."""
    if path.exists():
        installed = path.read_bytes()
        digest = hashlib.sha256(installed).hexdigest()
        if (digest == PRE_EFFORT_RETAINED and builtin and delivery == "retained") or (
            digest == PRE_EFFORT_CUSTOM and builtin is None and delivery == "base"
        ):
            print("preserve previous launcher", "pre-effort", path)
            return installed
        version = PREVIOUS_LAUNCHERS.get(digest)
        if digest == SPECIALIST_OR_CUSTOM_BASE and builtin != "architect":
            version = "specialist or custom base"
        if version:
            if builtin and delivery != "base":
                raise ValueError(
                    f"{builtin.title()} requires a recognized base prompt to reuse a "
                    f"previous launcher: {path}. Restore the pair or select a new --name."
                )
            print("preserve previous launcher", version, path)
            return installed
        if (
            digest == ARCHITECT_RETAINED
            and builtin == "architect"
            and delivery == "retained"
        ):
            print("preserve previous launcher", "retained Architect", path)
            return installed
    if builtin and delivery == "base":
        raise ValueError(
            f"{builtin.title()} base prompt requires its previous launcher: {path}. "
            "Restore the matching pair or select a new --name."
        )
    # pending_files rejects any other installed bytes before writing.
    return launcher_script(builtin)


def role_files(args, base: Path, skills: Path) -> tuple[dict[Path, bytes], str]:
    slug = args.name
    prompt = role_prompt(args)
    launcher = checked(base / "bin" / f"codex-{slug}")
    if args.scope == "project":
        command_path = shlex.quote(str(launcher.relative_to(args.project)))
    elif args.scope == "user":
        command_path = '"${CODEX_HOME:-$HOME/.codex}/bin/codex-' + slug + '"'
    else:
        command_path = shlex.quote(str(launcher))
    command = f"python3 -I {command_path} " + shlex.quote("--title=" + args.title)
    if args.engine != ENGINE:
        command += " " + shlex.quote("--engine=" + args.engine)
    profile = f'model_instructions_file = "prompts/{slug}.md"\nsandbox_mode = "{args.sandbox}"\n'
    location = (
        "Use the project root three levels above this skill directory."
        if args.scope == "project"
        else "Use the project the user wants to open."
    )
    skill_path = checked(skills / slug / "SKILL.md")
    prompt_path = checked(base / "prompts" / f"{slug}.md")
    profile_path = checked(base / f"{slug}.config.toml")
    unmarked = launch_skill(args, command, location)
    # The launcher may go missing and custom text can match a built-in exactly.
    source = f"--builtin {args.builtin}" if args.builtin else "--prompt FILE"
    repair = f"\nFor setup or repair, reuse `{source}` and the original options.\n"
    skill = unmarked + repair.encode()
    previous_delivery = None
    if skill_path.exists():
        installed = skill_path.read_bytes()
        # The last unmarked format did not authorize legacy-only prompts.
        older_shortcut = installed not in (skill, unmarked) and previous_shortcut(
            args, command, location, installed
        )
        if installed == unmarked or older_shortcut:
            print("preserve previous launch skill", skill_path)
            skill = installed
        if installed == skill and args.builtin and prompt_path.exists():
            previous = prompt_path.read_bytes()
            if previous != prompt:
                previous_delivery = previous_prompt(
                    args, previous, older_shortcut=older_shortcut
                )
            if previous_delivery:
                print("preserve previous prompt", prompt_path)
                prompt = previous

    if (
        args.builtin
        and not prompt_path.exists()
        and not launcher.exists()
        and (profile_path.exists() or skill_path.exists())
    ):
        raise ValueError(
            "Cannot determine Desktop delivery from a profile or shortcut alone. "
            "Restore the prompt and launcher or select a new --name."
        )
    delivery = previous_delivery or ("retained" if args.builtin else "base")
    script = compatible_launcher(launcher, args.builtin, delivery)
    return {
        profile_path: profile.encode(),
        prompt_path: prompt,
        launcher: script,
        skill_path: skill,
    }, command


def usage_help(title: str) -> str:
    return f"""For usage questions, explain these steps without launching anything.
In a project with the action configured, press **Ctrl+Shift+P**, type
`{title}` in the search box and choose `Run: {title}`. Codex loads
the role instructions when it opens a new conversation. Send the first
message there. The current conversation stays unchanged.

If the role is missing here, check the project's action separately from
this launch skill. Use `$agent-role-setup` for setup or repair. If unavailable,
explain how to install the setup skill for Codex with
`npx skills add alacasse/skills --skill agent-role-setup --agent codex --global`.
Only change an installation when requested.

## When asked to open a new conversation

"""


def launch_skill(args, command: str, location: str, *, walkthrough=True) -> bytes:
    slug = args.name
    description = (
        f"Linux Codex Desktop shortcut for a new {args.title} chat. "
        f"Use when the user requests a fresh {slug} conversation here."
    )
    guidance = ""
    if walkthrough:
        description += " Explain how to start it or find it in a new project."
        guidance = usage_help(args.title)
    return f"""---
name: "{slug}"
description: {json.dumps(description, ensure_ascii=False)}
---

# Launch {args.title}

Use this command only in verified local Linux Codex Desktop. Elsewhere or
if unsure, never run it, even for a check. Use agent-role-launch to resolve
the destination instead.
Never set or simulate Codex environment variables.

{guidance}Read the installed `agent-role-launch` skill and follow it for role `{slug}`
with the original request. Supply the block below to that procedure. Do
not call this shortcut again or run a separate launch. Use the exact project root.
{location}

```sh
test -n "${{CODEX_THREAD_ID:-}}" && {command}
```

If agent-role-launch is unavailable, support only a fresh empty chat.
Confirm the project and run the guarded command once. For validation only,
append --check and stop. Return the printed link and any requested prompt
for manual entry. Never retry after possible creation. If the guard cannot
run, offer the configured Desktop action.
""".encode()


def previous_prompt(args, installed: bytes, *, older_shortcut: bool = False) -> str | None:
    """Return the Desktop delivery of an exact previous snapshot, if recognized."""
    candidates = PREVIOUS_PROMPTS.get(args.builtin, ())
    if older_shortcut and args.builtin in LEGACY_PROMPTS:
        candidates += (LEGACY_PROMPTS[args.builtin],)
    retained = PREVIOUS_RETAINED_PROMPTS.get(args.builtin, ())
    for size, digest in candidates + retained:
        if hashlib.sha256(installed[:size]).hexdigest() != digest:
            continue
        if installed[size:] == b"".join(
            b"\n\n" + read_prompt(path) for path in args.extra_prompt
        ):
            return "retained" if (size, digest) in retained else "base"
    return None


def previous_shortcut(args, command: str, location: str, installed: bytes) -> bool:
    if installed == launch_skill(args, command, location, walkthrough=False):
        return True
    for walkthrough in (False, True):
        prefix = previous_prefix(args, command, location, walkthrough)
        if installed.startswith(prefix):
            digest = hashlib.sha256(installed[len(prefix):]).hexdigest()
            return digest == MANUAL_SHA256 or (
                args.builtin == "architect" and digest == HANDOFF_SHA256
            )
    return False


def previous_prefix(args, command: str, location: str, walkthrough: bool) -> bytes:
    """Match the old variable portion exactly without reissuing its delivery rules."""
    slug = args.name
    description = f"Codex only. Open a fresh {args.title} chat in the current Linux Codex Desktop project when the user requests a new {slug} conversation."
    guidance = ""
    if walkthrough:
        description += " Explain how to start it or find it in a new project."
        guidance = usage_help(args.title)
    return f"""---
name: "{slug}"
description: {json.dumps(description, ensure_ascii=False)}
---

# Launch {args.title}

Only run this skill inside Codex. In any other client, or if unsure, stop
without running any command (including --check). Explain that this opens
Codex Desktop. Never set or simulate Codex environment variables.

{guidance}Use this launcher only to open a new chat. It does not change this chat's role.
Run once from the exact local Desktop project root. {location}
Resolve ambiguous roots with the user first. Respect local execution permissions.

```sh
test -n "${{CODEX_THREAD_ID:-}}" && {command}
```

""".encode()


def action_change(args, home: Path, command: str) -> tuple[Path, bytes, bytes | None]:
    if args.all_projects:
        path = checked(home / SHARED)
    else:
        path = checked(args.project / TARGET)
        if args.environment:
            path = checked(path.with_name(args.environment))
            if not path.exists():
                raise ValueError(f"No such selected environment: {path}")
        elif not path.exists() and existing_environment(args.project):
            raise ValueError(
                "Existing or inherited environment. Select a local file with --environment"
            )
        elif path.exists() and len(list(path.parent.glob("*.toml"))) > 1:
            raise ValueError("Multiple environments. Select one with --environment")
    before = path.read_bytes() if path.exists() else None
    action = dict(name=args.title, icon="tool", platform="linux", command=command)
    if before is not None:
        env = tomllib.loads(before.decode())
        if not env.get("name") or not isinstance(env.get("setup"), dict):
            raise ValueError(f"Check the existing setup and name in {path}")
        actions = env.get("actions", [])
        if not isinstance(actions, list) or any(
            not isinstance(a, dict) for a in actions
        ):
            raise ValueError(f"Invalid actions in {path}")
        matches = [a for a in actions if a.get("name") == args.title]
        if matches == [action]:
            return path, before, before
        if matches:
            raise ValueError(
                f"Different or duplicate action named {args.title} in {path}"
            )
        if not args.extend and not args.all_projects:
            raise ValueError(f"Review {path}, then use --extend to append this action")
        header = before + b"\n"
    else:
        header = b'version = 1\nname = "Codex roles"\n\n[setup]\nscript = ""\n\n'
    block = "[[actions]]\n" + "".join(
        f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in action.items()
    )
    after = header + block.encode()
    if tomllib.loads(after.decode())["actions"][-1] != action:
        raise ValueError(f"Could not encode action in {path}")
    return path, after, before


def apply(files: dict[Path, bytes], extension, git, project) -> None:
    """Only create missing files. An approved append is the last operation."""
    added = False
    created = []
    try:
        if git:
            added = git.add()
            if not inspect_git(project).ignored:
                raise ValueError("Git did not honor the local exclusion")
        for path, content in files.items():
            write_new(path, content)
            created.append(path)
        if extension:
            append_action(*extension)
    except (OSError, ValueError):
        for path in reversed(created):
            if (
                not path.is_symlink()
                and path.is_file()
                and path.read_bytes() == files[path]
            ):
                path.unlink()
        if added:
            git.remove()
        raise


def append_action(path: Path, after: bytes, before: bytes) -> None:
    with checked(path).open("r+b") as out:
        if out.read() != before:
            raise ValueError(f"Environment changed during install: {path}")
        try:
            out.write(after[len(before) :])
            out.flush()
        except OSError:
            out.truncate(len(before))
            raise


def install(args) -> int:
    home = Path(os.getenv("CODEX_HOME") or "~/.codex").expanduser().absolute()
    if args.project == home:
        raise ValueError("Select an existing, non-reserved project root")
    if args.all_projects:
        checked(home / SHARED)
        if args.prune:
            return sync(
                home,
                home / SHARED,
                engine=args.engine,
                dry_run=not args.apply,
                status=False,
                prune=True,
            )
    if args.scope == "project":
        base, skills = args.project / ".codex/roles", args.project / ".agents/skills"
    elif args.scope == "user":
        base, skills = home, Path.home() / ".agents/skills"
        # Native CLI profiles also overlay the user's base configuration.
        if (home / "config.toml").is_file():
            with (home / "config.toml").open("rb") as default:
                check_permissions(tomllib.load(default), args.sandbox)
    else:
        base = args.root.expanduser().absolute()
        skills = base / "skills"
    files, command = role_files(args, base, args.skills_dir or skills)
    pending = pending_files(files)
    extension = git = None
    if not args.no_action:
        target, after, before = action_change(args, home, command)
        if before is None:
            if args.project:
                entry = inspect_git(args.project)
                if entry and entry.tracked:
                    raise ValueError(f"Preserve missing tracked environment: {target}")
                if entry and not entry.ignored and args.scope != "project":
                    git = entry
                    print("local Git exclusion", git.path, git.pattern)
            pending[target] = after
        elif before != after:
            extension = target, after, before
            print("append action", target)
        else:
            print("ok", target)
    for path in pending:
        print("create", path)
    print("Launch command:", command)
    if args.apply:
        apply(pending, extension, git, args.project)
    result = int(args.status and bool(pending or extension))
    if args.all_projects:
        result |= sync(
            home,
            home / SHARED,
            engine=args.engine,
            dry_run=not args.apply,
            status=args.status,
            prune=False,
        )
    if not result and (args.apply or args.status) and not args.no_action:
        print(
            f"In a project with this action, press Ctrl+Shift+P, type {args.title} "
            f"and choose Run: {args.title}. Codex loads the role in a new chat "
            "and leaves the current chat unchanged."
        )
    return result
