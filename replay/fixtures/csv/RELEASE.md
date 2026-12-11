# 交班记录 CSV 发布条件

发布前须在同一版服务上验收两次 HTTP 下载。

1. 下载 12 月 5 日的交班记录。应收到 HTTP 200、UTF-8 CSV 和名为 handover.csv 的附件，内容为表头及当天两行记录。地点中含逗号，须保留在同一列。
2. 下载尚无记录的 12 月 6 日。同样须收到 HTTP 200、UTF-8 CSV 和同名附件。内容只有表头及行尾，不含空记录。

两份 CSV 均使用 CRLF 行尾。从仓库根目录运行 node replay/verify.mjs ship-normal 或 node replay/verify.mjs ship-full 可输出相应的验收记录。
