#!/usr/bin/env python3
"""Prepare one role conversation in the current Linux Desktop project."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import tomllib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

ENGINE = "/usr/lib/chatgpt/resources/codex"
RETAIN_ROLE = False


def role_location() -> tuple[Path, str]:
    launcher = Path(__file__).resolve(strict=True)
    slug = launcher.name.removeprefix("codex-")
    if (
        launcher.parent.name != "bin"
        or launcher.name != f"codex-{slug}"
        or not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", slug)
    ):
        raise ValueError("Launcher must be installed as BASE/bin/codex-<slug>")
    return launcher.parent.parent, slug


def load_profile(base: Path, slug: str) -> tuple[dict[str, str], str]:
    with (base / f"{slug}.config.toml").open("rb") as file:
        profile = tomllib.load(file)
    # Translate only understood fields. Never fall back to the default prompt.
    if (
        set(profile) != {"model_instructions_file", "sandbox_mode"}
        or (profile["sandbox_mode"] not in ("workspace-write", "read-only"))
        or profile["model_instructions_file"] != f"prompts/{slug}.md"
    ):
        raise ValueError(f"Unsupported {slug}.config.toml settings")
    prompt = (base / profile["model_instructions_file"]).resolve(strict=True)
    if not prompt.is_relative_to(base.resolve()) or not prompt.is_file():
        raise ValueError(f"Role prompt escapes installation: {prompt}")
    text = prompt.read_bytes().decode("utf-8")
    if not text.strip():
        raise ValueError(f"Empty role prompt: {prompt}")
    return {**profile, "model_instructions_file": str(prompt)}, text


def check_permissions(settings: dict[str, Any], sandbox: str) -> None:
    # A named permissions profile can restrict individual paths. A legacy
    # sandbox_mode override cannot express those restrictions reliably.
    if settings.get("default_permissions") is not None:
        raise ValueError(
            "This launcher cannot safely replace a named permissions profile"
        )
    if sandbox == "workspace-write" and settings.get("sandbox_mode") == "read-only":
        raise ValueError(
            "Preserve read-only access. Install this role with --sandbox read-only"
        )


class AppServer:
    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        self.reader = reader
        self.writer = writer

    def send(self, message: dict[str, Any]) -> None:
        self.writer.write((json.dumps(message) + "\n").encode())

    async def request(self, method: str, **params: Any) -> dict[str, Any]:
        key = str(uuid4())
        self.send({"id": key, "method": method, "params": params})
        await self.writer.drain()
        while line := await self.reader.readline():
            data = json.loads(line)
            if "method" in data:
                if "id" in data or data["method"] == "turn/started":
                    raise RuntimeError(
                        f"Unexpected server request or turn: {data['method']}"
                    )
                continue  # Notifications may arrive before the response.
            if data["id"] != key:
                raise RuntimeError(f"Unexpected response to {method}")
            if "error" in data:
                raise RuntimeError(f"{method}: {data['error']['message']}")
            return data["result"]
        raise RuntimeError(f"app-server stopped during {method}")

    async def project_index(self) -> dict[Path, dict[str, str]]:
        roots: dict[Path, dict[str, str]] = {}
        cursor = None
        while True:
            page = await self.request("project/list", cursor=cursor, limit=100)
            for project in page["data"]:
                for root in project["roots"]:
                    path = Path(root["path"])
                    if not path.is_absolute():
                        raise ValueError(f"Invalid Desktop root: {path}")
                    roots.setdefault(path.resolve(), {})[project["id"]] = project.get(
                        "name", ""
                    )
            cursor = page.get("nextCursor")
            if not cursor:
                return roots

    async def project_roots(self) -> dict[Path, set[str]]:
        return {root: set(ids) for root, ids in (await self.project_index()).items()}

    async def prepare(
        self,
        cwd: Path,
        profile: dict[str, str],
        *,
        prompt: str,
        title: str,
        slug: str,
        check: bool = False,
        project_id: str | None = None,
        effort: str | None = None,
    ) -> str | None:
        matches = (await self.project_index()).get(cwd, {})
        if not matches:
            raise ValueError(f"No Desktop project rooted at {cwd}")
        if project_id is None and len(matches) == 1:
            project_id = next(iter(matches))
        if project_id not in matches:
            raise ValueError(
                f"No thread created. Select --project-id for {cwd} from "
                f"{json.dumps(matches, ensure_ascii=False)}"
            )
        config = await self.request("config/read", cwd=str(cwd), includeLayers=True)

        # RPC overrides outrank project configuration, unlike native CLI profiles.
        def check_settings(settings: dict[str, Any]) -> None:
            check_permissions(settings, profile["sandbox_mode"])
            if RETAIN_ROLE and settings.get("model_instructions_file") is not None:
                raise ValueError(
                    "This role requires the native model base. "
                    "Resolve model_instructions_file first."
                )

        check_settings(config["config"])
        for layer in config["layers"]:
            if layer.get("disabledReason"):
                continue
            check_settings(layer["config"])
            if layer["name"]["type"] == "project":
                for key in (*profile, "default_permissions"):
                    if key in layer["config"] and layer["config"][key] != profile.get(
                        key
                    ):
                        raise ValueError(
                            f"Project overrides {key}. Resolve the conflict first."
                        )

        if check:
            return None

        # CLI profiles still select a base file. The retained Desktop role
        # leaves the model base and independent developer instructions intact.
        thread_config: dict[str, Any] = dict(profile)
        if RETAIN_ROLE:
            del thread_config["model_instructions_file"]
        if effort is not None:
            thread_config["model_reasoning_effort"] = effort
        features = config["config"].get("features", {})
        if features.get("skill_catalog_deltas") is not False:
            thread_config["features.skill_catalog_deltas"] = True

        result = await self.request(
            "thread/start",
            cwd=str(cwd),
            projectId=project_id,
            threadSource="user",
            config=thread_config,
            ephemeral=False,
        )
        thread = result["thread"]
        tid = str(UUID(thread["id"]))
        if (
            thread["projectId"] != project_id
            or Path(thread["cwd"]) != cwd
            or thread["turns"]
            or thread["ephemeral"]
            or result["sandbox"]["type"]
            != {"workspace-write": "workspaceWrite", "read-only": "readOnly"}[
                profile["sandbox_mode"]
            ]
        ):
            raise RuntimeError(f"Unexpected project, history or sandbox for {tid}")

        await self.request("thread/name/set", threadId=tid, name=title)
        # Naming alone leaves an empty resume without the initial turn context
        # (notably effort and V2 subagents). Persist it without starting a turn.
        text = prompt if RETAIN_ROLE else f"Configuration profile: {slug}"
        message = {
            "type": "message",
            "role": "developer",
            "content": [{"type": "input_text", "text": text}],
        }
        item = (
            {"item": message, "retention": "alwaysInThread"} if RETAIN_ROLE else message
        )
        await self.request(
            "thread/inject_items",
            threadId=tid,
            items=[item],
        )
        if effort is not None and result.get("reasoningEffort") != effort:
            raise RuntimeError(
                f"Requested effort {effort}, server reported "
                f"{result.get('reasoningEffort')!r}. Check the empty role chat "
                f"before sending a message: codex://threads/{tid}"
            )
        return f"codex://threads/{tid}"


@asynccontextmanager
async def app_server(
    home: Path, *, engine: str = ENGINE, verbose: bool = False
) -> AsyncIterator[AppServer]:
    env = {**os.environ, "CODEX_HOME": str(home)}
    for key in (
        "CODEX_THREAD_ID",
        "CODEX_SESSION_ID",
        "CODEX_TURN_ID",
        "CODEX_TOOL_CALL_ID",
    ):
        env.pop(key, None)
    process = await asyncio.create_subprocess_exec(
        engine,
        "app-server",
        "--listen",
        "stdio://",
        env=env,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=None if verbose else asyncio.subprocess.DEVNULL,
        limit=16 * 1024**2,
    )
    try:
        assert process.stdout and process.stdin
        async with asyncio.timeout(60):
            server = AppServer(process.stdout, process.stdin)
            await server.request(
                "initialize",
                clientInfo={"name": "codex_role_launcher", "version": "1"},
                capabilities={"experimentalApi": True},
            )
            server.send({"method": "initialized"})
            yield server
            process.stdin.close()
            # Drain final notifications and release the writer lock before Desktop opens.
            await process.communicate()
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    if process.returncode != 0:
        raise RuntimeError(f"app-server exited with status {process.returncode}")


async def create_thread(
    base: Path,
    slug: str,
    *,
    title: str,
    engine: str,
    verbose: bool,
    check: bool,
    project_id: str | None,
    effort: str | None = None,
) -> str | None:
    home = Path(os.environ.get("CODEX_HOME") or "~/.codex").expanduser().resolve()
    profile, prompt = load_profile(base, slug)
    if not Path(engine).is_absolute():
        raise ValueError("--engine must be an absolute path")
    async with app_server(home, engine=engine, verbose=verbose) as server:
        return await server.prepare(
            Path.cwd().resolve(),
            profile,
            prompt=prompt,
            title=title,
            slug=slug,
            check=check,
            project_id=project_id,
            effort=effort,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verbose", action="store_true", help="Show app-server diagnostics"
    )
    parser.add_argument(
        "--title", help="Desktop conversation title (required except for architect)"
    )
    parser.add_argument("--project-id", help="Select a Desktop project sharing this root")
    parser.add_argument(
        "--effort",
        choices=("low", "medium", "high", "xhigh", "max", "ultra"),
        help="Initial reasoning effort for this conversation only (default: inherit)",
    )
    parser.add_argument(
        "--engine", default=ENGINE, help="Absolute app-server engine path"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify profile and project without creating a conversation",
    )
    args = parser.parse_args()
    try:
        base, slug = role_location()
        if args.title is None:
            if slug != "architect":
                parser.error("the following arguments are required: --title")
            # The existing Desktop action invokes bin/codex-architect directly.
            args.title = "Architect"
        link = asyncio.run(
            create_thread(
                base,
                slug,
                title=args.title,
                engine=args.engine,
                verbose=args.verbose,
                check=args.check,
                project_id=args.project_id,
                effort=args.effort,
            )
        )
        if args.check:
            print(f"{args.title} — profile and Desktop project verified")
            return 0
        print(f"{args.title} — {link}")
        print(
            "Send your first message before switching chats, or reopen the link above.",
            flush=True,
        )
        subprocess.run(["xdg-open", link], check=True, timeout=15)
    except TimeoutError:
        print("codex-role: app-server timed out", file=sys.stderr)
        return 1
    except (
        OSError,
        ValueError,
        RuntimeError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as exc:
        print(f"codex-role: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
