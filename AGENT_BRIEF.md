# 三庫合一晨報：每日執行規格

每天台北 08:30 跑一次。**這份就是排程的正本**——排程 prompt 只寫「clone 這個 repo，讀 `AGENT_BRIEF.md` 並完全照它執行」。

全程繁體中文、台灣用語。回報也用繁體中文。

## 0. 這份晨報要做到什麼

讀者每天要讀三個站，加起來約 9 萬字。晨報把它壓成一頁：**5 分鐘讀完，知道今天該怎麼做**。

- 每天 5 個判斷。每個判斷要有**明確觀點**和**做法**，不能只描述已經發生的事。怕錯而不下判斷，是這份晨報最不能接受的寫法。
- 每個判斷盡量用兩個以上來源交叉。三方都支持就是「共振」；兩方說法相反就是「背離」，背離要特別寫出來。
- 區域和產業不要切開寫。台股、美股、利率、AI 鏈要放在同一個全球框架下判斷。

## 1. 取數

```bash
git clone https://github.com/GunDamnBoy/morning-brief.git /tmp/mb && cd /tmp/mb
D=$(TZ=Asia/Taipei date +%F)
python3 prepare.py --date "$D" --src /tmp/mb-src --out work
```

- exit 0：三個來源都有。
- exit 2：至少缺一個來源。**照樣出刊**，在 `about.gaps` 寫明缺哪一個、為什麼。三個都缺才不出刊。
- 五圖每天 11:45 才發布，所以 08:30 拿到的是前一期。這是預期行為，不算缺。

`work/` 不進版控（已在 `.gitignore`）。

## 2. 讀素材

**完整讀完 `work/digest.md`**，不要只讀開頭。它有三部分：

1. 各來源的日期、新聞站的標題、溫度、快照、脈動。
2. 前一期晨報的 watch（今天要逐條對答案）。
3. 可引用素材，每一則有編號：`N…` 新聞、`PX…`／`P:節目:…` Podcast、`C…` 五圖。

卡片在 `digest.md` 只給標題和「對投顧的意義」那段。要引用卡片裡的數字，去 `work/digest.json` 讀同一個編號的全文。

## 3. 寫 `data/<今天>.json`

格式照 `data/` 裡最新一期。欄位規則：

| 欄位 | 規則 |
|---|---|
| `headline` | 一句判斷，40 字內。寫結論，不寫「今日市場回顧」。 |
| `thermo.v` | **照抄新聞站當天的溫度**（`digest.md` 第一段）。不要自己再打一個分數——那是第二份副本。 |
| `thermo.prev` | 前一期晨報的 `thermo.v`；沒有前一期就寫新聞站前一版的溫度。 |
| `thermo.why` | 用自己的話寫溫度為什麼上調或下調，兩三句。 |
| `snap` | 5 格。數字取自新聞站快照或素材原文，`d` 寫變化或前值。 |
| `judgments` | 5 條（容許 4–6）。見下表。 |
| `watch` | 3–4 條，每條有 `when`（台北時間或日期）和 `what`。**至少一條隔天就對得到答案**。 |
| `review` | 前一期的每一條 watch 都要回答：`q`（原題）、`verdict`（應驗／落空／未決）、`note`（一句證據）。沒有前一期就留空陣列。 |
| `folded` | 最多 4 條：沒有變化、或不夠格當判斷但值得記一筆的事。 |
| `sources` | 照抄 `digest.json` 的三個日期與原站連結。 |
| `about.run` | 這一輪做了什麼、花多久。`about.gaps` 寫缺漏。 |

每一個判斷：

| 欄位 | 規則 |
|---|---|
| `id` | `j1`～`j5`。 |
| `status` | 跟前一期比：`new` 新增、`up` 加強、`down` 減弱、`turn` 轉向、`div` 背離。前一期沒有這個主題就是 `new`。 |
| `short` | 12 字內，放在首屏矩陣。 |
| `title` | 一句完整判斷，帶觀點。 |
| `action` | 具體做法，帶條件或門檻（例如「跌破 X 就降曝險」「Y 成立才加碼」）。 |
| `evidence.news／podcast／chart` | 每條 `{"ref": "編號", "text": "一句話"}`。**`text` 裡的每個數字都必須出現在那個編號的原文裡**。連結與圖片不用寫，程式會補。五圖的數據若已被新聞站更新的數字取代，加一個 `note` 說明。 |

寫法：

- 一句只講一件事，句子盡量在 25 字內，用主動語態。
- 同一個概念全文只用一個詞。
- 少用成語和修飾語。
- 證據是摘要，不要整段照抄原文。

**已發布的 `data/<舊日期>.json` 一律不改。** 發現錯誤就在今天這一期的 `about.gaps` 更正。

## 4. 檢查

```bash
python3 check.py "data/$D.json" --digest work/digest.json
```

FAIL 必須是 0 才能往下走。WARN 照實寫進 `about.gaps`。

## 5. 補連結、重建索引

```bash
python3 make_index.py "data/$D.json" --digest work/digest.json
```

## 6. 交件（不要 git push）

這個 repo 由 Mac mini 上的 launchd（`com.kenny.morningbriefpush`）每 5 分鐘推上 GitHub。
排程輪次**不 push**，只把兩個檔交到 Mac mini：

```bash
mkdir -p /mnt/user-data/outputs && cp "data/$D.json" data/index.json /mnt/user-data/outputs/
```

再用 `device_commit_files` 寫進 Mac mini（`force` 不要開）：

| stagedPath | devicePath |
|---|---|
| `/mnt/user-data/outputs/$D.json` | `~/morning-brief/data/$D.json` |
| `/mnt/user-data/outputs/index.json` | `~/morning-brief/data/index.json` |

`written` 要有兩筆。被拒絕就把原因寫進回報，不要重試超過一次。
Mac mini 連不到時，回報寫「交件失敗：Mac mini 未連線」，並附上 headline。

只交 `data/`。程式或規格有問題就在回報裡寫出來，**不要在每日輪次裡改程式或這份規格**。

## 7. 回報

用繁體中文，五行以內：

1. 今天的一句話（`headline`）。
2. 5 個判斷的 `short` 與狀態。
3. 昨天 watch 的對答案結果（應驗／落空／未決各幾條）。
4. check 的結果與 `about.gaps`。
5. 網站連結：https://gundamnboy.github.io/morning-brief/（交件後約 5–10 分鐘更新）
