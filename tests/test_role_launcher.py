"""Exercise the launcher's stdio and desktop boundaries without a real account."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

LAUNCHER = (
    Path(__file__).resolve().parents[1]
    / "skills/agent-role-setup/scripts/role_setup/launch.py"
)


def run(workspace: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-I",
            str(workspace.parent / "roles/bin/codex-architect"),
            "--engine",
            str(workspace.parent / "codex"),
            *args,
        ],
        cwd=workspace,
        text=True,
        capture_output=True,
    )


TID = "110f774a-20da-42ca-a403-d776a06d1624"
LINK = f"codex://threads/{TID}"


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    project = tmp_path / "project with spaces"
    project.mkdir()
    monkeypatch.chdir(project)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("CODEX_HOME", str(home))
    monkeypatch.setenv("CODEX_THREAD_ID", "parent")
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    base = tmp_path / "roles"
    (base / "bin").mkdir(parents=True)
    (base / "prompts").mkdir()
    shutil.copyfile(LAUNCHER, base / "bin/codex-architect")
    (base / "architect.config.toml").write_text(
        'model_instructions_file = "prompts/architect.md"\nsandbox_mode = "workspace-write"\n'
    )
    (base / "prompts/architect.md").write_text("Custom profile content")

    engine = tmp_path / "codex"
    engine.write_text(
        f"#!{sys.executable}\n"
        + """import json, os, sys
from pathlib import Path

print("engine diagnostic", file=sys.stderr)
assert sys.argv[1:] == ["app-server", "--listen", "stdio://"]
assert all(k not in os.environ for k in ("CODEX_THREAD_ID", "CODEX_SESSION_ID", "CODEX_TURN_ID", "CODEX_TOOL_CALL_ID"))
assert Path(os.environ["CODEX_HOME"]).name == "home"
case = os.environ.get("CASE")
cwd = os.getcwd()
target = {"id": "right", "name": "Skills", "roots": [{"path": cwd}]}
other = {"id": "wrong", "roots": [{"path": cwd + "/other"}]}
for line in sys.stdin:
    with open("requests", "a") as log:
        log.write(line)
    req = json.loads(line)
    method = req["method"]
    params = req.get("params", {})
    reply = {"result": {}}
    if method == "initialized":
        continue
    if method == "project/list":
        if params.get("cursor") == "last":
            reply["result"] = {"data": [] if case == "missing" else [target]}
        else:
            if case == "duplicate":
                other["roots"] = target["roots"]
            reply["result"] = {"data": [other], "nextCursor": "last"}
    if method == "config/read":
        reply["result"] = {
            "config": {"default_permissions": "restricted"} if case == "named" else {},
            "layers": [{
                "name": {"type": "user" if case in ("personal", "readonly") else "project"},
                "config": {"sandbox_mode": "read-only"} if case in ("conflict", "personal", "readonly") else {},
            }],
        }
        if case == "base":
            reply["result"]["config"]["model_instructions_file"] = "/personal.md"
        if case == "layer_named":
            reply["result"]["layers"][0]["config"]["default_permissions"] = "restricted"
        if case in ("layer_base", "user_base", "disabled_base"):
            if case == "user_base":
                reply["result"]["layers"][0]["name"]["type"] = "user"
            if case == "disabled_base":
                reply["result"]["layers"][0]["disabledReason"] = "ignored"
            reply["result"]["layers"][0]["config"]["model_instructions_file"] = "/override.md"
        if case in ("catalog_on", "catalog_off"):
            reply["result"]["config"]["features"] = {"skill_catalog_deltas": case == "catalog_on"}
    if method == "thread/start":
        if case in ("turn", "server_request"):
            print(json.dumps({"method": "turn/started"} if case == "turn" else {"id": "unexpected", "method": "approval/request"}), flush=True)
        print(json.dumps({"method": "thread/started", "params": {}}))
        reply["result"] = {
            "thread": {
                "id": "110f774a-20da-42ca-a403-d776a06d1624", "cwd": cwd,
                "projectId": "wrong" if case == "mismatch" else "right",
                "ephemeral": case == "ephemeral", "turns": [{}] if case == "history" else [],
            },
            "sandbox": {"type": "bad" if case == "sandbox" else "readOnly" if case == "readonly" else "workspaceWrite"},
        }
        effort = params["config"].get("model_reasoning_effort")
        if effort is not None and case != "effort_missing":
            reply["result"]["reasoningEffort"] = "low" if case == "effort_mismatch" else effort
    if method == "thread/inject_items" and case == "reject":
        reply = {"error": {"message": "unsupported method"}}
    print(json.dumps({"id": req["id"], **reply}), flush=True)
