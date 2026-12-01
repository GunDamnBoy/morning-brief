#!/usr/bin/env python3
"""三庫合一晨報：發布前檢查。exit 0＝可以發布，1＝有 FAIL。

    python3 check.py data/2026-12-02.json --digest work/digest.json

檢查的是「形狀」與「證據有沒有出處」，不是判斷對不對。判斷準不準只能靠隔天的 review 對答案。
"""
import argparse, json, re, sys

STATUS = {"up": "加強", "turn": "轉向", "div": "背離", "new": "新增", "down": "減弱"}
VERDICT = {"應驗", "落空", "未決"}
LISTS = {"news": "news", "podcast": "podcast", "chart": "chart"}

fails, warns = [], []
def fail(m): fails.append(m)
def warn(m): warns.append(m)

NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
def nums(s):
    """證據裡的數字。去掉千分位；只看兩位數以上或帶小數的，個位數多半是序數或「三家」這種量詞。"""
    out = set()
    for x in NUM.findall(s or ""):
        x = x.replace(",", "")
        if len(x.replace(".", "")) >= 2 or "." in x:
            out.add(x)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--digest", required=True)
    a = ap.parse_args()
    d = json.load(open(a.data, encoding="utf-8"))
    g = json.load(open(a.digest, encoding="utf-8"))
    items = g["items"]

    for k in ("date", "weekday", "built", "headline", "thermo", "judgments", "watch", "about", "sources"):
        if k not in d: fail(f"缺欄位 {k}")
    if d.get("date") != g.get("date"): fail(f"date {d.get('date')} 與 digest {g.get('date')} 不同")
    if len(d.get("headline", "")) > 48: warn(f"headline {len(d['headline'])} 字，超過 48 字會在手機上折成四行")

    t = d.get("thermo") or {}
    if not isinstance(t.get("v"), int) or not 0 <= t["v"] <= 100: fail("thermo.v 必須是 0–100 的整數")
    if not t.get("why"): fail("thermo.why 不能空：溫度為什麼是這個數字要寫出來")

    js = d.get("judgments") or []
    if not 4 <= len(js) <= 6: fail(f"judgments 有 {len(js)} 條，規格是 5 條（容許 4–6）")
    ids = set()
    for i, j in enumerate(js, 1):
        tag = f"判斷 {i}"
        for k in ("id", "status", "short", "title", "action", "evidence"):
            if not j.get(k): fail(f"{tag} 缺 {k}")
        if j.get("id") in ids: fail(f"{tag} id 重複：{j.get('id')}")
        ids.add(j.get("id"))
        if j.get("status") not in STATUS: fail(f"{tag} status 不在值域 {list(STATUS)}：{j.get('status')}")
        if len(j.get("short", "")) > 12: fail(f"{tag} short 超過 12 字（首屏矩陣放不下）：{j.get('short')}")
        ev = j.get("evidence") or {}
        have = [s for s in LISTS if ev.get(s)]
        if not have: fail(f"{tag} 三個來源都沒有證據")
        if j.get("status") == "div" and len(have) < 2:
            fail(f"{tag} 標「背離」但只有 {len(have)} 個來源——背離至少要兩方說法不同")
        for s in LISTS:
            for e in ev.get(s) or []:
                ref = e.get("ref")
                it = items.get(ref)
                if not it:
                    fail(f"{tag} 引用不存在的編號 {ref}（證據必須取自 digest）"); continue
                if it["src"] != s:
                    fail(f"{tag} {ref} 是 {it['src']} 的素材，卻放在 {s} 欄")
                miss = nums(e.get("text")) - nums(it["text"])
                if miss:
                    fail(f"{tag} {ref} 的證據有原文沒有的數字：{sorted(miss)}")
                if not e.get("text"): fail(f"{tag} {ref} 證據文字是空的")

    w = d.get("watch") or []
    if not 2 <= len(w) <= 5: fail(f"watch 有 {len(w)} 條，要 2–5 條")
    for x in w:
        if not x.get("when") or not x.get("what"): fail(f"watch 每條要有 when 與 what：{x}")

    prev = g.get("previous")
    rv = d.get("review") or []
    if prev and prev.get("watch"):
        if len(rv) != len(prev["watch"]):
            fail(f"review 有 {len(rv)} 條，前一期（{prev['date']}）watch 有 {len(prev['watch'])} 條，要逐條對答案")
        for r in rv:
            if r.get("verdict") not in VERDICT: fail(f"review verdict 只能是 {VERDICT}：{r.get('verdict')}")
        if rv and all(r.get("verdict") == "未決" for r in rv):
            warn("review 全部「未決」：每期的 watch 至少要有一條隔天就對得到答案")

    for s in ("news", "podcast", "chart"):
        sd = (d.get("sources") or {}).get(s)
        gd = (g.get("sources") or {}).get(s)
        if gd and (not sd or sd.get("date") != gd.get("date")):
            fail(f"sources.{s}.date 要照實寫 digest 的 {gd.get('date')}")

    for m in warns: print("WARN", m)
    for m in fails: print("FAIL", m)
    print(f"判斷 {len(js)} 條、watch {len(w)} 條、review {len(rv)} 條　·　FAIL {len(fails)}　WARN {len(warns)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
