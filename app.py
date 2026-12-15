"""금융 전문 용어 띄어쓰기 규범집 — Streamlit 화면.

실행: streamlit run app.py
인증키: .streamlit/secrets.toml (예시는 secrets.toml.example)
색상·글자 크기: style.css 맨 위
"""
import csv
import io
from html import escape
from pathlib import Path

import streamlit as st

from core import Keys, check_list, search
from sheet import TERM_COLUMN, read_sheet
from spacing import LABELS, Verdict

CHUNK = 20  # 한번에 검색 때 한 번에 조회할 용어 수 (진행률 표시 단위)

st.set_page_config(page_title="금융 전문 용어 띄어쓰기 규범집", page_icon="🔎", layout="centered")
st.markdown(f"<style>{(Path(__file__).parent / 'style.css').read_text(encoding='utf-8')}</style>",
            unsafe_allow_html=True)


def secret(name: str) -> str:
    try:
        return st.secrets.get(name, "") or ""
    except Exception:  # secrets.toml이 없을 때
        return ""


keys = Keys(
    law_oc=secret("LAW_OC"),
    ecos=secret("ECOS_KEY"),
    opendict=secret("OPENDICT_KEY"),
    kterm=secret("KTERM_KEY"),
)
DEMO = not keys.any_dict  # 사전 키가 없으면 예시 데이터로 보여 줌

SAMPLE = [  # 미리보기용 예시 (실제 API 결과 아님)
    (Verdict("금융기관", "both", "금융 기관", "금융기관", "금융^기관", ["우리말샘"]), ["법령 용어", "경제 용어"]),
    (Verdict("기준금리", "both", "기준 금리", "기준금리", "기준^금리", ["우리말샘"]), ["경제 용어"]),
    (Verdict("담보", "joined", "담보", None, "담보", ["우리말샘"]), ["법령 용어"]),
    (Verdict("선량한관리자의주의의무", "none"), ["법령 용어"]),
]
GUIDE = {  # 안내 카드 설명 문구
    "both": "사전 표제어에 ^ 표기가 있는 전문 용어(예: 금융^기관)",
    "spaced": "사전에 띄어 쓴 형태로 등록되어 있음",
    "joined": "사전에 한 단어로 등록되어 있음",
    "none": "사전에서 찾을 수 없음",
}
SOURCE_NOTE = "출처: 법제처 법령 용어, 한국은행 ECOS 통계 용어 사전 | 국립국어원 우리말샘, K-Term"

ss = st.session_state
ss.setdefault("mode", "direct")  # direct / bulk
ss.setdefault("scope", "all")    # all / law / econ


@st.cache_data(ttl=86400, show_spinner=False)
def cached_search(q, scope):
    rows, errs = search(q, scope, keys)
    return [(r.verdict, [s.replace("용어", " 용어") for s in r.sources]) for r in rows], errs


def pills(key, options, state_key):
    """가운데 정렬된 버튼 묶음. 선택된 버튼은 primary(활성 색)."""
    with st.container(horizontal=True, horizontal_alignment="center", key=key):
        for value, label in options:
            st.button(label, key=f"{key}_{value}",
                      type="primary" if ss[state_key] == value else "secondary",
                      on_click=lambda v=value: ss.update({state_key: v}))


def result_card(v: Verdict, tags):
    meta = []
    if v.status == "both":
        meta.append(f"허용: {escape(v.allowed)}")
    meta += [escape(t) for t in tags] + [f"사전: {escape(d)}" for d in v.dicts]
    st.markdown(
        f'<div class="result"><div class="term">{escape(v.standard or v.term)}</div>'
        f'<div class="verdict"><span class="dot {v.status}"></span>{escape(v.label)}</div>'
        f'<div class="meta">{" · ".join(meta)}</div></div>',
        unsafe_allow_html=True,
    )


# ── 상단 ─────────────────────────────────────────
st.markdown('<div class="hero"><h1>금융 전문 용어 띄어쓰기 규범집</h1>'
            '<p>법령·경제 용어의 국어사전 기준 띄어쓰기를 검색합니다.</p></div>', unsafe_allow_html=True)
pills("mode", [("direct", "직접 검색"), ("bulk", "한번에 검색")], "mode")
if DEMO:
    with st.container(key="notice"):
        st.caption("인증키가 없어 예시 결과를 보여 주고 있어요.")

