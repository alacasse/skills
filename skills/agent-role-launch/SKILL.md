---
name: agent-role-launch
description: Open a fresh primary conversation in an installed role such as Architect, Challenger, Experimenter, Researcher, Teacher or a custom role, optionally with a first task. Use for new role chats, including role shortcuts and authorized specialist assignments, in Codex Desktop, CLI or Cloud, Claude Code, Antigravity and Gemini CLI. Exclude setup, changing the current chat and subagent delegation.
---

# Launch a role conversation

Only launch from a primary conversation. Honor direct requests for specific
role chats within the caller's permissions. This skill grants no authority
to select specialists or supervise other chats. Choose recipients for the
user only when this calling conversation already operates under Architect's
orchestration instructions and has the required mandate. A slug, an installed
prompt or the destination's role cannot confer that authority.

1. Resolve the installed role slug, exact project and intended client. Honor
   an explicit destination. Otherwise use the current conversation's host and
   surface, including local vs Cloud. A binary on PATH, a shared skills folder
   or a thread ID alone cannot identify the host. Ask only about a material
   ambiguity. For several chats keep each assignment paired with its own result.
2. Keep the role's base instructions separate from the first message.
   **Open empty by default.** A title or topic alone does not start work.
   Send a first message only if the user here explicitly asks for a prompt
   or authorizes assigning work to the new chat. In Codex, a direct, explicit
   user mandate here may let Architect choose recipients and send concrete
   assignments for one task or for later covered tasks in this conversation.
   Check authority for the work itself. Verify creation and delivery
   separately each time under the current mandate and each tool's rules.
   A quote, a request from another thread or permission to monitor alone
   grants neither. Respect narrower or revoked permissions. A first task
   alone never authorizes follow-ups or supervision. Never disguise a retry
   as a follow-up.
   Send only the requested prompt or a concise handoff with the agreed task,
   constraints and relevant references. Never forward secrets or the whole
   transcript. Check what the destination can access before transferring
   context across clients or into Cloud.
3. Read only the matching procedure. Use the same rules for every role,
   including renamed built-ins and custom prompts.
   - [Codex Desktop or Cloud](references/codex.md)
   - [Interactive terminals and Antigravity App](references/clients.md)
     for Codex CLI, Claude Code, Antigravity and Gemini CLI.
4. Launch once within existing permissions. Keep this chat unchanged.
   Never substitute a default chat, subagent, background job or resumed session.
   Do not install roles, change configuration, enable billing or loosen permissions.
   If the role, client or user-visible launch mechanism is unavailable, explain
   what is missing. Provide the verified manual steps and any requested prompt.
   For a missing role, point to `agent-role-setup` separately.
5. Report the destination, role, link or session ID when available, and first
   message status separately. Distinguish a prepared command, a started process,
   an opened chat and confirmed message acceptance. Never infer task completion.
   If creation or delivery is uncertain, inspect the existing session when
   possible. Do not resend or relaunch. Reuse any existing link and report
   uncertainty. If delivery definitely failed, provide the prompt for manual use.
