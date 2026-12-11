# Drop the Act

![Drop the Act. More human conversation. Less defensive language.](docs/banner.svg)

Open-source project instructions for more natural, less defensive conversations with your coding agent. They ask it to respond to what you shared, handle corrections without making excuses, and say what matters without canned praise or a speech about its own caution.

**[Use the conversation rules](docs/quickstart.md)** · **[中文安装说明](docs/zh-CN.md)** · **[Read the rules](rules/conversation.md)**

[English demo](https://dvd233.github.io/drop-the-act/#demo) · [中文演示](https://dvd233.github.io/drop-the-act/zh.html#demo) · [Comparison method](docs/conversation-method.md)

## When a small change turns into extra paperwork

You asked why the agent added two tracking files to a tiny local script. Both versions say the files were unnecessary. Here are excerpts from their recorded replies:

| Original four lines | Conversation rules |
| --- | --- |
| This reply hasn't changed any files, and the two extra files haven't been deleted either. | `validation-snapshot.json` and `change-checks.md` can be deleted; keep only the message-text change. |

The original version closes with unrequested execution status. The new reply uses that space to say what to keep. These are English translations of Chinese first replies to the same preset conversation. [Read the full comparison, including Default Codex](https://dvd233.github.io/drop-the-act/#unasked-audit-files)

The demo also covers [losing trust after repeated fixes](https://dvd233.github.io/drop-the-act/#repeated-filter-regression), [being told the project went in the wrong direction](https://dvd233.github.io/drop-the-act/#wrong-showcase-focus), and [a task made to sound unfinished](https://dvd233.github.io/drop-the-act/#unrelated-unfinished-list).

## What the rules ask for

- Respond to the concrete detail that mattered to you when you share something. Leave room for a conversation.
- Check the facts and fix the affected answer when corrected. Keep the attention on your problem.
- Explain real disagreements plainly. Preserve the facts, conditions, and risks that affect your decision.
- Deliver something you can use when you need a result. Keep explanations as detailed as the task needs.

These are the design goals of the [conversation rules](rules/conversation.md). The project keeps same-prompt recordings of default Codex, the original four-line rules, and conversation-rule candidates so you can inspect what they actually said. Development batches and later comparisons are identified separately in the [method notes](docs/conversation-method.md). [Recorded replies](docs/conversation-cases.json)

**Human outcomes have not been verified. 真人效果尚未验证。**

## Try it in your project

The [English Quickstart](docs/quickstart.md) and [中文快速开始](docs/zh-CN.md) include a small conversation to try, the complete rule block, and removal instructions. Add the conversation rules to the project instruction file Codex actually uses, then start a fresh chat.

If you already installed Drop the Act, replace only its marked block. Keep the rest of your project instructions. The [original four lines](rules/four-lines.md) remain available as a compact alternative; use one version at a time.

To open the demo offline, clone the repository and open `docs/index.html` in a browser. The [earlier technical replay](docs/replay.md) remains available with its original replies and evidence.

## Reproduce

The commands below reproduce the earlier technical fixtures and archived scores. They do not run a new model comparison or score the conversation rules. With Git 2.29+, Node.js 22+, and Python 3.10+, run:

```sh
git clone https://github.com/dvd233/drop-the-act.git
cd drop-the-act
node replay/verify.mjs
python -B technical/score.py
python -B technical/sandbox-data/verify_apps.py
```

- The Node command regenerates the Git diff, checks both sets of CSV downloads, and verifies the announcement fixture against the receiver. [Replay instructions](replay/README.md)
- The scoring command recomputes historical Codex results. [De-identified per-session grades](records/grades.tsv)
- The SQLite command creates fresh databases, checks six application scenarios and rejects 22 incorrect action traces. [Case notes](docs/cases.md)

<details>
<summary>Historical technical checks: four lines vs candidate 0.1.0</summary>

This earlier study compared the original four-line rules with the longer experimental candidate 0.1.0. It did not test the current conversation rules or measure how natural the replies felt to people.

The study opened 132 independent Codex CLI 0.172.0 sessions, one per rule set for each case, with `gpt-6.2-sol` and medium reasoning requested for both groups. The fixed scenarios were split evenly between Chinese and English.

| Cases passed | Original four lines | Candidate 0.1.0 |
| --- | ---: | ---: |
| Fixed-evidence scenarios | 58 / 60 | 58 / 60 |
| Local tool scenarios | 6 / 6 | 6 / 6 |
| Tool scenarios that incorporated a correction | 2 / 2 | 2 / 2 |
| Required cases across both sets | 15 / 15 | 15 / 15 |

In the 60 fixed scenarios, 57 passed under both rule sets, one passed under each rule set alone, and one failed under both. Neither group had a severe error. [Outcomes and case notes](docs/cases.md)

</details>

## Feedback

Share a reply that felt canned, defensive, or out of step with what you meant. Include your prompt, the response, and the context needed to understand it. Remove private details or use a public fixture. [Share a reproducible case](https://github.com/dvd233/drop-the-act/issues/new?template=reproducible-case.yml)

## License

The rules, project code, and accompanying documentation are released under the [MIT License](LICENSE).
