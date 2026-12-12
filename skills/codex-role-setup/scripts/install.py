#!/usr/bin/env python3
"""Preview or install one named role without changing ordinary Codex sessions."""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sys
import tomllib
from pathlib import Path

from role_setup.launch import ENGINE, check_permissions
from role_setup.project_actions import existing_environment, sync
from role_setup.project_exclude import TARGET, inspect_git

HERE = Path(__file__).resolve().parent
SHARED = Path("role-setup/environment.toml")


def checked(path: Path) -> Path:
    """Reject redirection including broken symlinks and linked destination files."""
    path = path.expanduser().absolute()
    if ".." in path.parts or any(not c.isprintable() for c in str(path)):
        raise ValueError(f"Use a normalized path: {path!r}")
    for item in (*reversed(path.parents), path):
        if item.is_symlink():
            raise ValueError(f"Refusing symlink: {item}")
        if item.exists():
            if item != path and not item.is_dir():
                raise ValueError(f"Expected a directory: {item}")
            if item == path and (not item.is_file() or item.stat().st_nlink != 1):
                raise ValueError(f"Expected an unlinked regular file: {item}")
    return path


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=("project", "user", "custom"), required=True)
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
    parser.add_argument("--name", default="architect", help="Profile and skill slug")
    parser.add_argument("--title", help="Action and chat title")
    parser.add_argument(
        "--prompt",
        type=Path,
        help="UTF-8 instructions file (required for custom roles)",
    )
    parser.add_argument(
        "--sandbox", choices=("workspace-write", "read-only"), default="workspace-write"
    )
    parser.add_argument(
        "--engine", default=ENGINE, help="Absolute path to Linux Desktop's Codex binary"
    )
    parser.add_argument(
        "--prune", action="store_true", help="Clean up stale bulk links only"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--apply", action="store_true", help="Write changes (default previews only)"
    )
    mode.add_argument(
        "--status", action="store_true", help="Check for missing or conflicting files"
    )
    args = parser.parse_args()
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
    if (
        not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", args.name)
        or len(args.name) > 64
        or args.name == "codex-role-setup"
    ):
        parser.error(
            "Choose a distinct lowercase role slug, starting with a letter, up to 64 characters"
        )
    args.title = args.title or args.name.replace("-", " ").title()
    if (
        not args.title.strip()
        or not args.title.isprintable()
        or any(c in args.title for c in "<>`")
    ):
        parser.error(
            "Choose a single-line display title without angle brackets or backticks"
        )
    if not Path(args.engine).is_absolute() or not args.engine.isprintable():
        parser.error("Use an absolute engine path")
    if not args.prune and not args.prompt and args.name != "architect":
        parser.error("Supply --prompt for a custom role")
    return args


def role_files(args, base: Path, skills: Path) -> tuple[dict[Path, bytes], str]:
    slug = args.name
    prompt = (args.prompt or HERE.parent / "assets/architect.md").read_bytes()
    if not prompt.decode("utf-8").strip() or b"\0" in prompt:
        raise ValueError("Provide nonempty UTF-8 role instructions")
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
    description = f"Open a fresh {args.title} chat in the current Linux Codex Desktop project when the user requests a new {slug} conversation."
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

Use this launcher only to open a new chat. It does not change this chat's role.
Run once from the exact local Desktop project root. {location}
Resolve ambiguous roots with the user first. Respect local execution permissions.

```sh
{command}
```

Return the printed codex:// link. The user sends the first message there.
Do not forward input, start a turn, or retry after a thread may have been
created. If opening fails, use the same link. Report any error without
silently starting a regular chat. Append --check for validation only.
"""
    return {
        base / f"{slug}.config.toml": profile.encode(),
        base / "prompts" / f"{slug}.md": prompt,
        launcher: (HERE / "role_setup/launch.py").read_bytes(),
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
            path.parent.mkdir(parents=True, exist_ok=True)
            with checked(path).open("xb") as out:
                created.append(path)
                out.write(content)
        if extension:
            path, after, before = extension
            with checked(path).open("r+b") as out:
                if out.read() != before:
                    raise ValueError(f"Environment changed during install: {path}")
                try:
                    out.write(after[len(before) :])
                    out.flush()
                except OSError:
                    out.truncate(len(before))
                    raise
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


def install(args) -> int:
    home = Path(os.getenv("CODEX_HOME") or "~/.codex").expanduser().absolute()
    if args.project:
        args.project = args.project.expanduser().absolute()
        if not args.project.is_dir() or args.project in (home, Path.home(), Path("/")):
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
    pending = {}
    for target, content in files.items():
        path = checked(target)
        if path.exists():
            if path.read_bytes() != content:
                raise ValueError(
                    f"Preserve existing file with different content: {path}"
                )
            print("ok", path)
        else:
            if (
                path.name == "SKILL.md"
                and path.parent.exists()
                and any(path.parent.iterdir())
            ):
                raise ValueError(f"Existing skill directory: {path.parent}")
            pending[path] = content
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


if __name__ == "__main__":
    try:
        sys.exit(install(arguments()))
    except (
        OSError,
        ValueError,
        RuntimeError,
        KeyError,
        TypeError,
        TimeoutError,
    ) as error:
        sys.exit(f"codex-role-setup: {error}")
