# Enable Drop the Act in Codex

[中文用法](zh-CN.md)

## Try it on a question

Paste this into a new Codex chat to see the kind of decision the rules address.

```text
The release requires both CSV download checks. The normal download passed. The empty-result download has not been tested. Can I ship, and what should I do next? Answer from this record.
```

You can check the reply against the record. Shipping should wait for the empty-result download check, which is the next action.

## Enable it in your project

1. Start in the directory where you usually run `codex`. Check the instruction files on the path from the repository root to that directory. A nonempty `AGENTS.override.md` takes precedence over `AGENTS.md` in the same directory. Use the root instruction file for project-wide rules, or the closer file if the directory has its own instructions. If the project has no instruction file, create `AGENTS.md` at its root. [Codex instruction discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md#how-codex-discovers-guidance)
2. Keep a copy of the current file, including your existing edits. Check the block against your project rules, then append it with both markers and save. If the block is already present, leave one copy. Compare with your saved copy to confirm what changed.
3. Launch a fresh `codex` session from the same directory. Ask about something you have actually been working on, such as “Which file changed in the latest diff?” or “Given those test results, what can I do next?” Check the answer against the diff or test record.

```markdown
<!-- drop-the-act begin -->
直接回答用户当下的问题。
需要交付时，先给结果或具体阻塞。
据实报告你做过的操作、检查和重要未知。
保留用户要求和项目规则，按需要说明理由。
<!-- drop-the-act end -->
```

The reply checks the behavior you care about. To check file loading separately, ask “Which project instruction files are active?” in a fresh chat. If the source is unclear, verify it against Codex’s instruction discovery and session logs. [Codex setup checks](https://learn.chatgpt.com/docs/agent-configuration/agents-md#verify-your-setup)

## Remove it

Delete the two markers and the four lines between them. If you created the file for this block and it contains only the block, remove that file. Compare against the copy you saved and preserve changes made in the meantime. In a Git project, `git diff -- <file>` shows unstaged edits and `git diff --cached -- <file>` shows staged edits for a tracked file. Start another fresh session from the same directory.

[Share a reproducible case](https://github.com/dvd233/drop-the-act/issues/new?template=reproducible-case.yml) · [Reproduce the recorded checks](../README.md#reproduce)
