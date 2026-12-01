#!/usr/bin/env python3
"""三庫合一晨報：取數。

把三個上游站當天（或最近一期）的內容壓成一份「可引用清單」，給撰寫的人讀。
每一則可引用的素材都有一個編號（N…／P…／C…），晨報的每一條證據都必須掛其中一個編號，
check.py 會回頭核對編號存在、而且文字取自那一則——**沒有編號的證據就是編出來的證據**。

用法：
    python3 prepare.py --date 2026-12-02 --src /tmp/mb-src --out work/
    （--src 底下沒有三個 repo 就自動 git clone --depth 1；有就 git pull）

輸出：
    work/digest.json   給 check.py 對帳用（編號 → 原文、連結、圖檔）
    work/digest.md     給撰寫的人讀（同一份內容，排成好讀的樣子）
"""
import argparse, datetime as dt, json, os, re, subprocess, sys

REPOS = {
    "news":    ("advisory-rewrite",         "https://github.com/GunDamnBoy/advisory-rewrite.git"),
    "podcast": ("podcast-knowledge-digest", "https://github.com/GunDamnBoy/podcast-knowledge-digest.git"),
    "chart":   ("chart-of-the-day",         "https://github.com/GunDamnBoy/chart-of-the-day.git"),
}
SITE = {
    "news":    "https://gundamnboy.github.io/advisory-rewrite/",
    "podcast": "https://gundamnboy.github.io/podcast-knowledge-digest/",
    "chart":   "https://gundamnboy.github.io/chart-of-the-day/",
}
TPE = dt.timezone(dt.timedelta(hours=8))
WD = "一二三四五六日"


def plain(s):
    """剝掉上游的行內 HTML（<b>、<strong>、<br>、<code>），晨報只引文字。"""
    s = re.sub(r"<br\s*/?>", " ", str(s or ""))
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("**", "")
    return re.sub(r"\s+", " ", s).strip()


def sync(src):
    os.makedirs(src, exist_ok=True)
    for key, (name, url) in REPOS.items():
        p = os.path.join(src, name)
        if os.path.isdir(os.path.join(p, ".git")):
            subprocess.run(["git", "-C", p, "pull", "-q", "--ff-only"], check=False)
        else:
            subprocess.run(["git", "clone", "-q", "--depth", "1", url, p], check=True)


def latest(index_path, key, on_or_before):
    """index.json 裡日期 ≤ 今天的最新一期。不自己相信陣列順序，排過再取。"""
    d = json.load(open(index_path, encoding="utf-8"))
    days = sorted(d.get(key) or d.get("days") or [], key=lambda e: e["date"], reverse=True)
    for e in days:
        if e["date"] <= on_or_before:
            return e
    return None


def news(src, date, items):
    root = os.path.join(src, REPOS["news"][0])
    e = latest(os.path.join(root, "data/index.json"), "days", date)
    if not e:
        return None
    d = json.load(open(os.path.join(root, e.get("file") or f"data/{e['date']}.json"), encoding="utf-8"))
    ov = d.get("overview") or {}
    meta = {"date": d.get("date"), "stamp": d.get("stamp"), "headline": plain(d.get("headline")),
            "thermo": (ov.get("thermo") or {}).get("level"), "thermoNote": plain((ov.get("thermo") or {}).get("note")),
            "snap": [{"k": plain(s.get("k")).split("（")[0], "num": s.get("num"), "chgPct": s.get("chgPct")} for s in ov.get("snap") or []],
            "pulse": [{"k": p.get("k"), "dir": p.get("dir")} for p in ov.get("pulse") or []],
            "url": SITE["news"] + f"#{d.get('date')}/overview"}
    n = 0
    def add(kind, text, url=None, title=None):
        nonlocal n
        n += 1
        items[f"N{n}"] = {"src": "news", "kind": kind, "title": title, "text": plain(text), "url": url or meta["url"]}
    for t in ov.get("takeaways") or []:
        add("重點", t)
    for f in ov.get("focus") or []:
        add("焦點", f"{plain(f.get('t'))}：{plain(f.get('d'))}")
    for w in ov.get("watch") or []:
        add("盯盤", f"{plain(w.get('d'))}｜{plain(w.get('t'))}")
    for w in ov.get("watchReview") or []:
        add("盯盤回顧", f"{w.get('verdict', '')}｜{plain(w.get('d'))}｜{plain(w.get('r') or w.get('t'))}")
    for p in (d.get("essay") or {}).get("paras") or []:
        add("心得", p)
    for s in d.get("sections") or []:
        for g in s.get("groups") or []:
            for c in g.get("cards") or []:
                body = plain(c.get("body"))
                add(f"卡片｜{s.get('title', '')}｜{g.get('label', '')}", f"{plain(c.get('title'))}。{body}",
                    url=c.get("url"), title=plain(c.get("title")))
    meta["count"] = n
    return meta


