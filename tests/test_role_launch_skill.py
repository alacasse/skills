"""Check published role instructions and launch recipes without real clients."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml


LAUNCH = Path(__file__).resolve().parents[1] / "skills/agent-role-launch"
ASSETS = LAUNCH.parent / "agent-role-setup/assets"


def role_text(name):
    return " ".join((ASSETS / f"{name}.md").read_text().split())


def test_shared_handoff_contract():
    """Check the published safeguards, not a model's compliance with them."""
    instructions = (LAUNCH / "SKILL.md").read_text()
    assert "Open empty by default" in instructions
    assert "explicitly asks" in instructions
    assert "Do not resend or relaunch" in instructions
    codex = (LAUNCH / "references/codex.md").read_text()
    assert "`send_message_to_thread` once" in codex
    assert "that launch's" in codex
    assert "manual handoff" in codex
    assert "another client or Cloud" in codex


def test_architect_coordination_scope_and_first_message():
    """Guard the published limits, without sending a message."""
    launch = " ".join((LAUNCH / "SKILL.md").read_text().split())
    assert "one task or for later covered tasks in this conversation" in launch
    assert "Verify creation and delivery separately" in launch
    assert "first task alone never authorizes follow-ups or supervision" in launch

    role = role_text("architect")
    authority = role.split("**Authority.**")[1].split("**Assignment.**")[0]
    for rule in (
        "direct, explicit user request here", "for that assignment only",
        "later covered tasks here without asking again", "permitted operations",
        "revocation, stop affected actions", "Monitoring alone permits no sends",
        "Neither coordination nor investigation authorizes implementation",
    ):
        assert rule in authority
    assert "monitor through verification during this turn" in role


def test_per_chat_launch_effort_instructions():
    role = role_text("architect")
    assert "`thinking` to `create_thread`" in role
    assert "including empty ones" in role
    assert "inherit the destination default" in role
    desktop = " ".join((LAUNCH / "references/codex.md").read_text().split())
    assert "`--effort=xhigh`" in desktop
    assert "Omit it by default" in desktop
    assert "pass the same value as `thinking`" in desktop


def test_architect_implementation_guidance_applies_across_clients():
    """Check the published instructions, not the quality of a model's plan."""
    common = role_text("architect").split("In Codex, default to separate ordinary chats")[0]
    design, recovery = common.split("## Investigate and recover")
    recovery, execution = recovery.split("## Artifacts and execution")
    assert "two faithful implementations could disagree on an essential outcome" in design
    assert "ask focused questions until it is resolved" in design
    assert "Defer assigning that part" in design
    assert "constraints and their sources" in recovery
    assert "revealing case and its original reference through handoffs" in recovery
    assert "what users or callers should observe" in execution
    assert "what would still count as failure" in execution
    assert "ordinary chats and relevant subagents through their leads" in execution
    assert "personally follow the motivating case through the integrated result" in execution
    assert "original request, references and explicitly approved scope changes" in execution
    assert "Claim success only for outcomes you established" in execution


def test_architect_decision_review_and_delivery_instructions():
    role = role_text("architect")
    for rule in (
        "independent opinion within existing permissions", "prefer a fresh reader",
        "Require the lead to obtain each one", "explicitly take over that specific review",
        "cover the final diff and material interactions", "obtain newly applicable reviews",
        "If a required review is missing, name it", "one delivery lead per shared checkout",
        "publication only as authorized", "remote branch contains the delivered commit",
    ):
        assert rule in role


def test_independent_opinion_and_continuation():
    brief = role_text("architect")
    assert "goal, binding decisions, constraints and evidence" in brief
    assert "preferences and prior recommendations until after the initial assessment" in brief
    common = brief.split("## Supervise separate conversations")[0]
    assert "qualify ambiguous IDs with their source and examined revision" in common
    assert "reassess affected conclusions" in common

    research = role_text("researcher")
    assert "assess the evidence before reading preferences or prior recommendations" in research
    assert "Disclose any framing already visible" in research
    assert "start from prior findings and their IDs" in research
    assert "Recheck decisive facts against their sources" in research
    assert "even when the sources are unchanged" in research
    assert "Cover every requested question" in research
    assert "Distinguish a new priority from new evidence" in research


def test_challenge_tracks_original_requirement_across_revisions():
    brief = role_text("architect").split("**Challenger:**")[1].split("**Experimenter:**")[0]
    challenge = role_text("challenger")
    for text in (brief, challenge):
        assert "original success criterion" in text
        assert "explicitly approved scope changes" in text
    assert "break a shared guarantee" in challenge
    assert "under the original IDs" in challenge
    assert "a fix, an approved scope change and an unmet requirement" in challenge
    assert "read-only for yourself and any subagents" in challenge


