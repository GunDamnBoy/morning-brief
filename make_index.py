#!/usr/bin/env python3
"""三庫合一晨報：補連結、重建索引。check.py 通過之後才跑。

    python3 make_index.py data/2026-12-02.json --digest work/digest.json

1. 依 digest 把每一條證據補上 url（原文或原站）、show（節目名）、img（五圖的圖檔網址）。
   撰寫的人只寫 ref 與 text，連結與圖檔**一律由程式依編號補**——手寫網址就是第二份副本，會漂。
2. 重建 data/index.json（新→舊），網站與六站門面都只讀這一份。
"""
import argparse, datetime as dt, glob, json, os, sys

TPE = dt.timezone(dt.timedelta(hours=8))


def enrich(day, digest):
    items = digest["items"]
    for j in day.get("judgments") or []:
        for src, lst in (j.get("evidence") or {}).items():
            for e in lst or []:
                it = items.get(e.get("ref")) or {}
                for k in ("url", "show", "img"):
                    if it.get(k):
                        e[k] = it[k]
    return day


def rebuild(root):
    days = []
    for p in sorted(glob.glob(os.path.join(root, "data", "20??-??-??.json")), reverse=True):
        d = json.load(open(p, encoding="utf-8"))
        st = {}
        for j in d.get("judgments") or []:
            st[j.get("status")] = st.get(j.get("status"), 0) + 1
        days.append({"date": d["date"], "weekday": d.get("weekday"), "file": f"data/{d['date']}.json",
                     "headline": d.get("headline"), "thermo": (d.get("thermo") or {}).get("v"),
                     "judgments": [{"short": j.get("short"), "status": j.get("status")} for j in d.get("judgments") or []],
                     "status": st})
    now = dt.datetime.now(TPE)
    idx = {"title": "三庫合一晨報", "updated": now.isoformat(timespec="seconds"),
           "updatedLabel": now.strftime("%m/%d %H:%M"), "count": len(days), "days": days}
    json.dump(idx, open(os.path.join(root, "data", "index.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return idx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--digest", required=True)
    a = ap.parse_args()
    root = os.path.dirname(os.path.abspath(__file__))
    day = enrich(json.load(open(a.data, encoding="utf-8")), json.load(open(a.digest, encoding="utf-8")))
    json.dump(day, open(a.data, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    idx = rebuild(root)
    print(f"已補連結：{a.data}；index.json 共 {idx['count']} 期，最新 {idx['days'][0]['date']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
