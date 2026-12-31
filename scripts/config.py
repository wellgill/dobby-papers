"""페이지 규칙. 여기만 고치면 기준이 바뀐다."""

# 학회 열: KCI 학술지명(정확히 같아야 함)
SOCIETIES = [
    {"key": "keaea", "name": "한국초등미술교육학회", "journal": "미술교육연구논총", "href": "http://keaea.org/",
     "sched": [["01-25", "02-28"], ["04-25", "05-28"], ["07-25", "08-28"], ["10-25", "11-28"]]},
    {"key": "kartedu", "name": "한국미술교육학회", "journal": "미술교육논총", "href": "https://www.kartedu.or.kr/index.asp",
     "sched": [["02-25", "03-30"], ["05-25", "06-30"], ["08-25", "09-30"], ["11-25", "12-30"]]},
    {"key": "saek", "name": "한국조형교육학회", "journal": "조형교육", "href": "https://www.saek.or.kr/",
     "sched": [["01-15", "03-01"], ["04-15", "06-01"], ["07-15", "09-01"], ["10-15", "12-01"]]},
    {"key": "caes", "name": "한국문화교육학회", "journal": "문화예술교육연구", "href": "http://www.caes.or.kr/",
     "sched": [["01-15", "02-28"], ["03-15", "04-30"], ["05-15", "06-30"], ["07-15", "08-31"], ["09-15", "10-31"], ["11-15", "12-31"]]},
]
SOCIETY_JOURNALS = {s["journal"] for s in SOCIETIES}
SOCIETY_KEEP_MONTHS = 12  # 화살표로 볼 수 있는 기간

# 오늘의 논문: 국문 초록 키워드
KEYWORDS = ["미술", "시각문화", "한국화", "미술사"]
DESIGN_WORD = "디자인"  # 예술체육·교육학 분야 논문에만 적용


def is_art_field(cat):
    return any(w in cat for w in ("예술", "미술", "디자인", "체육", "음악", "국악", "무용", "연극", "영화", "의상", "사진", "공연"))


def is_edu_field(cat):
    return "교육" in cat


PICK_ART = 5          # 학술지 (미술 키워드)
PICK_ART_RECENT = 2   # 그중 최소 몇 편은 RECENT_YEAR 이후
RECENT_YEAR = 2022
PICK_EDU = 3          # 교육학 분야 학술지 전체
PHD_MONTHS = 12       # 박사논문: 최근 12개월
EDU_YEARS = 10        # 교육학 전체: 최근 10년(올해 포함) 발행분만

# 원문 공개 여부와 상관없이 항상 KCI 논문 페이지로 연결할 학술지 (12-31 사용자 요청)
KCI_LINK_JOURNALS = ["미술교육논총"]
