# BE PR #9 — SaaS Info MCP 서버

> **상태: 머지 전 (OPEN, Draft).** 내용이 바뀔 수 있다.
> 이 파일은 [`plan.md`](../plan.md)와 같은 기준이 아니다. 이 파일의 내용은 PR 본문에서 가져왔다.
> 기획자의 원문이 있는 결정은 `plan.md`에만 있다.

| 항목 | 값 |
| --- | --- |
| PR | [Moadm-harness/BE.moadm#9](https://github.com/Moadm-harness/BE.moadm/pull/9) |
| 이슈 | BE #2 |
| 상태 | OPEN (Draft) |
| 관련 기획 | D-04 `[Assumption]` |

## 한 줄 정의

Streamable HTTP MCP 서버다. 11개 SaaS provider의 장점, 단점, 리뷰를 AI 도구에게 준다.

## MCP

- 엔드포인트: `POST /mcp`. stateless다.
- PR #8의 서버(`cmd/server`)에 mount한다. 서버는 1개다.
- tool 4개:

| tool | 하는 일 `[Assumption]` |
| --- | --- |
| `list_providers` | provider 목록을 준다. |
| `get_provider` | provider 1개의 상세를 준다. |
| `compare_providers` | provider를 비교한다. |
| `search_reviews` | 리뷰를 찾는다. `limit` 기본 10, 최대 20. |

- tool input schema가 틀리면 -32602 protocol error를 준다.
- instructions에 provider id를 넣지 않는다. "`list_providers`로 확인" 안내만 넣는다.

## 데이터

- 저장소: SQLite. PR #8과 같은 DB를 쓴다. 마이그레이션은 `0002_saasinfo.sql`이다.
- 시드: provider 11개. provider당 리뷰 8~10건. 시드는 JSON이다(`internal/saasinfo/seed/data/*.json`).
- 시드 테이블(`providers`, `provider_points`, `reviews`)은 서버가 시작할 때마다 전체를 교체한다.
- 추가 필드: `pricing_source_url`(가격 출처), `key_prefix`.
- `korea_region`은 문자열이다.

## 인증과 구독 (통합 후 기준)

- 인증: PR #8의 계정 키(`POST /v1/account/key`)를 쓴다.
- 구독: `account_subscriptions` 테이블에 계정과 Paddle 구독을 연결한다. 관리자 CLI는 `cmd/subscription link/unlink/list`다.
- Paddle Billing으로 구독을 검증한다.
  - 상태는 `active`, `trialing`만 허용한다.
  - price는 `MOADM_PADDLE_ALLOWED_PRICE_IDS`에 있는 것만 허용한다.
- Paddle 응답 분류:
  - 404 → 구독 거부. 거부 판정을 5분 동안 캐시한다.
  - 401, 403, 429, 그 밖의 4xx, 5xx, timeout, 파싱 실패 → 장애.
  - 200이지만 id/status가 비었거나 맞지 않음 → 장애. 거부 캐시를 하지 않는다.
- 캐시: 5분 동안 신선하다. Paddle 장애 때는 1시간까지 오래된 캐시를 쓴다. 캐시가 없으면 503이다.
- 장애 직후 30초 동안 Paddle을 호출하지 않는다.
- 같은 구독의 동시 호출은 1회로 합친다(`singleflight`).

## 에러

본문은 PR #8과 같은 `{"code","message"}`다.

| status | code | 비고 |
| --- | --- | --- |
| 401 | `INVALID_ACCOUNT_KEY` | |
| 403 | `SUBSCRIPTION_REQUIRED` | |
| 503 | `SUBSCRIPTION_CHECK_UNAVAILABLE` | `Retry-After: 60` |
| 503 | `SAASINFO_DISABLED` | `Retry-After` 없음. Paddle 설정이 없을 때. |

- 본문 상한은 64KB다(PR #8 전역 설정). 선언 크기가 넘으면 인증 전에 413을 준다.
- Authorization 헤더가 2개면 첫 값을 쓴다.
- 키 조회에서 DB 오류가 나면 500이다.
- panic: MCP tool은 `internal error`를 준다. 구독 검증은 장애(503)로 본다.

## 설정

- `MOADM_PORT`, `MOADM_DB_PATH`, `MOADM_PADDLE_*`. 모두 선택이다.
- Paddle 설정이 없으면 `/mcp`만 503이다. 다른 API는 동작한다.
- `PADDLE_ENV`가 허용값(`sandbox`, `production`) 밖이면 서버가 시작하지 않는다.
- `PADDLE_BASE_URL` 오류 메시지에서 userinfo는 가린다.

## 남은 확인

- `https://`가 없는 `user:secret@host` 형태의 `PADDLE_BASE_URL`은 오류 메시지에 그대로 나온다. 가릴지 결정이 필요하다.
- PR 본문의 "배포 주의" 부분은 통합 전 내용이다(`api_keys`, `DB_PATH`, 필수 env 2개). 통합 후 기준은 위 "설정"이다. `[Assumption]`

## 알려진 한계

- `-race`를 실행하지 않았다(Windows에 cgo 없음).
- 실제 Paddle sandbox와 연동하지 않았다. fake Paddle로만 검증했다.
- graceful shutdown은 unit 테스트만 있다.
- 운영 노트: MCP SDK의 localhost 보호가 기본으로 켜져 있다. 리버스 프록시가 원본 Host를 유지하고 `127.0.0.1`로 넘기면 모든 요청이 403이다. 프록시에서 Host를 `localhost`로 바꾸거나, 서버를 비루프백 주소로 바인딩한다.
