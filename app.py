"""용어 띄어쓰기 검색 — Streamlit 화면.

실행: streamlit run app.py
인증키: .streamlit/secrets.toml (예시는 secrets.toml.example)
"""
import csv
import io

import streamlit as st

from core import Keys, check_list, search
from sheet import TERM_COLUMN, read_sheet
from spacing import Verdict

CHUNK = 20  # 다량 확인 때 한 번에 조회할 용어 수 (진행률 표시 단위)

st.set_page_config(page_title="용어 띄어쓰기 검색", page_icon="🔎", layout="centered")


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

BADGE = {"both": "🔵", "spaced": "🟣", "joined": "⚪", "none": "⬜"}

SAMPLE = [  # 미리보기용 예시 (실제 API 결과 아님)
    (Verdict("금융기관", "both", "금융 기관", "금융기관", "금융^기관", ["우리말샘"]), ["법령용어", "경제용어"]),
    (Verdict("기준금리", "both", "기준 금리", "기준금리", "기준^금리", ["우리말샘"]), ["경제용어"]),
    (Verdict("담보", "joined", "담보", None, "담보", ["우리말샘"]), ["법령용어"]),
    (Verdict("선량한관리자의주의의무", "none"), ["법령용어"]),
]


@st.cache_data(ttl=86400, show_spinner=False)
def cached_search(q, scope):
    rows, errs = search(q, scope, keys)
    return [(r.verdict, r.sources) for r in rows], errs


def show(verdict: Verdict, tags: list[str]):
    with st.container(border=True):
        left, right = st.columns([3, 2])
        main = verdict.standard or verdict.term
        left.markdown(f"### {main}")
        if verdict.status == "both":
            left.caption(f"허용: **{verdict.allowed}**")
        elif verdict.status == "none":
            left.caption("사전에 일치하는 표제어가 없어 출처 표기 그대로 표시")
        right.markdown(f"{BADGE[verdict.status]} **{verdict.label}**")
        meta = " · ".join(tags + [f"사전: {d}" for d in verdict.dicts])
        right.caption(meta)
        if verdict.standard:
            left.code(verdict.standard, language=None)  # 우측 상단 아이콘으로 복사


st.title("용어 띄어쓰기 검색")
st.caption("법령용어·경제용어의 국어사전 기준 띄어쓰기만 보여 줍니다.")
if DEMO:
    st.info("인증키가 없어 **예시 결과**를 보여 주고 있어요. `.streamlit/secrets.toml`에 키를 넣으면 실제 API로 조회해요.")

tab1, tab2 = st.tabs(["검색", "목록 한꺼번에 확인"])

with tab1:
    with st.form("search"):
        q = st.text_input("검색어", placeholder="예: 금융기관, 기준금리")
        scope_label = st.radio("범위", ["전체", "법령용어", "경제용어"], horizontal=True)
        submitted = st.form_submit_button("검색", type="primary")
    scope = {"전체": "all", "법령용어": "law", "경제용어": "econ"}[scope_label]

    if submitted and q.strip():
        if DEMO:
            want = {"law": "법령용어", "econ": "경제용어"}.get(scope)
            rows = [(v, t) for v, t in SAMPLE if want is None or want in t]
            errs = []
        else:
            with st.spinner("찾는 중…"):
                rows, errs = cached_search(q.strip(), scope)
        st.write(f"‘{q}’ 관련 용어 {len(rows)}개")
        for v, t in rows:
            show(v, t)
        if errs:
            st.warning("일부 출처를 불러오지 못했어요\n\n" + "\n".join(f"- {e}" for e in errs))

with tab2:
    how = st.radio("입력 방식", ["스프레드시트 링크", "직접 붙여 넣기"], horizontal=True)
    rows, term_col = [], "term"
    if how == "스프레드시트 링크":
        st.caption(f"구글 스프레드시트 첫 행에 **{TERM_COLUMN}** 열을 두고, 공유를 '링크가 있는 모든 사용자 - 뷰어'로 설정하세요. "
                   "링크에 탭 번호(#gid=...)가 있으면 그 탭을 읽어요.")
        link = st.text_input("스프레드시트 링크", placeholder="https://docs.google.com/spreadsheets/d/...")
    else:
        text = st.text_area("용어 목록 (한 줄에 하나)", height=180, placeholder="금융기관\n기준금리\n이체한도")

    if st.button("확인", type="primary", key="batch"):
        try:
            if how == "스프레드시트 링크":
                if not link.strip():
                    st.stop()
                with st.spinner("시트 읽는 중…"):
                    rows, term_col = read_sheet(link.strip())
            else:
                rows = [{"term": t.strip()} for t in text.splitlines() if t.strip()]
        except Exception as e:  # noqa: BLE001
            st.error(str(e))
            st.stop()

        if not rows:
            st.warning("확인할 용어가 없어요.")
            st.stop()

        # 같은 용어는 한 번만 조회
        unique = list(dict.fromkeys(r[term_col].strip() for r in rows))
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

        table = []
        for r in rows:
            v = found[r[term_col].strip()]
            table.append({**r, "판정": v.label, "원칙 표기": v.standard or "", "허용 표기": v.allowed or "",
                          "사전 표제어": v.raw or "", "근거 사전": ", ".join(v.dicts)})

        counts = {}
        for v in found.values():
            counts[v.label] = counts.get(v.label, 0) + 1
        st.write(f"용어 {len(unique)}개 확인 · " + " · ".join(f"{k} {n}" for k, n in counts.items()))
        st.dataframe(table, width="stretch", hide_index=True)
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(table[0].keys()))
        w.writeheader()
        w.writerows(table)
        st.download_button("CSV로 받기", buf.getvalue().encode("utf-8-sig"),
                           file_name="spacing_result.csv", mime="text/csv")
        st.caption("원래 시트의 열은 그대로 두고 오른쪽에 판정 결과 열을 붙였어요. 시트에 그대로 붙여 넣을 수 있어요.")
        if errs:
            st.warning("\n".join(f"- {e}" for e in sorted(set(errs))))

with st.expander("결과 읽는 법"):
    st.markdown(
        "- 🔵 **띄어 씀 원칙 · 붙여 씀 허용**: 사전 표제어에 `^`가 있는 전문 용어 (예: 금융^기관)\n"
        "- 🟣 **띄어 씀**: 사전에 띄어 쓴 구로만 올라 있음\n"
        "- ⚪ **붙여 씀 (한 단어)**: 사전에 한 단어로 올라 있음\n"
        "- ⬜ **사전 미등재**: 우리말샘·K-term에 일치하는 표제어 없음\n\n"
        "용어 출처: 법제처 법령용어, 한국은행 ECOS 통계용어사전 · "
        "띄어쓰기 기준: 국립국어원 우리말샘, K-term"
    )
