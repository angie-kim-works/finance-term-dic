"""띄어쓰기 판정 규칙. 기준을 바꾸고 싶으면 이 파일만 고치면 돼요.

사전 표제어 표기
  '^' : 띄어 쓰는 것이 원칙이지만 붙여 써도 되는 자리 (전문 용어)
  '-' : 단어 안 형태소 경계 (붙여 씀)
  ' ' : 띄어 씀
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

LABELS = {
    "both": "띄어쓰기 원칙, 붙여쓰기 허용",
    "spaced": "띄어쓰기",
    "joined": "붙여쓰기",
    "none": "사전에 등록되어 있지 않음",
}


def norm(s: str) -> str:
    """비교용: 공백, ^, -, · 를 모두 뺀 형태."""
    return re.sub(r"[\s^\-·]", "", s or "")


@dataclass
class Verdict:
    term: str
    status: str                 # both / spaced / joined / none
    standard: str | None = None  # 원칙 표기
    allowed: str | None = None   # 허용 표기 (status == both 일 때만)
    raw: str | None = None       # 사전 원래 표기 (예: 금융^기관)
    dicts: list[str] = field(default_factory=list)

    @property
    def label(self) -> str:
        return LABELS[self.status]


def judge(term: str, hits: list[tuple[str, str]]) -> Verdict:
    """hits = [(사전 표제어, 사전 이름), ...] 에서 term과 일치하는 것으로 판정."""
    match = [(w, d) for w, d in hits if norm(w) == norm(term)]
    if not match:
        return Verdict(term, "none")

    dicts = sorted({d for _, d in match})
    # 우선순위: '^' 있는 표제어 > 공백 있는 표제어 > 나머지
    best = next((w for w, _ in match if "^" in w), None) \
        or next((w for w, _ in match if " " in w), None) \
        or match[0][0]

    spaced = best.replace("-", "").replace("^", " ")
    joined = re.sub(r"[\-^\s]", "", best)

    if "^" in best:
        return Verdict(term, "both", spaced, joined, best, dicts)
    if " " in best:
        return Verdict(term, "spaced", spaced, None, best, dicts)
    return Verdict(term, "joined", joined, None, best, dicts)
