# 금융 전문 용어 띄어쓰기 규범집

법령용어·경제용어를 검색하면 국어사전 기준 표준 띄어쓰기만 보여 줘요.
용어 목록을 붙여 넣어 한꺼번에 판정하고 CSV로 받을 수도 있어요 (띄어쓰기 DB 구축용).

## 파일 구성 — 고칠 곳별로 나눠 둠

| 파일 | 하는 일 | 이럴 때 고치세요 |
|---|---|---|
| `spacing.py` | 띄어쓰기 판정 규칙 (`^`, 공백, `-` 해석) | 판정 기준·라벨을 바꾸고 싶을 때 |
| `sources.py` | 외부 API 호출 (법제처, ECOS, 우리말샘, K-term) | 출처를 추가·교체하거나 응답 구조가 다를 때 |
| `core.py` | 검색 흐름 (후보 수집 → 사전 조회 → 판정) | 조회 개수(`MAX_TERMS`)·병합 방식을 바꿀 때 |
| `app.py` | Streamlit 화면 | 화면 문구·배치를 바꿀 때 |
| `style.css` | Streamlit 화면 | 화면의 디자인을 수정할 때 |

## 판정 기준

| 사전 표제어 | 판정 | 표시 |
|---|---|---|
| `금융^기관` | 띄어쓰기 원칙, 붙여쓰기 허용 | 금융 기관 / 허용: 금융기관 |
| 공백 포함 | 띄어쓰기 | 그대로 |
| 한 단어 | 붙여쓰기 | 그대로 |
| 일치 없음 | 사전에 등록되어 있지 않음 | 출처 표기 그대로 |

용어와 사전 표제어는 공백·`^`·`-`·`·`을 모두 뺀 형태로 비교해요.

## 실행

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # 키 입력
streamlit run app.py
```

키가 없으면 예시 결과로 화면만 보여 줘요. 사전 키(우리말샘·K-term) 중 하나만 있어도 동작해요.

## 인증키 등록 방법

- `LAW_OC`: open.law.go.kr 가입 → 가입 이메일의 @ 앞부분. 호출할 서버 IP/도메인 등록 필요
- `ECOS_KEY`: ecos.bok.or.kr/api → 인증키 신청
- `OPENDICT_KEY`: opendict.korean.go.kr → Open API 인증키 신청
- `KTERM_KEY`: kli.korean.go.kr/term → 회원가입 후 인증키 신청
