"""외부 API 호출만 모아 둔 파일.

- 용어 후보: 법제처 법령용어(lstrm), 한국은행 ECOS 통계용어사전(StatisticWord)
- 띄어쓰기 근거: 국립국어원 우리말샘, K-term(전문용어)

API 응답 구조가 문서와 조금 달라도 동작하도록, JSON 전체를 훑어서
특정 키(법령용어명 / WORD / word)의 값을 모으는 방식을 써요.
"""
from __future__ import annotations

import requests

TIMEOUT = 7  # 초


def collect(obj, key: str) -> list[str]:
    """JSON 안 어디에 있든 key에 해당하는 문자열 값을 모두 모은다."""
    out: list[str] = []
    if isinstance(obj, list):
        for v in obj:
            out += collect(v, key)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k == key and isinstance(v, str):
                out.append(v.strip())
            else:
                out += collect(v, key)
    return out


def get_json(url: str, params: dict | None = None):
    r = requests.get(url, params=params, timeout=TIMEOUT)
    r.raise_for_status()
    try:
        return r.json()
    except ValueError as e:
        raise RuntimeError("JSON이 아닌 응답이에요. 인증키나 파라미터를 확인하세요.") from e


# ── 용어 후보 ───────────────────────────────────
def law_terms(query: str, oc: str, display: int = 20) -> list[str]:
    """법제처 법령용어 검색. oc = open.law.go.kr 가입 이메일의 @ 앞부분."""
    data = get_json(
        "https://www.law.go.kr/DRF/lawSearch.do",
        {"OC": oc, "target": "lstrm", "type": "JSON", "query": query, "display": display},
    )
    return collect(data, "법령용어명")


def econ_terms(query: str, key: str, count: int = 20) -> list[str]:
    """한국은행 ECOS 통계용어사전 검색."""
    url = f"https://ecos.bok.or.kr/api/StatisticWord/{key}/json/kr/1/{count}/{requests.utils.quote(query)}"
    return collect(get_json(url), "WORD")


# ── 띄어쓰기 근거(사전 표제어) ─────────────────────
def opendict_words(term: str, key: str) -> list[str]:
    """우리말샘 표제어. '금융^기관'처럼 '^'가 붙은 형태로 돌아온다."""
    data = get_json(
        "https://opendict.korean.go.kr/api/search",
        {"key": key, "q": term, "req_type": "json", "part": "word",
         "advanced": "y", "method": "exact", "num": 20},
    )
    return collect(data, "word")


def kterm_words(term: str, key: str) -> list[str]:
    """국립국어원 K-term(전문용어) 표제어."""
    data = get_json(
        "https://kli.korean.go.kr/term/api/search.do",
        {"key": key, "apiSearchWord": term, "num": 20},
    )
    return collect(data, "word")
