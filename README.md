# 初光 First Light｜市場重點晨報（原名：三庫合一晨報）

每天台北 08:30，把三個站的最新一期合成一頁：
[投顧知識庫](https://gundamnboy.github.io/advisory-rewrite/)、
[Podcast 摘譯](https://gundamnboy.github.io/podcast-knowledge-digest/)、
[每日五圖](https://gundamnboy.github.io/chart-of-the-day/)。

網站：https://gundamnboy.github.io/morning-brief/

| 檔案 | 用途 |
|---|---|
| `AGENT_BRIEF.md` | 每日執行規格（排程的正本） |
| `prepare.py` | 取數：把三站壓成一份有編號的可引用清單 |
| `check.py` | 發布前檢查：格式、編號存在、證據數字有出處 |
| `make_index.py` | 依編號補連結與圖片，重建 `data/index.json` |
| `index.html` | 網站外殼（站色青綠 `#2ec4b6`，KB 設計系統 v1） |
| `data/YYYY-MM-DD.json` | 每天一期，發布後不改 |

在本機試跑：

```bash
python3 prepare.py --date 2026-12-02 --src /tmp/mb-src --out work
python3 check.py data/2026-12-02.json --digest work/digest.json
python3 make_index.py data/2026-12-02.json --digest work/digest.json
```
