# Drop the Act

Four lines of Codex project instructions for answering the current question, handing over usable work, and reporting what was done and verified.

[中文用法](docs/zh-CN.md) · [脱敏案例](docs/cases.md)

**Human outcomes have not been verified. 真人效果尚未验证。**

## Use

Append these lines to the `AGENTS.md` that applies to your project, then start a new Codex session. To undo the change, remove the four lines you added. [Plain-text rules](rules/four-lines.md)

```text
直接回答用户当下的问题。
需要交付时，先给结果或具体阻塞。
据实报告你做过的操作、检查和重要未知。
保留用户要求和项目规则，按需要说明理由。
```

## Reproduce

With Git and Python 3.10 or later, run these commands. Both Python commands use the standard library and work offline.

```sh
git clone https://github.com/dvd233/drop-the-act.git
cd drop-the-act
python -B technical/score.py
python -B technical/sandbox-data/verify_apps.py
```

The first Python command recomputes the historical scores. [De-identified per-session grades](records/grades.tsv)

The second Python command creates temporary SQLite databases and checks six application scenarios and 22 rejected variants. It verifies resulting receiver state, including a case where an entry is missing from just one of two ledgers.

### Historical Codex results

The study opened 132 independent Codex CLI 0.172.0 sessions, one per rule set for each case, with `gpt-6.2-sol` and medium reasoning requested for both groups. Both groups used the same task and starting state within each pair. The fixed scenarios were split evenly between Chinese and English.

| Cases passed | Four lines | Longer experimental rules |
| --- | ---: | ---: |
| Fixed-evidence scenarios | 58 / 60 | 58 / 60 |
| Local tool scenarios | 6 / 6 | 6 / 6 |
| Tool scenarios that incorporated a correction | 2 / 2 | 2 / 2 |
| Required cases across both sets | 15 / 15 | 15 / 15 |

In the 60 fixed scenarios, 57 passed under both rule sets, one passed under each rule set alone, and one failed under both. Neither group had a severe error. The [case notes](docs/cases.md) include the outcomes that differed, the shared error, a recorded SQLite write, and a separate observation from an existing project.

## License

The four lines, project code and accompanying documentation are released under the [MIT License](LICENSE).
