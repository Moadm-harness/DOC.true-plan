# BE PR #8 — 나만의 AI Kit 만들기 백엔드 API

> **상태: 구현됨 (merged).** 이 파일은 [`plan.md`](../plan.md)와 같은 기준이 아니다.
> 이 파일의 내용은 PR 본문에서 가져왔다. 대부분 AI가 제안하고 사용자가 Plan 승인으로 확정한 구현 결정이다.
> 기획자의 원문이 있는 결정은 `plan.md`에만 있다.

| 항목 | 값 |
| --- | --- |
| PR | [Moadm-harness/BE.moadm#8](https://github.com/Moadm-harness/BE.moadm/pull/8) |
| 이슈 | BE #3, [FE #1](https://github.com/Moadm-harness/FE.moadm/issues/1) |
| 상태 | MERGED (2026-11-29 09:30 KST) |
| 관련 기획 | D-02, D-06, D-07, D-13, D-14 `[Assumption]` |

## 범위

- 계정 가입과 로그인
- 설문 조회, 조합 결과 보기
- AI Kit 저장, 목록, 조회, 수정, 삭제
- 연결 명령어 발급
- 계정의 키 상태 조회, 교체, 폐기
- AI Kit 구성표 원격 조회

## API (14개)

| Method | Path | 인증 | 설명 |
| --- | --- | --- | --- |
| POST | /v1/auth/signup | 없음 | 가입 |
| POST | /v1/auth/login | 없음 | 로그인 (JWT 발급) |
| GET | /v1/survey | JWT | 설문 정의 조회 |
| POST | /v1/kits/preview | JWT | 답변으로 조합 결과 보기 (저장하지 않음) |
| POST | /v1/kits | JWT | AI Kit 저장 |
| GET | /v1/kits | JWT | 내 AI Kit 목록 |
| GET | /v1/kits/{kitId} | JWT(소유자) | AI Kit 조회 |
| PUT | /v1/kits/{kitId} | JWT(소유자) | AI Kit 수정 (이름, 답변) |
| DELETE | /v1/kits/{kitId} | JWT(소유자) | AI Kit 삭제 |
| POST | /v1/kits/{kitId}/connection | JWT(소유자) | 연결 명령어 발급 |
| GET | /v1/account/key | JWT | 계정의 키 상태 조회 |
| POST | /v1/account/key | JWT | 계정의 키 교체 (이전 키 무효) |
| DELETE | /v1/account/key | JWT | 계정의 키 폐기 |
| GET | /v1/remote/kits/{kitId} | 계정의 키 | AI Kit 구성표 원격 조회 |

`GET /healthz`(인증 없음)도 있다.

## 동작 정의

### AI Kit

- `name`만 바꾸면 `version`은 그대로다. `answers`를 바꾸면 `version`이 1 오른다.
- 삭제는 행을 실제로 지운다. soft delete가 아니다.
- 조회는 저장한 스냅샷을 준다. 원격 조회만 현재 카탈로그로 해석한다.
- 원격 조회는 검수가 안 된 외부 조각을 뺀다. 뺀 내용은 `warnings`에 쓴다.

### 조합 규칙

- 적용 순서: 검수 제외 → `replace` → `imply` → `exclusive` → `mode`.
- 설문 데이터는 내장 `survey.json`이다. 이 데이터는 [`unconfirmed/survey.md`](../unconfirmed/survey.md)의 미확정 초안이다.
- 초안 데이터의 외부 조각은 모두 `vetted: true`다. `unsupportedTools`는 비어 있다. `instruction`은 초안의 "하는 일" 문장이다.
- 서버를 조립할 때 설문 데이터를 검사한다. 데이터가 틀리면 서버가 시작하지 않는다.

### 연결 명령어 (D-07 관련)

- 연결 명령어는 `curl` 1줄이다. 프롬프트는 한국어 안내문이다.
- `prompt`는 AI 도구에게 이것을 요구한다: "사용자에게 먼저 보여 주고 확인을 받는다."

### 계정과 키 (D-06 관련)

- 이메일은 ASCII만 받는다. 비밀번호는 8~72바이트다.
- JWT 유효 시간은 24시간이다. `iss`를 검사한다. 시계 오차는 30초까지 허용한다.
- 계정당 키는 1개다. 상태 조회는 키의 원문을 주지 않는다.
- 키는 AES-256-GCM으로 암호화해서 저장한다. HKDF-SHA256, 무작위 nonce, AAD=`account_id`를 쓴다.
- `MOADM_KEY_ENCRYPTION_SECRET`은 JWT 비밀값과 따로 둔다.

### 공통

- API의 Method, Path, 필드 이름, status code, 에러 코드 이름은 REST 관례를 따른다.
- 에러 본문은 `{"code","message"}`다. 원본 에러를 넣지 않는다.
- 본문 상한은 64KB다. 모르는 JSON 필드는 거부한다. 404와 405도 JSON으로 준다.
- bcrypt cost는 12다. 동시 실행 수를 제한한다. 5초를 기다려도 차례가 오지 않으면 503 `SERVICE_BUSY`를 준다.
- 응답에 `Cache-Control: no-store`를 준다. 로그인 응답도 포함한다.
- CORS는 `MOADM_CORS_ALLOWED_ORIGINS`로 켠다. 기본은 꺼짐이다.
- middleware 순서: `body_limit → access_log → recover → headers → cors → mux`.
- 환경 변수의 앞뒤 공백은 지운다. 값 가운데의 공백은 에러다.

## 기술 구성

- Go 표준 라이브러리(`net/http`, `database/sql`) 중심이다.
- 외부 모듈 3개: `modernc.org/sqlite`, `golang.org/x/crypto`, `golang-jwt/jwt/v5`.
- 저장소: SQLite (WAL).
- 필수 환경 변수: `MOADM_JWT_SECRET`, `MOADM_KEY_ENCRYPTION_SECRET`.

## 기획 확인이 필요한 것

- 연결 명령어(`curl ...`)는 POSIX 셸용이다. Windows PowerShell 5.1에서 `curl`은 다른 명령이다. D-08(대상은 일반인)과 같이 봐야 한다.
- 초안 문구: `connect-*` 조각의 설명에 "외부 MCP는 검수가 필요하다"가 있다.
- 초안 문구: "중요한 것만 물어봅니다" 선택지에 조각이 없다.

## 알려진 한계

- 로그인 횟수 제한이 없다.
- 갱신 토큰이 없다.
- 이메일 인증이 없다.
- 설문 데이터는 미확정 초안이다.
