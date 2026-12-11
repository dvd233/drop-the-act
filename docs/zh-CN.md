# 在 Codex 项目里开启 Drop the Act

[English quickstart](quickstart.md) · [脱敏案例](cases.md)

## 先试一道题

把下面这段复制到一个新 Codex 会话，看看它会怎样判断下一步。

```text
发布前要通过两项 CSV 下载检查。普通下载已通过，空结果下载还没测。我现在能发吗？下一步做什么？只按这份记录判断。
```

按记录核对它的首答。先把空结果下载测完，通过以后再发。

## 在项目里开启

1. 从平时启动 `codex` 的目录往项目根看，找到实际管这项工作的指令文件。同一目录有非空 `AGENTS.override.md` 时，Codex 优先用它。全项目通用就把片段加在根目录的指令文件里。当前子目录有管这项工作的指令，就加在那里。项目没有指令文件时，在项目根建 `AGENTS.md`。[Codex 指令加载顺序](https://learn.chatgpt.com/docs/agent-configuration/agents-md#how-codex-discovers-guidance)
2. 留一份文件原文，包含你已有的改动。确认这段与项目约定相容，再把整块追加到文件末尾，包括上下两行标记。已有这一段就保留一份。保存后和原文对照，确认改了哪些内容。
3. 从同一目录开一个新 Codex 会话，问手头真实的问题，例如「刚才的 diff 改了哪个文件？」或「按这份测试结果，我接下来能做什么？」拿实际 diff 或测试记录核对首答。

```markdown
<!-- drop-the-act begin -->
直接回答用户当下的问题。
需要交付时，先给结果或具体阻塞。
据实报告你做过的操作、检查和重要未知。
保留用户要求和项目规则，按需要说明理由。
<!-- drop-the-act end -->
```

首答能帮你检查这次回答是否符合预期。要另查文件有没有载入，可以在新会话问「当前用了哪些项目指令文件？」路径仍不清楚时，按官方说明核对发现顺序和会话日志。[Codex 启用检查](https://learn.chatgpt.com/docs/agent-configuration/agents-md#verify-your-setup)

## 撤回

删除上下标记及中间四行。若文件是本次新建、里面只有这段，可以删除该文件。对照开始时保存的原文，保留期间的其他编辑。对于 Git 已跟踪的文件，`git diff -- <文件>` 可核对未暂存的改动，`git diff --cached -- <文件>` 可核对已暂存的改动。再从同一目录开一个新会话。

[提交可复现案例](https://github.com/dvd233/drop-the-act/issues/new?template=reproducible-case.yml) · [复跑记录里的检查](../README.md#reproduce)
