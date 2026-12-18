#!/usr/bin/env python3
"""KCI에서 기간을 정해 받아, 필요한 논문만 골라 data/chunks/<이름>.jsonl.gz 로 저장한다.

python scripts/harvest.py --from 2018-01-01 --until 2018-06-30 --name 2018a
"""
import argparse, collections, datetime as dt, gzip, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kci import harvest
import config as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def classify(r):
    tags = []
    abs_ = r["abstract"]
    soc = r["journal"] in C.SOCIETY_JOURNALS
    if soc:
        try:
            if int(r["year"]) >= dt.date.today().year - 2:
                tags.append("soc")
        except ValueError:
            pass
    else:
        if any(k in abs_ for k in C.KEYWORDS) or (C.DESIGN_WORD in abs_ and (C.is_art_field(r["cat"]) or C.is_edu_field(r["cat"]))):
            tags.append("art")
        if C.is_edu_field(r["cat"]) and r["year"].isdigit() and int(r["year"]) > dt.date.today().year - C.EDU_YEARS - 1:
            tags.append("edu")
    return tags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="since", required=True)
    ap.add_argument("--until", required=True)
    ap.add_argument("--name", required=True)
    a = ap.parse_args()
    out = os.path.join(ROOT, "data", "chunks", a.name + ".jsonl.gz")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cats = collections.Counter()
    kept = total = 0
    with gzip.open(out + ".tmp", "wt", encoding="utf-8") as f:
        for r in harvest(a.since, a.until):
            total += 1
            cats[r["cat"]] += 1
            tags = classify(r)
            if not tags:
                continue
            kept += 1
            slim = {k: r[k] for k in ("id", "journal", "year", "mon", "vol", "issue", "cat", "title", "authors", "fpage", "open", "url", "stamp")}
            slim["tags"] = tags
            f.write(json.dumps(slim, ensure_ascii=False) + "\n")
    os.replace(out + ".tmp", out)
    with open(os.path.join(ROOT, "data", "chunks", a.name + ".cats.json"), "w", encoding="utf-8") as f:
        json.dump({"total": total, "kept": kept, "cats": cats.most_common()}, f, ensure_ascii=False, indent=0)
    print(f"{a.name}: total {total}, kept {kept}", file=sys.stderr)


if __name__ == "__main__":
    main()
