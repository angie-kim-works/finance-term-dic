"""구글 스프레드시트 링크에서 표를 읽어 오는 파일.

시트는 '링크가 있는 모든 사용자 - 뷰어'로 공유돼 있어야 해요.
링크에 #gid=... 가 있으면 그 탭을, 없으면 첫 번째 탭을 읽어요.
"""
from __future__ import annotations

import csv
import io
import re

import requests

TERM_COLUMN = "term"  # 용어를 읽을 열 이름 (대소문자·앞뒤 공백 무시)


def to_csv_url(link: str) -> str:
    m = re.search(r"/spreadsheets/d/([a-zA-Z0-9_-]+)", link)
    if not m:
        raise ValueError("구글 스프레드시트 링크가 아니에요. docs.google.com/spreadsheets/d/... 형식인지 확인하세요.")
    gid = re.search(r"[#&?]gid=(\d+)", link)
    url = f"https://docs.google.com/spreadsheets/d/{m.group(1)}/export?format=csv"
    return url + (f"&gid={gid.group(1)}" if gid else "")


def read_sheet(link: str) -> tuple[list[dict], str]:
    """(행 목록, 용어 열의 실제 이름)을 돌려줌."""
    r = requests.get(to_csv_url(link), timeout=15)
    text = r.content.decode("utf-8-sig", errors="replace")
    if r.status_code != 200 or text.lstrip().lower().startswith("<!doctype html"):
        raise PermissionError("시트를 열 수 없어요. 공유 설정을 '링크가 있는 모든 사용자 - 뷰어'로 바꿔 주세요.")

    rows = list(csv.DictReader(io.StringIO(text)))
    headers = list(rows[0].keys()) if rows else next(csv.reader(io.StringIO(text)), [])
    col = next((h for h in headers if h and h.strip().lower() == TERM_COLUMN), None)
    if not col:
        shown = ", ".join(h for h in headers if h) or "(없음)"
        raise KeyError(f"'{TERM_COLUMN}' 열을 찾지 못했어요. 첫 행에 '{TERM_COLUMN}' 제목을 넣어 주세요. 지금 있는 열: {shown}")
    return [r for r in rows if (r.get(col) or "").strip()], col