# ── 직접 검색 ─────────────────────────────────────
if ss.mode == "direct":
    pills("scope", [("all", "전체"), ("law", "법령 용어"), ("econ", "경제 용어")], "scope")
    q = st.text_input("검색어", key="q", placeholder="키워드를 입력하세요", label_visibility="collapsed").strip()

    if q:
        if DEMO:
            want = {"law": "법령 용어", "econ": "경제 용어"}.get(ss.scope)
            rows = [(v, t) for v, t in SAMPLE if want is None or want in t]
            errs = []
        else:
            with st.spinner("찾는 중…"):
                rows, errs = cached_search(q, ss.scope)
        st.markdown(f'<p class="summary">‘{escape(q)}’ 관련 용어 {len(rows)}개</p>', unsafe_allow_html=True)
        for v, t in rows:
            result_card(v, t)
        if errs:
            st.warning("일부 출처를 불러오지 못했어요\n\n" + "\n".join(f"- {e}" for e in errs))

# ── 한번에 검색 ───────────────────────────────────
else:
    link = st.text_input("스프레드시트 링크", key="link", label_visibility="collapsed",
                         placeholder="구글 스프레드시트 링크를 붙여 넣으세요").strip()
    st.caption(f"첫 행에 **{TERM_COLUMN}** 열을 두고, 공유를 '링크가 있는 모든 사용자 - 뷰어'로 설정하세요. "
               "링크에 #gid=...가 있으면 그 탭을 읽어요.")
    with st.expander("링크 대신 용어 직접 붙여 넣기"):
        text = st.text_area("용어 목록 (한 줄에 하나)", height=160, placeholder="금융기관\n기준금리\n이체한도")
        pasted = st.button("붙여 넣은 용어 확인", key="paste_go")

    rows, term_col = [], "term"
    try:
        if pasted and text.strip():
            rows = [{"term": t.strip()} for t in text.splitlines() if t.strip()]
        elif link:
            with st.spinner("시트 읽는 중…"):
                rows, term_col = read_sheet(link)
    except Exception as e:  # noqa: BLE001
        st.error(str(e))

    if rows:
        unique = list(dict.fromkeys(r[term_col].strip() for r in rows))  # 같은 용어는 한 번만 조회
        if DEMO:
            sample = {v.term: v for v, _ in SAMPLE}
            found = {t: sample.get(t, Verdict(t, "none")) for t in unique}
            errs = []
        else:
            found, errs = {}, []
            bar = st.progress(0.0, text=f"0 / {len(unique)}")
            for i in range(0, len(unique), CHUNK):
                part = unique[i:i + CHUNK]
                verdicts, e = check_list(part, keys)
                found.update(zip(part, verdicts))
                errs += e
                done = min(i + CHUNK, len(unique))
                bar.progress(done / len(unique), text=f"{done} / {len(unique)}")
            bar.empty()

        table = [{**r, "판정": found[r[term_col].strip()].label,
                  "원칙 표기": found[r[term_col].strip()].standard or "",
                  "허용 표기": found[r[term_col].strip()].allowed or "",
                  "사전 표제어": found[r[term_col].strip()].raw or "",
                  "근거 사전": ", ".join(found[r[term_col].strip()].dicts)} for r in rows]

        counts = {}
        for v in found.values():
            counts[v.label] = counts.get(v.label, 0) + 1
        st.markdown(f'<p class="summary">용어 {len(unique)}개 · '
                    + " · ".join(f"{escape(k)} {n}" for k, n in counts.items()) + "</p>",
                    unsafe_allow_html=True)
        st.dataframe(table, width="stretch", hide_index=True)
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(table[0].keys()))
        w.writeheader()
        w.writerows(table)
        st.download_button("CSV로 받기", buf.getvalue().encode("utf-8-sig"),
                           file_name="spacing_result.csv", mime="text/csv")
        if errs:
            st.warning("\n".join(f"- {e}" for e in sorted(set(errs))))

# ── 안내 카드 ─────────────────────────────────────
rows_html = "".join(
    f'<div class="row"><span class="dot {k}"></span><b>{escape(LABELS[k])}</b>'
    f'<span class="desc">{escape(GUIDE[k])}</span></div>'
    for k in ("both", "spaced", "joined", "none")
)
st.markdown(f'<div class="guide"><h3>결과는 어떻게 확인하나요?</h3>{rows_html}'
            f'<p class="src">{escape(SOURCE_NOTE)}</p></div>', unsafe_allow_html=True)
