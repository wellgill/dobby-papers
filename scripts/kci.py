"""KCI OAI-PMH 수집 공통 코드.

출처: 한국연구재단 KCI OAI-PMH (https://open.kci.go.kr/oai/request)
이용 조건: 비영리, 출처 표시.
"""
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE = "https://open.kci.go.kr/oai/request"
NS = {"o": "http://www.openarchives.org/OAI/2.0/", "k": "http://www.kci.go.kr/kciportal/OAI/"}
UA = "dobby-papers/1.0 (non-commercial reading list)"


def _fetch(params):
    url = BASE + "?" + urllib.parse.urlencode({k: v for k, v in params.items() if not k.startswith("_")})
    for attempt in range(10):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            return urllib.request.urlopen(req, timeout=180).read()
        except Exception as e:  # 일시 오류는 잠시 뒤 다시
            print(f"retry {attempt}: {e}", file=sys.stderr)
            time.sleep(min(30 * (attempt + 1), 180))
    raise RuntimeError("KCI OAI 요청 실패: " + url)


def _t(el, path):
    x = el.find(path, NS)
    return (x.text or "").strip() if x is not None and x.text else ""


def parse(rec):
    meta = rec.find("o:metadata/k:oai_kci", NS)
    if meta is None:
        return None
    ji, ai = meta.find("k:journalInfo", NS), meta.find("k:articleInfo", NS)
    if ji is None or ai is None:
        return None
    titles = {t.get("lang"): (t.text or "").strip() for t in ai.findall("k:title-group/k:article-title", NS)}
    abstracts = {a.get("lang"): (a.text or "").strip() for a in ai.findall("k:abstract-group/k:abstract", NS)}
    authors = [_t(a, "k:name") for a in ai.findall("k:author-name/k:author", NS)]
    if not any(authors):
        authors = [re.sub(r"\(.*?\)", "", (a.text or "")).strip() for a in ai.findall("k:author-group/k:author", NS)]
    fpage = _t(ai, "k:fpage")
    return {
        "id": ai.get("article-id") or "",
        "journal": _t(ji, "k:journal-name"),
        "year": _t(ji, "k:pub-year"),
        "mon": _t(ji, "k:pub-mon"),
        "vol": _t(ji, "k:volume"),
        "issue": _t(ji, "k:issue"),
        "cat": _t(ai, "k:article-categories"),
        "title": titles.get("original") or next(iter(titles.values()), ""),
        "title_en": titles.get("english", ""),
        "authors": [a for a in authors if a],
        "fpage": int(fpage) if fpage.isdigit() else 99999,
        "open": _t(ai, "k:orte-open-yn") == "Y",
        "url": _t(ai, "k:url"),
        "abstract": abstracts.get("original", ""),
        "stamp": _t(rec, "o:header/o:datestamp"),
    }


def harvest(since, until, pause=0.5):
    """since~until(YYYY-MM-DD) 사이에 등록·수정된 KCI 논문을 하나씩 돌려준다."""
    params = {"verb": "ListRecords", "set": "ARTI", "metadataPrefix": "oai_kci", "from": since, "until": until}
    n = 0
    while True:
        try:
            root = ET.fromstring(_fetch(params))
        except RuntimeError:
            # KCI 서버가 특정 묶음에서 계속 500 오류를 내는 경우가 있음.
            # 토큰 끝의 커서를 조금 앞으로 옮겨 그 묶음만 건너뛴다.
            tok = params.get("resumptionToken", "")
            m = re.match(r"^(.*):(\d+)$", tok)
            if not m or params.get("_skips", 0) >= 5:
                raise
            nxt = f"{m.group(1)}:{int(m.group(2)) + 100}"
            print(f"skip broken batch {tok} -> {nxt}", file=sys.stderr)
            params = {"verb": "ListRecords", "metadataPrefix": "oai_kci", "resumptionToken": nxt,
                      "_skips": params.get("_skips", 0) + 1}
            continue
        err = root.find("o:error", NS)
        if err is not None:
            if err.get("code") == "noRecordsMatch":
                break
            raise RuntimeError(err.text)
        for rec in root.iterfind("o:ListRecords/o:record", NS):
            r = parse(rec)
            if r and r["id"]:
                n += 1
                yield r
        tok = next(root.iter("{%s}resumptionToken" % NS["o"]), None)
        if tok is None or not (tok.text or "").strip():
            break
        params = {"verb": "ListRecords", "metadataPrefix": "oai_kci", "resumptionToken": tok.text.strip()}
        time.sleep(pause)
    print(f"harvested {n} records {since}~{until}", file=sys.stderr)