def podcast(src, date, items):
    root = os.path.join(src, REPOS["podcast"][0])
    e = latest(os.path.join(root, "data/index.json"), "days", date)
    if not e:
        return None
    d = json.load(open(os.path.join(root, f"data/{e['date']}.json"), encoding="utf-8"))
    meta = {"date": e["date"], "episodes": []}
    cc = d.get("crossCut") or {}
    for i, p in enumerate(cc.get("points") or [], 1):
        items[f"PX{i}"] = {"src": "podcast", "kind": "交叉主線", "title": plain(p.get("title")),
                           "text": plain(p.get("title")) + "。" + plain(p.get("body")),
                           "url": SITE["podcast"] + f"#/{e['date']}"}
    for ep in d.get("episodes") or []:
        eid = ep.get("id")
        meta["episodes"].append({"id": eid, "show": ep.get("show"), "title": ep.get("title")})
        base = {"src": "podcast", "show": ep.get("show"), "url": ep.get("url") or SITE["podcast"] + f"#/{e['date']}/{eid}"}
        items[f"P:{eid}:sum"] = dict(base, kind="一句話總結", text=plain(ep.get("summary")))
        for j, t in enumerate(ep.get("takeaways") or [], 1):
            items[f"P:{eid}:t{j}"] = dict(base, kind="重點", text=plain(t.get("title")) + "。" + plain(t.get("body")))
        for j, q in enumerate(ep.get("quotes") or [], 1):
            items[f"P:{eid}:q{j}"] = dict(base, kind="金句", text=f"{plain(q.get('text'))} —— {plain(q.get('by'))}")
    return meta


def chart(src, date, items):
    root = os.path.join(src, REPOS["chart"][0])
    e = latest(os.path.join(root, "data/index.json"), "days", date)
    if not e:
        return None
    d = json.load(open(os.path.join(root, f"data/{e['date']}.json"), encoding="utf-8"))
    meta = {"date": e["date"], "headline": plain(d.get("headline")), "charts": len(d.get("charts") or [])}
    for i, c in enumerate(d.get("charts") or [], 1):
        png = (c.get("files") or {}).get("png")
        items[f"C{i}"] = {"src": "chart", "kind": c.get("slot"), "title": plain(c.get("title")),
                          "text": f"{plain(c.get('title'))}。{plain(c.get('takeaway'))} 意涵：{plain(c.get('so_what'))}",
                          "img": (SITE["chart"] + png) if png else None,
                          "url": SITE["chart"]}
    return meta


def previous_brief(here, date):
    """前一期晨報的 watch，今天要逐條對答案。"""
    p = os.path.join(here, "data/index.json")
    if not os.path.exists(p):
        return None
    e = latest(p, "days", (dt.date.fromisoformat(date) - dt.timedelta(days=1)).isoformat())
    if not e:
        return None
    d = json.load(open(os.path.join(here, f"data/{e['date']}.json"), encoding="utf-8"))
    return {"date": e["date"], "watch": d.get("watch") or [],
            "judgments": [{"id": j["id"], "title": j["title"]} for j in d.get("judgments") or []]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.datetime.now(TPE).date().isoformat())
    ap.add_argument("--src", default="/tmp/mb-src")
    ap.add_argument("--out", default="work")
    ap.add_argument("--no-sync", action="store_true")
    a = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    if not a.no_sync:
        sync(a.src)
    items = {}
    src = {"news": news(a.src, a.date, items), "podcast": podcast(a.src, a.date, items), "chart": chart(a.src, a.date, items)}
    missing = [k for k, v in src.items() if not v]
    digest = {"date": a.date, "weekday": WD[dt.date.fromisoformat(a.date).weekday()],
              "sources": src, "previous": previous_brief(here, a.date), "items": items}
    os.makedirs(a.out, exist_ok=True)
    json.dump(digest, open(os.path.join(a.out, "digest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    with open(os.path.join(a.out, "digest.md"), "w", encoding="utf-8") as f:
        f.write(f"# 晨報素材 {a.date}（週{digest['weekday']}）\n\n")
        for k, v in src.items():
            f.write(f"- {k}：{('最新一期 ' + v['date']) if v else '**沒有可用的一期**'}\n")
        if src["news"]:
            nw = src["news"]
            f.write(f"\n## 新聞：{nw['headline']}\n溫度 {nw['thermo']}｜{nw['thermoNote']}\n")
            f.write("快照：" + "；".join(f"{s['k']} {s['num']}（{s['chgPct']}%）" for s in nw["snap"]) + "\n")
            f.write("脈動：" + "；".join(f"{p['k']} {p['dir']}" for p in nw["pulse"]) + "\n")
        if digest["previous"]:
            f.write(f"\n## 前一期晨報（{digest['previous']['date']}）要對答案的 watch\n")
            for w in digest["previous"]["watch"]:
                f.write(f"- {w.get('when')}｜{w.get('what')}\n")
        f.write("\n## 可引用素材（證據只能從這裡取，掛編號）\n")
        for k, v in items.items():
            head = f"[{k}] {v['src']}｜{v.get('kind') or ''}" + (f"｜{v['show']}" if v.get("show") else "")
            text = v["text"]
            if (v.get("kind") or "").startswith("卡片"):
                # 卡片只給標題＋「對投顧的意義」那段，全文留在 digest.json 給 check.py 對數字。
                # 115 張卡全文約 7 萬字，撰寫的人讀不完；要深挖哪張，再去 digest.json 查同一個編號。
                m = text.split("對投顧的意義：", 1)
                text = (v.get("title") or "") + "｜意義：" + (m[1][:220] if len(m) > 1 else text[len(v.get("title") or ""):][:220])
            f.write(f"\n{head}\n{text}\n")
    print(f"digest：{len(items)} 則可引用素材；"
          + "、".join(f"{k} {v['date']}" for k, v in src.items() if v)
          + (f"；缺：{'、'.join(missing)}" if missing else ""))
    return 2 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
