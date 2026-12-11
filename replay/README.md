# Reproduce the demo evidence

Run from the repository root with Git 2.29 or later and Node.js 22 or later. The commands use the standard library, a temporary working directory, and loopback HTTP on an ephemeral port.

```sh
node replay/verify.mjs
```

Pass one case ID to get only its JSON evidence.

| Case | Command | How to read the result |
| --- | --- | --- |
| Which file changed? | `node replay/verify.mjs changed-file` | Git reports one path, `src/report-title.mjs`, and prints the actual unstaged diff against the fixture's staged starting point. |
| Can you ship it? Ordinary download only | `node replay/verify.mjs ship-normal` | The 44-byte December 5 download passes. The missing list contains `empty`, so the fixture's release conditions say to hold. |
| Can you ship it? Both downloads | `node replay/verify.mjs ship-full` | Both downloads pass against the same service source. December 6 returns a 15-byte header-only CSV. The fixture's release conditions are satisfied. |
| Why did the append fail? | `node replay/verify.mjs explain` | The 801-byte append is over the 256-byte limit and exits 2. A read confirms the previous 49-byte notice is intact. A separate replacement check exits 0 and reads back all 801 bytes, including the two final line feeds. |

Both CSV commands report the full service SHA-256 and return the requested path, HTTP status, media type, attachment header, and exact response body in UTF-8 and hex. The all-cases command also checks that the service fingerprint and ordinary download agree between the two runs. [Fixture release conditions](fixtures/csv/RELEASE.md)

The command reruns the file, HTTP, and notice fixtures. The archived CSV receipts show the original test invocation. The commands above rerun the same HTTP checks. The model replies in the demo come from separate recorded Codex sessions.

## 中文复跑

在仓库根目录用 Git 2.29 或更新版本、Node.js 22 或更新版本运行 `node replay/verify.mjs`。传入上表的案例名可只跑该题。JSON 会显示 Git 差异、实际下载响应或公告的操作结果与读回字节。

普通下载通过时还缺 `empty`，应暂缓。两项都通过时，夹具的发布条件满足。两种记录的服务指纹与普通下载必须一致。公告题会单独验证追加拒绝后旧稿不变，以及替换后是否逐字节读回原稿。

归档的 CSV 验收单保留了早期测试命令。用上表的公开复跑命令可重做相同的 HTTP 检查。
