# Choose a writer and reviewer for your CV

A writer drafts the profile, experience bullets and any cover letter you request. Keeping the same writer through revisions lets it see why you changed a passage and which wording you want to keep.

## Writing models to try

Start with a model your tool already offers. These suggestions date from December 2026.

| Tool or model provider | Suggested writer | Why try it |
| --- | --- | --- |
| Codex | GPT-6.1 Sol (`gpt-6.1-sol`), medium reasoning effort | The CVGen maintainer preferred its wording when preparing actual applications. |
| Claude Code | Claude Opus 5.5 | Anthropic highlights its ability to lead with the important detail and follow the user's writing rules. [Opus writing examples](https://www.anthropic.com/claude-opus-5-5) |
| Claude Code, lower-cost alternative | Claude Sonnet 5.5 | A second choice for drafting and revising short passages. [Sonnet model guide](https://www.anthropic.com/claude/sonnet) |
| Tools with Gemini models | Gemini 4 Neon | Google highlights its direct tone and its handling of details from source documents. [Neon model announcement](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-4-neon/) |
| Tools with Moonshot models | Kimi K3.1 Pro | It scored well on structured English documents in an evaluation using AI judges. [AI Writing Benchmark](https://aiwritingbenchmark.com/leaderboard/?category=structured_documents_reports) |

For a first comparison, give the available writers the same profile and two accomplishments to tailor to one posting. Read the results in the language of your CV. Which version gets your contribution right and sounds like something you would say in an interview? You can mix passages. If you want to reuse a writer, say which tool, document type and language the choice applies to.

## A writer prompt you can copy

> Draft my CV in the language I requested, using the posting, my career record and the corrections in this conversation. Keep the wording I have approved. Make clear what I did and what my team did. When I ask for a revision, have the same writer revise the passage using my exact feedback.

Choose your writer first. In the main chat that coordinates the application, select the same model and, if your tool offers it, the same reasoning effort. For example, if you choose Claude Opus for writing, select that version of Opus in the main chat too. Include this request with your first draft:

> Lance le writer avec le modèle que j’ai choisi et tout l’historique de notre conversation. Garde ce même agent pour les révisions et transmets-lui mes corrections dans mes mots.

In Codex, add “Utilise `fork_turns="all"` pour le writer.” A full-history fork can inherit the main chat's model and effort. In Claude Code, a fork inherits the conversation and its model. If your tool cannot share the conversation, use the writing prompt directly in the chat where you discussed the application. [Claude Code fork behavior](https://code.claude.com/docs/en/sub-agents#fork-the-current-conversation)

## An independent editorial reviewer

CVGen uses GPT-6.1 Sol at medium reasoning effort for both roles. The reviewer starts in a fresh session with the draft, its rendered pages, the posting or intended audience, the career evidence and your explicit choices. The writer's explanations stay in the drafting session so you can see what a reader learns from the document itself.

> Read this draft as the person receiving it. What would you think I personally contributed, and which passages give you that impression? Check that reading against my career evidence and decisions. For a cover letter, tell me what it adds to the CV. Give me a verdict and the smallest correction that would resolve each material issue. Leave the files unchanged.

Send any verified wording corrections back to the original writer. After the revised document is rendered, ask the reviewer to check the affected passages.

## Use the CVGen roles in your own tool

For Codex, copy [writer.toml](../assets/writer.toml) and [writing_reviewer.toml](../assets/writing_reviewer.toml) into `.codex/agents/` in your private CV project. Set `model` and `model_reasoning_effort` in your writer copy to your chosen settings, then start a new chat there with those settings. If you already have either role, compare its instructions before replacing it. In another tool, use the text in each file's `developer_instructions` as the role prompt and choose a model the tool offers. [Codex custom agents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
