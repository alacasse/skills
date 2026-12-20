#!/usr/bin/env python3
"""Preview or install an opt-in primary role. Use --target CLIENT --help for options."""

from __future__ import annotations

import argparse
import re
import shlex
import sys
from pathlib import Path

from role_setup.files import BUILTIN_ROLES, pending_files, role_prompt, write_new


def arguments() -> argparse.Namespace:
    selector = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    selector.add_argument(
        "--target",
        choices=("codex", "claude-code", "antigravity", "gemini-cli"),
        action="append",
        help="Client to configure (default: codex)",
    )
    selected, _ = selector.parse_known_args()
    if selected.target and len(selected.target) > 1:
        selector.error("Choose a single --target")
    target = selected.target[0] if selected.target else "codex"
    parser = argparse.ArgumentParser(
        description=__doc__, parents=[selector], allow_abbrev=False
    )
    scopes = ["project", "user"]
    if target == "codex":
        from role_setup import codex

        scopes.append("custom")
        codex.add_arguments(parser)
    else:
        parser.add_argument("--project", type=Path, help="Exact project root")
    parser.add_argument("--scope", choices=scopes, required=True)
    parser.add_argument(
        "--name", help="Role slug (defaults to the selected builtin or architect)"
    )
    parser.add_argument("--title", help="Role display title")
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--builtin", choices=BUILTIN_ROLES, help="Use a bundled role under any --name"
    )
    source.add_argument(
        "--prompt",
        type=Path,
        help="UTF-8 instructions file (required for custom roles)",
    )
    parser.add_argument(
        "--extra-prompt",
        type=Path,
        action="append",
        default=[],
        metavar="FILE",
        help="Add trusted client or model instructions in order (repeatable)",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--apply", action="store_true", help="Write changes (default previews only)"
    )
    mode.add_argument(
        "--status", action="store_true", help="Check for missing or conflicting files"
    )
    args = parser.parse_args()
    args.target = target
    if args.name is None:
        args.name = args.builtin or "architect"
    if target == "codex":
        codex.validate(parser, args)
    elif (args.scope == "project") != bool(args.project):
        parser.error(
            "--project is required for project scope and invalid for user scope"
        )
    if (
        not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", args.name)
        or len(args.name) > 64
        or args.name in {"agent-role-setup", "agent-role-launch"}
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
    if getattr(args, "prune", False):
        if args.builtin or args.extra_prompt:
            parser.error("--prune does not install role instructions")
    elif not args.prompt and not args.builtin:
        if args.name not in BUILTIN_ROLES:
            parser.error("Supply --prompt for a custom role or select a --builtin")
        args.builtin = args.name
    return args


def install(args: argparse.Namespace) -> int:
    if args.project:
        args.project = args.project.expanduser().absolute()
        resolved = args.project.resolve()
        if (
            not args.project.is_dir()
            or resolved == Path.home().resolve()
            or resolved.parent == resolved
        ):
            raise ValueError("Select an existing, non-reserved project root")
    if args.target == "codex":
        from role_setup import codex

        return codex.install(args)

    prompt = role_prompt(args)
    if args.target == "antigravity":
        from role_setup.antigravity import agent_file

        path, content, command = agent_file(args, prompt)
    elif args.target == "gemini-cli":
        path = (args.project or Path.home()) / ".gemini/roles" / f"{args.name}.md"
        content = prompt
        command = f"GEMINI_SYSTEM_MD={shlex.quote(str(path))} gemini"
    else:
        path = (args.project or Path.home()) / ".claude/roles" / f"{args.name}.md"
        content = prompt
        command = shlex.join(
            ["claude", "--system-prompt-file", str(path), f"--name={args.title}"]
        )
    if args.target in ("claude-code", "gemini-cli"):
        print(
            "This launch replaces the default system prompt, including tool and safety guidance."
        )
    pending = pending_files({path: content})
    for dest in pending:
        print("create", dest)
    print("Launch command:", command)
    if args.apply:
        for dest, data in pending.items():
            write_new(dest, data)
    return int(args.status and bool(pending))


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
        sys.exit(f"agent-role-setup: {error}")