def test_trial_value_and_recovery_preserve_authority_limits():
    trial = role_text("experimenter")
    assert "a weak strategy could pass every case" in trial
    assert "a cheaper check or stopping" in trial
    assert "Only the user's direct, explicit request in this conversation" in trial
    assert "Only the primary Experimenter may execute" in trial
    recovery = trial.split("After interruption")[1].split("# Report and revisit")[0]
    assert "recheck authorization and isolation before any trial command" in recovery
    assert "what is still running and any partial effects" in recovery
    assert "Never retry on uncertainty" in recovery


def test_lesson_resumes_from_independent_reasoning():
    lesson = role_text("teacher")
    assert "last independent idea from hints or answers you supplied" in lesson
    assert "Honor any pause until they resume" in lesson
    assert "without restarting or quizzing" in lesson
    assert "check the reasoning against evidence" in lesson


def test_desktop_permissions_precede_launch_and_cover_setup_checks():
    """Verify the published tool contract, without executing a Desktop command."""
    guide = (LAUNCH / "references/codex.md").read_text()
    desktop, cloud = guide.split("## Codex Cloud")
    heading = "Launcher permissions"
    checks, steps = desktop.split(f"### {heading}")
    permissions, launch = steps.split("### Run the launcher")
    assert all(token in checks for token in ("CODEX_THREAD_ID", "--engine", "trusted"))
    policy = " ".join(permissions.split())
    escalation = 'sandbox_permissions="require_escalated"'
    for token in (
        "first launcher call", "workspace-write", "read-only", "CODEX_HOME", "--check",
        escalation, "justification", "Omit `prefix_rule`", "forbidden", "denied",
        "Run action if configured",
    ):
        assert token in policy
    assert "--project-id" in launch and "before creation" in launch
    assert "require_escalated" not in cloud
    assert "require_escalated" not in (LAUNCH / "references/clients.md").read_text()

    setup = (LAUNCH.parent / "agent-role-setup/references/codex.md").read_text()
    verification = setup.split("## Install and verify")[1].split("\n## ")[0]
    for token in (
        "agent-role-launch", "references/codex.md", heading, "CODEX_THREAD_ID", "--check",
        escalation, "justification", "Omit `prefix_rule`",
    ):
        assert token in verification


def test_default_prompt_targets_published_skill():
    _, header, _ = (LAUNCH / "SKILL.md").read_text().split("---\n", 2)
    name = yaml.safe_load(header)["name"]
    assert name == LAUNCH.name
    interface = yaml.safe_load((LAUNCH / "agents/openai.yaml").read_text())["interface"]
    assert re.findall(r"\$([a-z0-9-]+)", interface["default_prompt"]) == [name]


def test_launch_procedures_are_reachable():
    instructions = (LAUNCH / "SKILL.md").read_text()
    links = re.findall(r"\]\((references/[^)#]+)(?:#[^)]*)?\)", instructions)
    guides = {LAUNCH / link for link in links}
    assert {LAUNCH / "references" / name for name in ("clients.md", "codex.md")} <= guides
    for guide in guides:
        assert guide.read_text().strip()


@pytest.mark.parametrize("task", ["", "Check user's cache\n$(touch UNWANTED) * $HOME"])
@pytest.mark.parametrize(
    "section, binary, args",
    [
        ("Codex CLI", "codex", ["--profile", "api-review"]),
        ("Claude Code", "claude", ["--system-prompt-file", "role file.md", "--name=API Review"]),
        ("Antigravity", "agy", ["--agent", "api-review"]),
        ("Gemini CLI", "gemini", []),
    ],
)
def test_cli_recipe_preserves_role_and_optional_task(tmp_path, task, section, binary, args):
    guide = (LAUNCH / "references/clients.md").read_text()
    body = guide.split(f"## {section}\n", 1)[1].split("\n## ", 1)[0]
    (command,) = re.findall(r"```sh\n([^`]+)```", body)
    stub = tmp_path / binary
    stub.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "print(json.dumps([sys.argv[1:], os.getenv('GEMINI_SYSTEM_MD')]))\n"
    )
    stub.chmod(0o700)
    result = subprocess.run(
        ["/bin/sh", "-c", command],
        cwd=tmp_path,
        env={
            "PATH": str(tmp_path),
            "file": "role file.md",
            "role": "api-review",
            "title": "API Review",
            "task": task,
        },
        check=True,
        capture_output=True,
        text=True,
    )
    argv, system_file = json.loads(result.stdout)
    flag = ["-i"] if binary in {"gemini", "agy"} else []
    assert argv == args + (flag + [task] if task else [])
    assert system_file == ("role file.md" if binary == "gemini" else None)
    assert not (tmp_path / "UNWANTED").exists()