Path("closed").touch()
sys.exit(1 if case == "failed_exit" else 0)
"""
    )
    engine.chmod(0o755)
    opener = tmp_path / "xdg-open"
    opener.write_text(
        '#!/bin/sh\necho "$1" > opened\ntest -f closed && test "$CASE" != "open_error"\n'
    )
    opener.chmod(0o755)
    return project


def requests(project: Path) -> list[dict]:
    return [
        json.loads(line) for line in (project / "requests").read_text().splitlines()
    ]


BUILTINS = ("architect", "teacher", "researcher", "challenger", "experimenter")


def retained_message(prompt: bytes) -> dict:
    return {
        "threadId": TID,
        "items": [{
            "retention": "alwaysInThread",
            "item": {
                "type": "message", "role": "developer",
                "content": [{"type": "input_text", "text": prompt.decode()}],
            },
        }],
    }


@pytest.mark.parametrize("slug,custom", [
    *((slug, False) for slug in BUILTINS),
    ("api-review", True), ("architect", True), ("researcher", True),
])
def test_installed_shortcut_opens_one_empty_role_thread(
    workspace: Path, slug: str, custom: bool
):
    installer = LAUNCHER.parents[1] / "install.py"
    source = workspace / "instructions.md"
    source.write_text("Review the API.")
    role = ["--name", slug, "--prompt", source] if custom else ["--builtin", slug]
    subprocess.run(
        [
            sys.executable, "-EsB", installer, "--scope", "project",
            "--project", workspace, "--engine", workspace.parent / "codex",
            *role, "--apply",
        ],
        check=True,
    )
    shortcut = workspace / ".agents/skills" / slug / "SKILL.md"
    command = shortcut.read_text().split("```sh\n")[1].split("\n```")[0]
    output = subprocess.check_output(["/bin/sh", "-c", command], cwd=workspace, text=True)
    assert LINK in output and (workspace / "opened").read_text().strip() == LINK
    calls = requests(workspace)
    (start,) = [c["params"] for c in calls if c["method"] == "thread/start"]
    (inject,) = [c["params"] for c in calls if c["method"] == "thread/inject_items"]
    prompt = workspace / f".codex/roles/prompts/{slug}.md"
    config = {"sandbox_mode": "workspace-write", "features.skill_catalog_deltas": True}
    if custom:
        config["model_instructions_file"] = str(prompt)
        assert inject["items"] == [{
            "type": "message", "role": "developer",
            "content": [{"type": "input_text", "text": f"Configuration profile: {slug}"}],
        }]
    else:
        assert inject == retained_message(prompt.read_bytes())
    assert start == {
        "cwd": str(workspace), "projectId": "right", "threadSource": "user",
        "ephemeral": False, "config": config,
    }
    assert not any(c["method"] == "turn/start" for c in calls)


@pytest.mark.parametrize("title,effort", [(None, None), ("Design review", None), ("Plan", "high")])
def test_linked_architect_bundle(workspace: Path, title: str | None, effort: str | None) -> None:
    base = workspace.parent / "generated bundle"
    home = workspace.parent / "home"
    subprocess.run(
        [
            sys.executable,
            "-EsB",
            LAUNCHER.parents[1] / "install.py",
            "--scope",
            "user",
            "--no-action",
            "--apply",
        ],
        env={**os.environ, "HOME": str(workspace.parent), "CODEX_HOME": str(base)},
        check=True,
    )
    (base / "bin/codex-architect").chmod(0o755)
    for path in (
        "bin/codex-architect",
        "prompts/architect.md",
        "architect.config.toml",
    ):
        (home / path).parent.mkdir(exist_ok=True)
        (home / path).symlink_to(base / path)

    launcher = home / "bin/codex-architect"
    command = (
        [launcher]
        if title is None
        else [sys.executable, "-I", launcher, f"--title={title}"]
    )
    if effort:
        command.extend(["--effort", effort])
    result = subprocess.run(
        [*command, "--engine", workspace.parent / "codex"],
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr
    expected = "Architect" if title is None else title
    assert result.stdout.splitlines()[0] == f"{expected} — {LINK}"
    assert (workspace / "opened").read_text().strip() == LINK
    calls = requests(workspace)
    config = {"sandbox_mode": "workspace-write", "features.skill_catalog_deltas": True}
    if effort:
        config["model_reasoning_effort"] = effort
    assert calls[5]["params"]["config"] == config
    assert calls[6]["params"] == {"name": expected, "threadId": TID}
    prompt = (base / "prompts/architect.md").read_bytes()
    assert prompt.count(b"# Delegation") == 1
    assert calls[7]["method"] == "thread/inject_items"
    assert calls[7]["params"] == retained_message(prompt)
    assert len(calls) == 8


def launch_variant(
    workspace: Path, builtin: str, *, check: bool = False, sandbox: str = "workspace-write"
) -> subprocess.CompletedProcess[str]:
    extra = workspace / "extra.md"
    extra.write_bytes("Extra instructions.\r\nPrécision  ".encode())
    base = workspace / "variant"
    subprocess.run([
        sys.executable, "-EsB", LAUNCHER.parents[1] / "install.py", "--scope", "custom",
        "--root", base, "--builtin", builtin, "--name", "design", "--sandbox", sandbox,
        "--extra-prompt", extra, "--no-action", "--apply",
    ], check=True)
    return subprocess.run([
        sys.executable, "-I", base / "bin/codex-design", "--title", "Design",
        "--engine", workspace.parent / "codex", *(["--check"] if check else []),
    ], text=True, capture_output=True)


@pytest.mark.parametrize("builtin", BUILTINS)
def test_renamed_builtin_retains_composed_prompt(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, builtin: str
):
    monkeypatch.setenv("CASE", "catalog_off")
    result = launch_variant(workspace, builtin)
    assert result.returncode == 0, result.stderr
    calls = requests(workspace)
    assert [c["method"] for c in calls[5:]] == [
        "thread/start", "thread/name/set", "thread/inject_items"
    ]
    assert calls[5]["params"]["config"] == {"sandbox_mode": "workspace-write"}
    assert calls[6]["params"] == {"name": "Design", "threadId": TID}
    assets = LAUNCHER.parents[2] / "assets"
    prompt = b"\n\n".join(path.read_bytes() for path in (
        assets / f"{builtin}.md", assets / "delegation.md", workspace / "extra.md"
    ))
    assert calls[7]["params"] == retained_message(prompt)
    assert (workspace / "opened").read_text().strip() == LINK


@pytest.mark.parametrize("check", [False, True])
@pytest.mark.parametrize("builtin,case,error", [
    ("architect", "base", "This role requires the native model base"),
    ("architect", "layer_base", "This role requires the native model base"),
    ("researcher", "base", "This role requires the native model base"),
    ("researcher", "layer_base", "This role requires the native model base"),
    ("teacher", "user_base", "This role requires the native model base"),
    ("challenger", "named", "named permissions profile"),
    ("experimenter", "layer_named", "named permissions profile"),
    ("researcher", "personal", "Preserve read-only access"),
    ("teacher", "conflict", "Preserve read-only access"),
])
def test_retained_preflight_conflicts(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    builtin: str,
    case: str,
    error: str,
    check: bool,
):
    monkeypatch.setenv("CASE", case)
    result = launch_variant(workspace, builtin, check=check)
    assert result.returncode == 1
    assert error in result.stderr
    calls = requests(workspace)
    assert calls[-1]["params"] == {"cwd": str(workspace), "includeLayers": True}
    assert [c["method"] for c in calls] == [
        "initialize", "initialized", "project/list", "project/list", "config/read",
    ]
    assert not (workspace / "opened").exists()


def test_retained_check_ignores_disabled_base(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("CASE", "disabled_base")
    result = launch_variant(workspace, "teacher", check=True)
    assert result.returncode == 0, result.stderr
    assert [c["method"] for c in requests(workspace)] == [
        "initialize", "initialized", "project/list", "project/list", "config/read",
    ]
    assert not (workspace / "opened").exists()


def test_retained_read_only_profile(workspace: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("CASE", "readonly")
    result = launch_variant(workspace, "challenger", sandbox="read-only")
    assert result.returncode == 0, result.stderr
    calls = requests(workspace)
    assert calls[5]["params"]["config"] == {
        "sandbox_mode": "read-only", "features.skill_catalog_deltas": True,
    }
    assert calls[7]["params"] == retained_message(
        (workspace / "variant/prompts/design.md").read_bytes()
    )


@pytest.mark.parametrize("builtin", ["architect", "experimenter"])
@pytest.mark.parametrize("case", ["reject", "failed_exit", "sandbox"])
def test_retained_failure_never_retries_or_opens(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, builtin: str, case: str
):
    monkeypatch.setenv("CASE", case)
    result = launch_variant(workspace, builtin)
    assert result.returncode == 1
    assert not (workspace / "opened").exists()
    assert LINK not in result.stdout
    methods = [c["method"] for c in requests(workspace)]
    assert methods.count("thread/start") == 1
    assert methods.count("thread/inject_items") == (0 if case == "sandbox" else 1)
    assert "turn/start" not in methods


def test_title_still_required_for_other_roles(workspace: Path) -> None:
    launcher = workspace.parent / "roles/bin/codex-teacher"
    shutil.copyfile(LAUNCHER, launcher)
    result = subprocess.run(
        [sys.executable, "-I", launcher], text=True, capture_output=True
    )
    assert result.returncode == 2
    assert "--title" in result.stderr
    assert not (workspace / "requests").exists()


@pytest.mark.parametrize("verbose", [False, True])
def test_new_project_thread_released_before_open(
    workspace: Path,
    verbose: bool,
) -> None:
    result = run(workspace, *(["--verbose"] if verbose else []))
    assert result.returncode == 0, result.stderr
    assert ("engine diagnostic" in result.stderr) == verbose
    assert (workspace / "opened").read_text().strip() == LINK
    calls = requests(workspace)
    assert [c["method"] for c in calls] == [
        "initialize",
        "initialized",
        "project/list",
        "project/list",
        "config/read",
        "thread/start",
        "thread/name/set",
        "thread/inject_items",
    ]
    assert calls[5]["params"] == {
        "cwd": str(workspace),
        "projectId": "right",
        "threadSource": "user",
        "ephemeral": False,
        "config": {
            "model_instructions_file": str(
                workspace.parent / "roles/prompts/architect.md"
            ),
            "sandbox_mode": "workspace-write",
            "features.skill_catalog_deltas": True,
        },
    }
    assert calls[6]["params"] == {"name": "Architect", "threadId": TID}
    assert calls[7]["params"] == {
        "threadId": TID,
        "items": [
            {
                "type": "message",
                "role": "developer",
                "content": [
                    {"type": "input_text", "text": "Configuration profile: architect"}
                ],
            }
        ],
    }


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max", "ultra"])
def test_effort_only_applies_to_requested_launch(workspace: Path, effort: str) -> None:
    profile = workspace.parent / "roles/architect.config.toml"
    original = profile.read_bytes()
    result = run(workspace, "--effort", effort)
    assert result.returncode == 0, result.stderr
    assert (workspace / "opened").read_text().strip() == LINK
    assert profile.read_bytes() == original
    assert not (workspace.parent / "home/config.toml").exists()
    calls = requests(workspace)
    assert [c["method"] for c in calls[5:]] == [
        "thread/start", "thread/name/set", "thread/inject_items"
    ]
    assert calls[5]["params"]["config"]["model_reasoning_effort"] == effort
    assert calls[7]["params"]["items"][0]["content"][0]["text"] == (
        "Configuration profile: architect"
    )
    second = run(workspace)
    assert second.returncode == 0, second.stderr
    (start,) = [c for c in requests(workspace)[len(calls):] if c["method"] == "thread/start"]
    assert "model_reasoning_effort" not in start["params"]["config"]


@pytest.mark.parametrize("case", ["effort_mismatch", "effort_missing"])
def test_unconfirmed_effort_leaves_recovery_link_without_opening(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    monkeypatch.setenv("CASE", case)
    result = run(workspace, "--effort", "xhigh")
    assert result.returncode != 0
    assert LINK in result.stdout or LINK in result.stderr
    assert not (workspace / "opened").exists()
    methods = [c["method"] for c in requests(workspace)]
    assert methods.count("thread/start") == 1
    assert "turn/start" not in methods


def test_invalid_effort_rejected_before_server(workspace: Path) -> None:
    result = run(workspace, "--effort", "invalid")
    assert result.returncode == 2
    assert "--effort" in result.stderr
    assert not (workspace / "requests").exists()


@pytest.mark.parametrize(
    "case", ["duplicate", "missing", "conflict", "personal", "named"]
)
def test_no_thread_for_ambiguous_or_incompatible_project(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
) -> None:
    monkeypatch.setenv("CASE", case)
    assert run(workspace).returncode == 1
    assert "thread/start" not in [call["method"] for call in requests(workspace)]
    assert not (workspace / "opened").exists()


@pytest.mark.parametrize(
    "case",
    [
        "mismatch",
        "reject",
        "failed_exit",
        "turn",
        "server_request",
        "history",
        "ephemeral",
        "sandbox",
    ],
)
def test_incomplete_handoff_never_opens_desktop(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
) -> None:
    monkeypatch.setenv("CASE", case)
    assert run(workspace).returncode == 1
    assert [c["method"] for c in requests(workspace)].count("thread/start") == 1
    assert not (workspace / "opened").exists()


def test_failed_opener_leaves_recovery_link(
    workspace: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CASE", "open_error")
    result = run(workspace)
    assert result.returncode == 1
    assert LINK in result.stdout


@pytest.mark.parametrize("enabled", [True, False])
def test_catalog_respects_effective_setting(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, enabled: bool
) -> None:
    monkeypatch.setenv("CASE", "catalog_on" if enabled else "catalog_off")
    result = run(workspace)
    assert result.returncode == 0, result.stderr
    calls = requests(workspace)
    config = calls[5]["params"]["config"]
    if enabled:
        assert config["features.skill_catalog_deltas"] is True
    else:
        assert set(config) == {"model_instructions_file", "sandbox_mode"}
    assert calls[7]["params"]["items"][0]["content"][0]["text"] == (
        "Configuration profile: architect"
    )


def test_empty_prompt_fails_before_starting_server(workspace: Path) -> None:
    (workspace.parent / "roles/prompts/architect.md").write_text("  \n")
    assert run(workspace).returncode == 1
    assert not (workspace / "requests").exists()


def test_check_does_not_create_thread(workspace: Path) -> None:
    result = run(workspace, "--check")
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("Architect — ")
    assert [c["method"] for c in requests(workspace)] == [
        "initialize",
        "initialized",
        "project/list",
        "project/list",
        "config/read",
    ]
    assert not (workspace / "opened").exists()


@pytest.mark.parametrize(
    "case", ["duplicate", "missing", "conflict", "personal", "named"]
)
def test_check_enforces_project_checks(
    workspace: Path, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    monkeypatch.setenv("CASE", case)
    assert run(workspace, "--check").returncode == 1
    assert "thread/start" not in [c["method"] for c in requests(workspace)]


def test_relative_engine_rejected_before_server(workspace: Path) -> None:
    assert run(workspace, "--engine", "codex").returncode == 1
    assert not (workspace / "requests").exists()


def test_shared_root_requires_a_matching_desktop_id(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("CASE", "duplicate")
    result = run(workspace, "--check")
    assert result.returncode == 1
    assert "--project-id" in result.stderr and '"right": "Skills"' in result.stderr
    assert run(workspace, "--project-id", "missing").returncode == 1
    assert run(workspace, "--project-id", "right", "--check").returncode == 0
    assert not any(c["method"] == "thread/start" for c in requests(workspace))
    assert run(workspace, "--project-id", "right").returncode == 0
    starts = [c for c in requests(workspace) if c["method"] == "thread/start"]
    assert [c["params"]["projectId"] for c in starts] == ["right"]


def test_project_id_cannot_redirect_to_another_root(workspace: Path) -> None:
    assert run(workspace, "--project-id", "wrong").returncode == 1
    assert not any(c["method"] == "thread/start" for c in requests(workspace))


def test_prompt_escape_rejected(workspace: Path) -> None:
    prompt = workspace.parent / "roles/prompts/architect.md"
    prompt.unlink()
    outside = workspace.parent / "outside.md"
    outside.write_text("outside")
    prompt.symlink_to(outside)
    assert run(workspace).returncode == 1
    assert not (workspace / "requests").exists()


def test_read_only_profile(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = workspace.parent / "roles/architect.config.toml"
    config.write_text(config.read_text().replace("workspace-write", "read-only"))
    monkeypatch.setenv("CASE", "readonly")
    result = run(workspace)
    assert result.returncode == 0, result.stderr
    assert (workspace / "opened").exists()
    assert requests(workspace)[5]["params"]["config"]["sandbox_mode"] == "read-only"
