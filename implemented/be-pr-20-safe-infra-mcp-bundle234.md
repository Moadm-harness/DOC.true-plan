# BE PR #20 — Safe Infra MCP 서버 (묶음 2·3·4)

> **상태: 머지됨 (MERGED).** merge 커밋은 `372c1a1`이다.
> 이 파일은 [`plan.md`](../plan.md)와 같은 기준이 아니다. 이 파일의 내용은 PR 본문과 머지된 코드에서 가져왔다.
> 기획자의 원문이 있는 결정은 `plan.md`에만 있다.
> 묶음 1은 [`be-pr-11-safe-infra-mcp.md`](be-pr-11-safe-infra-mcp.md)에 있다. 이 파일은 그 뒤에 추가한 것만 쓴다.

| 항목 | 값 |
| --- | --- |
| PR | [Moadm-harness/BE.moadm#20](https://github.com/Moadm-harness/BE.moadm/pull/20) |
| 이슈 | BE #6 (이 PR로 닫혔다) |
| 상태 | MERGED |
| 관련 기획 | D-05 `[Assumption]` |
| FE 알림 | [Moadm-harness/FE.moadm#3의 코멘트](https://github.com/Moadm-harness/FE.moadm/issues/3#issuecomment-7249208801) |

## 한 줄 정의

Safe Infra MCP 서버에 GCP 조회, 태그·라벨 설정과 인스턴스 시작, Paddle 구독 확인을 추가했다. tool은 16개에서 45개가 됐다.

## 범위

- 포함: GCP 서비스 계정 키의 등록, GCP 조회 tool, 수정 tool, 중지와 삭제 tool의 차단, 수정 실행의 감사 로그, 구독 확인, 구독 연결 CLI.
- 포함하지 않음: NCP와 다른 클라우드, 태그·라벨의 삭제, 중지와 삭제의 실행, Paddle 결제 화면과 webhook(BE 이슈 #4), 다른 서비스의 계정과의 통합, Key Vault(BE PR #13)와의 연동, FE 화면.

## GCP

- 사용자가 서비스 계정 키 파일(JSON)의 내용을 REST API로 등록한다(`POST /cloud-credentials`, `provider`는 `gcp`).
- 서버는 그 키로 토큰을 1번 받아서 키를 확인한다. 확인에 실패하면 저장하지 않는다.
- JSON 전체를 AES-256-GCM으로 암호화해서 저장한다. private key는 응답, 로그, MCP 결과에 넣지 않는다.
- JSON의 `token_uri`가 Google의 기본 주소가 아니면 등록을 거부한다. 서버는 토큰 요청을 코드에 고정한 주소로만 보낸다.
- 모든 GCP tool은 `region`이 필수다.
  - 인스턴스: 그 region의 모든 zone을 조회한다. `id`는 `{zone}/{name}`이다.
  - 버킷, Cloud SQL, 서브넷: 그 region의 것만 준다.
  - 네트워크, 방화벽: 전역 자원이다. region과 관계없이 모두 준다.
- multi-region과 dual-region 버킷은 목록에 나오지 않는다.
- GCP 오류 코드는 `GCP_AUTH_FAILED`, `GCP_ACCESS_DENIED`, `GCP_THROTTLED`, `GCP_ERROR`다.

## MCP tool (추가한 29개)

| 종류 | tool | 하는 일 |
| --- | --- | --- |
| 조회 | `gcp_list_instances`, `gcp_get_instance` | Compute Engine 인스턴스의 목록과 상세를 준다. |
| 조회 | `gcp_list_buckets`, `gcp_get_bucket` | Cloud Storage 버킷의 목록과 상세를 준다. |
| 조회 | `gcp_list_sql_instances`, `gcp_get_sql_instance` | Cloud SQL 인스턴스의 목록과 상세를 준다. |
| 조회 | `gcp_list_networks`, `gcp_get_network`, `gcp_list_subnets`, `gcp_get_subnet`, `gcp_list_firewalls`, `gcp_get_firewall` | 네트워크의 목록과 상세를 준다. |
| 수정 | `aws_tag_ec2_instance`, `aws_tag_s3_bucket`, `aws_tag_rds_instance`, `aws_tag_vpc`, `aws_tag_subnet`, `aws_tag_security_group` | 태그를 추가하거나 값을 바꾼다. |
| 수정 | `gcp_label_instance`, `gcp_label_bucket`, `gcp_label_sql_instance` | 라벨을 추가하거나 값을 바꾼다. |
| 수정 | `aws_start_ec2_instance`, `gcp_start_instance` | 인스턴스를 시작한다. |
| 크리티컬 | `aws_stop_ec2_instance`, `gcp_stop_instance` | 차단한다. 클라우드를 호출하지 않는다. |
| 크리티컬 | `gcp_delete_instance`, `gcp_delete_bucket`, `gcp_delete_sql_instance`, `gcp_delete_firewall` | 차단한다. 클라우드를 호출하지 않는다. |

- 전체 45개: 조회 24, 수정 11, 크리티컬 10.
- GCP의 네트워크, 서브넷, 방화벽은 라벨을 지원하지 않는다. 그래서 라벨 tool이 없다.

## 수정 tool의 규칙

- 태그와 라벨은 추가와 변경만 한다. 삭제는 할 수 없다. 한 번에 1~10개다.
- 결과에 설정한 값과 이전 값을 준다. 사용자가 이전 값으로 되돌릴 수 있다.
- 시작 tool은 먼저 상태를 조회한다. 이미 실행 중이면 시작을 호출하지 않는다.
- 수정 tool은 확인 절차 없이 바로 실행한다.
- 수정 실행은 감사 로그에 남긴다(사용자, tool, 인자, 시각, 결과 `success` 또는 `failed`). 차단한 호출의 결과는 `blocked`다.
- 중지는 실행하지 않는다. 크리티컬 tool로 등록해서 차단한다.

## 구독 확인

- 모든 tool 호출 전에 구독을 확인한다. 순서는 토큰 → 구독 → 인자 → 별칭 → 실행이다.
- 운영자가 CLI로 사용자의 이메일과 Paddle 구독 ID를 연결한다: `safeinfra subscription link|unlink|list`. 사용자 1명에 구독 1개다.
- 판정 규칙은 BE PR #9(SaaS Info MCP)와 같다. 같은 코드(`internal/auth`의 구독 판정, `internal/paddle`)를 쓴다.
  - 상태가 `active` 또는 `trialing`이고 price가 허용 목록에 있으면 허용한다.
  - 판정을 5분 동안 캐시한다. Paddle 장애 때는 1시간 안의 이전 판정을 쓴다.
- 연결이 없거나 구독이 유효하지 않으면 `SUBSCRIPTION_REQUIRED`다. Paddle을 확인할 수 없고 이전 판정도 없으면 `SUBSCRIPTION_CHECK_UNAVAILABLE`이다.
- 구독이 거부되면 클라우드를 호출하지 않고 감사 로그도 남기지 않는다.
- 설정: `PADDLE_API_KEY`, `PADDLE_ALLOWED_PRICE_IDS`, `PADDLE_ENV`(기본 `sandbox`), `PADDLE_BASE_URL`.
  - 운영 환경(`SAFEINFRA_ENV=prod`)에서 Paddle 설정이 없으면 서버가 시작하지 않는다.
  - 개발 환경(`dev`)에서 없으면 구독 확인을 끄고 항상 허용한다.
- 결제 화면, webhook, 구독 상태의 저장은 없다. BE 이슈 #4의 범위다.

## 기획과 다른 점 `[Assumption]`

- D-05의 원문은 "서비스 중지 같은 파괴적 동작을 차단하고 읽기 전용 접근을 허용"한다고 쓴다. 이 PR은 읽기가 아닌 동작 2종류(태그·라벨 설정, 인스턴스 시작)를 실행한다. BE 이슈 #6의 본문("일부 가벼운 기능의 수정")이 근거다. 중지는 D-05대로 차단한다.
- BE 이슈 #6의 본문에는 NCP가 있다. 구현하지 않았다. 이슈는 이 PR로 닫혔다.
- BE 이슈 #6의 "구독제"를 "운영자가 구독 ID를 연결"하는 방식으로 구현했다. 사용자가 직접 결제하는 흐름은 없다.
- 차단하는 동작의 목록(삭제 8개, 중지 2개)과 허용하는 수정의 목록은 PR의 작성자가 인터뷰에서 고른 구현 결정이다. `plan.md`에 없다.

## 남은 확인

- 실제 GCP, AWS, Paddle에 대한 호출을 확인하지 않았다. 테스트는 가짜 클라우드와 가짜 Paddle을 쓴다. 수동 확인이 필요하다.
- 이 PR은 검증 깊이 quick으로 만들었다. Plan 리뷰, 실제 서버 E2E, Read-back을 실행하지 않았다. 독립 리뷰는 scope 리뷰 1회다(높음·중간 결함 없음).
- `PADDLE_ENV`의 기본값이 `sandbox`다. 운영 key를 쓰면 `production`으로 설정해야 한다.
- D-06(키 관리 서비스), Key Vault(BE PR #13)와 이 서버의 키 저장의 관계를 정하지 않았다.
- 다른 서비스의 계정(BE PR #8)과 이 서버의 계정을 합칠지 정하지 않았다.

## 알려진 한계

- 버킷과 Cloud SQL의 라벨, S3의 태그는 "읽기 → 합치기 → 쓰기"다. 동시에 바꾸면 나중 쓰기가 이긴다.
- GCP는 tool 호출마다 토큰을 새로 받는다.
- 점이 있는 긴 버킷 이름(63자 초과)을 지원하지 않는다.
- 서비스 계정의 이메일을 따로 저장하지 않는다. 키 목록에는 project id와 키 id의 마지막 4글자만 보인다.
