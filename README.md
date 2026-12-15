# 용어 띄어쓰기 검색 (Python · Streamlit 초안)

법령용어·경제용어를 검색하면 국어사전 기준 표준 띄어쓰기만 보여 줘요.
용어 목록을 붙여 넣어 한꺼번에 판정하고 CSV로 받을 수도 있어요 (띄어쓰기 DB 구축용).

## 파일 구성 — 고칠 곳별로 나눠 둠

| 파일 | 하는 일 | 이럴 때 고치세요 |
|---|---|---|
| `spacing.py` | 띄어쓰기 판정 규칙 (`^`, 공백, `-` 해석) | 판정 기준·라벨을 바꾸고 싶을 때 |
| `sources.py` | 외부 API 호출 (법제처, ECOS, 우리말샘, K-term) | 출처를 추가·교체하거나 응답 구조가 다를 때 |
| `core.py` | 검색 흐름 (후보 수집 → 사전 조회 → 판정) | 조회 개수(`MAX_TERMS`)·병합 방식을 바꿀 때 |
| `app.py` | Streamlit 화면 | 화면 문구·배치를 바꿀 때 |

## 판정 기준

| 사전 표제어 | 판정 | 표시 |
|---|---|---|
| `금융^기관` | 띄어 씀 원칙 · 붙여 씀 허용 | 금융 기관 / 허용: 금융기관 |
| 공백 포함 | 띄어 씀 | 그대로 |
| 한 단어 | 붙여 씀 | 그대로 |
| 일치 없음 | 사전 미등재 | 출처 표기 그대로 |

용어와 사전 표제어는 공백·`^`·`-`·`·`을 모두 뺀 형태로 비교해요.

## 실행

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # 키 입력
streamlit run app.py
```

키가 없으면 예시 결과로 화면만 보여 줘요. 사전 키(우리말샘·K-term) 중 하나만 있어도 동작해요.

## 인증키 (모두 무료)

- `LAW_OC`: open.law.go.kr 가입 → 가입 이메일의 @ 앞부분. 호출할 서버 IP/도메인 등록 필요
- `ECOS_KEY`: ecos.bok.or.kr/api → 인증키 신청
- `OPENDICT_KEY`: opendict.korean.go.kr → Open API 인증키 신청
- `KTERM_KEY`: kli.korean.go.kr/term → 회원가입 후 인증키 신청

## Streamlit Cloud 배포

GitHub에 올린 뒤 share.streamlit.io에서 `app.py` 선택 → Advanced settings → Secrets에
`secrets.toml` 내용을 그대로 붙여 넣으면 돼요.

## 확인이 필요한 부분

- 외부 API는 작업 환경에서 직접 호출해 보지 못했고, 가짜 응답으로 판정 로직만 검증했어요.
  첫 실행 때 응답이 이상하면 `sources.py`에서 `print(data)`로 실제 구조를 확인하세요.
- 법제처 API는 등록한 IP에서만 응답해요. 로컬 PC에서는 내 공인 IP를 등록하면 되고,
  Streamlit Cloud는 IP가 고정되지 않아 막힐 수 있어요.
