#!/usr/bin/env python3
"""data/chunks/*.jsonl.gz 를 모아 페이지가 읽는 data/site.json 을 만든다."""
import datetime as dt, glob, gzip, hashlib, json, os, random, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config as C

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = dt.timezone(dt.timedelta(hours=9))


def num(s):
    s = re.sub(r"\D", "", s or "")
    return int(s) if s else 0


def link(r):
    # 원문 공개 논문, 또는 RISS 연결이 안 되는 학술지는 KCI 논문 페이지로 연결
    if r.get("url") and (r.get("open") or r.get("journal") in C.KCI_LINK_JOURNALS):
        return {"href": r["url"], "via": "KCI"}
    q = urllib.parse.quote(r["title"])
    return {"href": f"https://www.riss.kr/search/Search.do?query={q}", "via": "RISS"}


def card(r):
    out = {"title": r["title"], "authors": r["authors"], "journal": r["journal"], "year": r["year"]}
    out.update(link(r))
    return out


def load():
    recs = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "data", "chunks", "*.jsonl.gz"))):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                old = recs.get(r["id"])
                if old is None or r["stamp"] >= old["stamp"]:
                    recs[r["id"]] = r
    return recs


def label(k):
    y, m, vol, no = k
    parts = []
    if vol:
        parts.append(f"{vol}권")
    if no:
        parts.append(f"{no}호")
    return f"{' '.join(parts) or '호수 미상'} ({y}.{m:02d})"


def main():
    now = dt.datetime.now(KST)
    today = now.date()
    recs = load()
    rng = random.Random(int(hashlib.sha256(today.isoformat().encode()).hexdigest(), 16))

    # 학회 최신 1년치
    cutoff = today.year * 12 + today.month - C.SOCIETY_KEEP_MONTHS
    societies = []
    for s in C.SOCIETIES:
        issues = {}
        for r in recs.values():
            if r["journal"] != s["journal"]:
                continue
            key = (num(r["year"]), num(r["mon"]), num(r["vol"]), num(r["issue"]))
            issues.setdefault(key, []).append(r)
        # 권호 정보가 빠진 논문은 같은 발행 연월의 호에 합침
        for k in [k for k in issues if k[2] == 0 and k[3] == 0]:
            twin = [o for o in issues if o[:2] == k[:2] and o != k]
            if twin:
                issues[twin[0]].extend(issues.pop(k))
        keys = sorted(issues, reverse=True)
        keep = [k for k in keys if k[0] * 12 + k[1] > cutoff] or keys[:1]
        societies.append({
            "key": s["key"], "name": s["name"], "journal": s["journal"], "href": s["href"], "sched": s["sched"],
            "issues": [{
                "label": label(k),
                "articles": [card(a) for a in sorted(issues[k], key=lambda a: (a["fpage"], a["title"]))],
            } for k in keep],
        })

    art = sorted((r for r in recs.values() if "art" in r["tags"]), key=lambda r: r["id"])
    edu = sorted((r for r in recs.values() if "edu" in r["tags"] and num(r["year"]) > today.year - C.EDU_YEARS), key=lambda r: r["id"])
    recent = [r for r in art if num(r["year"]) >= C.RECENT_YEAR]

    picks = []
    chosen = []
    if art:
        first = rng.sample(recent, min(C.PICK_ART_RECENT, len(recent)))
        rest_pool = [r for r in art if r not in first]
        rest = rng.sample(rest_pool, min(C.PICK_ART - len(first), len(rest_pool)))
        five = first + rest
        rng.shuffle(five)
        picks = [dict(card(r), phd=False) for r in five]
        # 6번 자리: 박사논문 (수집 경로가 생기기 전까지는 학술지 1편으로 채움)
        spare = [r for r in art if r not in five]
        chosen = list(five)
        if spare:
            six = rng.choice(spare)
            chosen.append(six)
            picks.append(dict(card(six), phd=False, phd_slot=True))
    edu_chosen = rng.sample(edu, min(C.PICK_EDU, len(edu)))
    edu_picks = [card(r) for r in edu_chosen]

    # '다시 선정' 버튼용 후보 묶음 (매일 새로 무작위로 뽑아 둠)
    used = {r["id"] for r in chosen + edu_chosen}

    def pool(src, n):
        src = [r for r in src if r["id"] not in used]
        return [card(r) for r in rng.sample(src, min(n, len(src)))]
    reroll = {
        "recent": pool(recent, 60),
        "any": pool(art, 120),
        "edu": pool(edu, 60),
    }

    site = {
        "updated": now.strftime("%Y-%m-%d %H:%M"),
        "societies": societies,
        "picks": picks,
        "edu": edu_picks,
        "reroll": reroll,
        "counts": {"records": len(recs), "art": len(art), "edu": len(edu)},
        "source": "한국연구재단 KCI OAI-PMH",
    }
    with open(os.path.join(ROOT, "data", "site.json"), "w", encoding="utf-8") as f:
        json.dump(site, f, ensure_ascii=False, indent=1)
    print(json.dumps(site["counts"], ensure_ascii=False), {s["key"]: len(s["issues"]) for s in societies}, file=sys.stderr)


if __name__ == "__main__":
    main()
