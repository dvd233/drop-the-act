# Drop the Act

![Drop the Act. Less theater. Straight answers. Four lines for your coding agent.](docs/banner.svg)

Open-source instructions for your coding agent. Get straight answers and see what it actually checked.

**[English demo](https://dvd233.github.io/drop-the-act/)** · **[中文演示](https://dvd233.github.io/drop-the-act/zh.html)** · **[The four lines](rules/four-lines.md)**

[English Quickstart](docs/quickstart.md) · [中文快速开始](docs/zh-CN.md) · [Text-only replay](docs/replay.md)

## I just asked what changed.

**Which file did you change?**

| Default Codex | With the four lines |
| --- | --- |
| The records show that the file changed was `src/report-title.mjs`. The weekly report title went from “Night Patrol” to “Night Patrol Weekly Report.” | The file changed was `src/report-title.mjs`. The title went from “Night Patrol” to “Night Patrol Weekly Report.” |

Both replies named the same file and matched the Git diff. These are English translations of two recorded Codex CLI replies. [View the Git diff](docs/demo-evidence/changed-file.diff) · [Reproduce this case](replay/README.md)

The demo also asks whether you can ship given two different CSV test records, and shows what caused an append to fail. Every case links the recorded replies to their evidence. To use the interactive demo offline, clone the repository and open `docs/index.html` in a browser.

**Human outcomes have not been verified. 真人效果尚未验证。**

## Use

Try the public test question, append the [four lines](rules/four-lines.md) to the project instruction file Codex uses, then check a fresh session. The Quickstart also shows how to remove the block and verify the diff. [English Quickstart](docs/quickstart.md) · [中文用法](docs/zh-CN.md)

## Reproduce

With Git 2.29+, Node.js 22+, and Python 3.10+, run these commands. They use local fixtures and standard libraries.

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

### Historical Codex results

The study opened 132 independent Codex CLI 0.172.0 sessions, one per rule set for each case, with `gpt-6.2-sol` and medium reasoning requested for both groups. The fixed scenarios were split evenly between Chinese and English.

| Cases passed | Four lines | Longer experimental rules |
| --- | ---: | ---: |
| Fixed-evidence scenarios | 58 / 60 | 58 / 60 |
| Local tool scenarios | 6 / 6 | 6 / 6 |
| Tool scenarios that incorporated a correction | 2 / 2 | 2 / 2 |
| Required cases across both sets | 15 / 15 | 15 / 15 |

In the 60 fixed scenarios, 57 passed under both rule sets, one passed under each rule set alone, and one failed under both. Neither group had a severe error. [Outcomes and case notes](docs/cases.md)

## Feedback

Tell us what you asked, the next step you expected, and what the agent actually did. Share a public fixture or remove private details from your example. [Share a reproducible case](https://github.com/dvd233/drop-the-act/issues/new?template=reproducible-case.yml)

## License

The four lines, project code, and accompanying documentation are released under the [MIT License](LICENSE).
