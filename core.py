"""검색 흐름: 용어 후보 모으기 → 용어마다 사전 조회 → 띄어쓰기 판정."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import sources
from spacing import Verdict, judge, norm

MAX_TERMS = 15  # 검색 한 번에 띄어쓰기를 확인할 최대 용어 수


@dataclass
class Keys:
    law_oc: str = ""
    ecos: str = ""
    opendict: str = ""
    kterm: str = ""

    @property
    def any_dict(self) -> bool:
        return bool(self.opendict or self.kterm)


@dataclass
class Row:
    verdict: Verdict
    sources: list[str] = field(default_factory=list)  # 법령용어 / 경제용어 / 입력어


def check_spacing(term: str, keys: Keys) -> tuple[Verdict, list[str]]:
    """용어 하나의 띄어쓰기를 판정. (판정, 오류 메시지 목록)"""
    hits, errors = [], []
    q = norm(term)
    if keys.opendict:
        try:
            hits += [(w, "우리말샘") for w in sources.opendict_words(q, keys.opendict)]
        except Exception as e:  # noqa: BLE001
            errors.append(f"우리말샘: {e}")
    if keys.kterm:
        try:
            hits += [(w, "K-term") for w in sources.kterm_words(term, keys.kterm)]
        except Exception as e:  # noqa: BLE001
            errors.append(f"K-term: {e}")
    return judge(term, hits), errors


def search(query: str, scope: str, keys: Keys) -> tuple[list[Row], list[str]]:
    """scope: all / law / econ"""
    errors: list[str] = []
    found: dict[str, Row] = {}
    names: dict[str, str] = {norm(query): query}
    tags: dict[str, list[str]] = {norm(query): ["입력어"]}

    def add(names_list, tag):
        for n in names_list:
            k = norm(n)
            if not k:
                continue
            names.setdefault(k, n)
            tags.setdefault(k, [])
            if tag not in tags[k]:
                tags[k].append(tag)

    if scope in ("all", "law"):
        if keys.law_oc:
            try:
                add(sources.law_terms(query, keys.law_oc), "법령용어")
            except Exception as e:  # noqa: BLE001
                errors.append(f"법령용어: {e}")
        else:
            errors.append("법령용어: LAW_OC 미설정")
    if scope in ("all", "econ"):
        if keys.ecos:
            try:
                add(sources.econ_terms(query, keys.ecos), "경제용어")
            except Exception as e:  # noqa: BLE001
                errors.append(f"경제용어: {e}")
        else:
            errors.append("경제용어: ECOS_KEY 미설정")

    targets = list(names.items())[:MAX_TERMS]
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(lambda kv: check_spacing(kv[1], keys), targets))

    for (k, _), (verdict, errs) in zip(targets, results):
        t = tags[k]
        if len(t) > 1 and "입력어" in t:
            t = [x for x in t if x != "입력어"]
        found[k] = Row(verdict, t)
        errors += errs

    return list(found.values()), sorted(set(errors), key=errors.index)


def check_list(terms: list[str], keys: Keys) -> tuple[list[Verdict], list[str]]:
    """용어 목록을 한꺼번에 판정 (DB 구축용)."""
    terms = [t.strip() for t in terms if t.strip()]
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(lambda t: check_spacing(t, keys), terms))
    errors = sorted({e for _, errs in results for e in errs})
    return [v for v, _ in results], errors
