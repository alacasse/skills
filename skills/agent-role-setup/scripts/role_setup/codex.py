"""Codex profiles, launch skills and Linux Desktop actions."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shlex
import tomllib
from pathlib import Path

from .files import checked, pending_files, role_prompt, write_new
from .launch import ENGINE, check_permissions
from .project_actions import existing_environment, sync
from .project_exclude import TARGET, inspect_git

SHARED = Path("role-setup/environment.toml")
PRE_CATALOG_LAUNCHER_SHA256 = "70b52234b3e04f41a5b40b300126a8e3ffb0ea33c93f82942225b3c2e1b3b338"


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


def role_files(args, base: Path, skills: Path) -> tuple[dict[Path, bytes], str]:
    slug = args.name
    prompt = role_prompt(args)
    launcher = base / "bin" / f"codex-{slug}"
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
    description = (
        f"Linux Codex Desktop shortcut for a new {args.title} chat. "
        f"Use when the user requests a fresh {slug} conversation here."
    )
    location = (
        "Use the project root three levels above this skill directory."
        if args.scope == "project"
        else "Use the project the user wants to open."
    )
    skill = f"""---
name: "{slug}"
description: {json.dumps(description, ensure_ascii=False)}
---

# Launch {args.title}

Use this command only in verified local Linux Codex Desktop. Elsewhere or
if unsure, never run it, even for a check. Use agent-role-launch to resolve
the destination instead.
Never set or simulate Codex environment variables.

Read the installed `agent-role-launch` skill and follow it for role `{slug}`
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
"""
    return {
        base / f"{slug}.config.toml": profile.encode(),
        base / "prompts" / f"{slug}.md": prompt,
        launcher: Path(__file__).with_name("launch.py").read_bytes(),
        skills / slug / "SKILL.md": skill.encode(),
    }, command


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
    # Adding an action can reuse an unmodified previous launcher. Never
    # replace it or accept a locally edited script as a generated snapshot.
    launcher = checked(base / "bin" / f"codex-{args.name}")
    if launcher.exists():
        previous = launcher.read_bytes()
        if hashlib.sha256(previous).hexdigest() == PRE_CATALOG_LAUNCHER_SHA256:
            print("preserve previous launcher without catalog alignment", launcher)
            files[launcher] = previous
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
    return result
