# Dispatch an independent application review

Start a fresh editorial reviewer in the current host with access to the application files and rendered pages. In Codex, prefer `agent_type="writing_reviewer"` when the role is available. Otherwise use `agent_type="default"` with the editorial brief below. Set `fork_turns="none"` for either role when exposed. On another host, use its equivalent fresh-context task. Give the reader a read-only assignment. Start a new agent even if a writer or factual reviewer from an earlier stage is still available.

Build the assignment from the current files. A brief can be as short as:

> You are the assigned editorial reviewer. Read the installed application-review skill at <absolute SKILL.md path> and perform the review yourself. Review <requested documents> for <target> in <language>. Sources: <complete posting or recruiter brief>, <research note and supporting sources>, <full career record, latest corrections and source paths>. Candidate instructions: <explicit constraints and choices>. Documents: <exact editable drafts, PDFs or page images and any requested letter export>. Return your verdict here. Keep the files read-only.

Include only the documents relevant to the request or needed as comparison. Resolve paths for the reader and identify which file is the version being reviewed. Pass the candidate's decisions from the application status as needed. Keep the drafting conversation, writers' justifications, suspected defects and earlier verdicts out of the initial brief.

Wait for the reader's actual reply before reporting an independent review. If fresh-context delegation is unavailable or fails, perform the editorial read locally and disclose the limitation and any unchecked artifacts. Identify the review as local in that case.
