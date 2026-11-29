# BE PR #11 — Safe Infra MCP 서버 (묶음 1/4)

> **상태: 머지됨 (MERGED).** merge 커밋은 `f7fb500`이다.
> 이 파일은 [`plan.md`](../plan.md)와 같은 기준이 아니다. 이 파일의 내용은 PR 본문과 머지된 코드에서 가져왔다.
> 기획자의 원문이 있는 결정은 `plan.md`에만 있다.

| 항목 | 값 |
| --- | --- |
| PR | [Moadm-harness/BE.moadm#11](https://github.com/Moadm-harness/BE.moadm/pull/11) |
| 이슈 | BE #6 (묶음 1/4. 이슈는 열려 있다) |
| 상태 | MERGED |
| 관련 기획 | D-05 `[Assumption]` |
| FE 이슈 | [Moadm-harness/FE.moadm#3](https://github.com/Moadm-harness/FE.moadm/issues/3) |

## 한 줄 정의

사용자의 AWS 자원을 조회하는 Streamable HTTP MCP 서버다. 크리티컬 작업 tool은 AWS를 호출하지 않고 경고를 준다.

## 범위

- 이 PR은 4개 묶음 중 1번이다.
- 포함: 서버, 이메일 링크 로그인, OAuth 2.1 인가, AWS 키의 암호화 저장, AWS 조회 tool, 크리티컬 tool의 차단, 감사 로그, 구독 확인 인터페이스.
- 포함하지 않음: GCP와 NCP 조회(묶음 2), 되돌릴 수 있는 수정 tool(묶음 3), Paddle 구독 확인(묶음 4), FE 화면.
- 구독 확인은 인터페이스만 있다. 지금의 구현은 항상 허용한다.

## 서버

- 실행 파일은 `cmd/safeinfra`다. PR #8, #9의 서버(`cmd/server`)와 다른 프로세스다.
- 코드는 `internal/safeinfra/` 아래에 있다. PR #8, #9의 패키지를 쓰지 않는다.
- DB는 SQLite 파일 1개다(기본 `./safeinfra.db`). PR #8, #9의 DB와 다른 파일이다.
- 계정도 다르다. PR #8의 계정(가입, 비밀번호)과 연결하지 않았다.
- 서버 인스턴스는 1개만 실행한다.

## 로그인

- 비밀번호가 없다. 이메일로 로그인 링크를 보낸다.
- 링크는 `{FE}/auth/verify?token=...`이다. 15분 동안, 1번만 쓸 수 있다.
- 처음 보는 이메일은 링크를 확인할 때 계정이 생긴다.
- 같은 이메일은 1분에 1번만 링크를 요청할 수 있다. IP 단위의 제한은 없다.
- FE는 JWT(15분)와 refresh token(30일, 쓸 때마다 교체)을 받는다.
- 이미 쓴 refresh token을 다시 쓰면 401이다. 처음 쓴 때부터 30초가 지난 뒤에 다시 쓰면 그 로그인에서 나온 토큰을 모두 폐기한다.
- 메일 발송은 SMTP다. 개발 환경(`SAFEINFRA_ENV=dev`)에서만 링크를 로그로 출력하는 방식을 쓸 수 있다.

## AWS 키

- 사용자가 access key와 secret을 REST API로 등록한다. MCP tool로는 등록하지 않는다.
- 서버는 STS로 키를 확인한 뒤에 저장한다. 확인에 실패하면 저장하지 않는다.
- secret은 AES-256-GCM으로 암호화한다. 마스터 키는 환경 변수다.
- access key id는 평문으로 저장한다. 응답에는 마지막 4글자만 보인다.
- secret은 응답, 로그, MCP 결과에 넣지 않는다.
- 사용자 1명이 키를 여러 개 등록할 수 있다. 키마다 별칭이 있다.
- 다른 사용자의 키는 "없음"으로 처리한다.

## MCP

- 엔드포인트: `POST /mcp`. stateless다.
- 인증은 OAuth 2.1이다. 서버가 인가 서버의 API를 제공한다.
  - 동적 클라이언트 등록을 누구나 할 수 있다.
  - PKCE S256이 필수다.
  - 동의 화면은 FE가 만든다(`{FE}/oauth/consent?request_id=...`).
  - access token은 1시간, refresh token은 30일이다.
- 모든 tool은 `credential_alias`와 `region`이 필수다.
- tool 16개:

| 종류 | tool | 하는 일 |
| --- | --- | --- |
| 조회 | `aws_list_ec2_instances`, `aws_get_ec2_instance` | EC2 인스턴스의 목록과 상세를 준다. |
| 조회 | `aws_list_s3_buckets`, `aws_get_s3_bucket` | 그 region의 S3 버킷의 목록과 상세를 준다. |
| 조회 | `aws_list_rds_instances`, `aws_get_rds_instance` | RDS 인스턴스의 목록과 상세를 준다. |
| 조회 | `aws_list_vpcs`, `aws_get_vpc`, `aws_list_subnets`, `aws_get_subnet`, `aws_list_security_groups`, `aws_get_security_group` | 네트워크의 목록과 상세를 준다. |
| 크리티컬 | `aws_terminate_ec2_instance`, `aws_delete_s3_bucket`, `aws_delete_rds_instance`, `aws_delete_security_group` | AWS를 호출하지 않는다. 경고를 주고 감사 로그를 남긴다. |

- 목록 tool은 `limit`(기본 50, 1~100)과 `cursor`를 받는다.
- 크리티컬 tool도 별칭을 먼저 확인한다. 별칭이 없으면 `CREDENTIAL_NOT_FOUND`를 주고 감사 로그를 남기지 않는다.
- 크리티컬 tool은 키를 복호화하지 않는다.
- 감사 로그는 차단한 크리티컬 호출만 저장한다(사용자, tool, 인자, 시각).
- 수정 tool은 없다.

## 에러

- REST 본문은 `{"code","message"}`다. OAuth 엔드포인트는 `{"error","error_description"}`이다.
- tool 오류는 HTTP 200 안의 `isError: true` 결과다.

| code | 뜻 |
| --- | --- |
| `CREDENTIAL_NOT_FOUND` | 그 별칭의 키가 없다. |
| `CREDENTIAL_UNREADABLE` | 저장된 키를 복호화할 수 없다. |
| `INVALID_ARGUMENT` | `region`, `limit`, `cursor`, `id`의 형식이 틀리다. |
| `CRITICAL_OPERATION_BLOCKED` | 크리티컬 tool이다. 실행하지 않았다. |
| `SUBSCRIPTION_REQUIRED` | 구독이 없다. 지금은 나오지 않는다. |
| `AWS_AUTH_FAILED`, `AWS_ACCESS_DENIED`, `AWS_THROTTLED` | AWS가 키, 권한, 호출 수를 거부했다. |
| `RESOURCE_NOT_FOUND` | 그 id의 자원이 없다. |
| `AWS_ERROR`, `INTERNAL_ERROR` | 그 밖의 AWS 오류, 서버 내부 오류. |

## 설정

- 환경 변수만 읽는다. env 파일을 읽지 않는다.
- 필수: `PUBLIC_BASE_URL`, `FE_BASE_URL`, `JWT_SECRET`(32바이트 이상), `CREDENTIAL_MASTER_KEY`(32바이트의 base64), `MAIL_DRIVER`.
- 선택: `SAFEINFRA_ENV`(기본 `prod`), `ADDR`(기본 `:8080`), `DATABASE_PATH`.
- 필수 값이 없으면 서버가 시작하지 않는다.
- 기본 포트가 `cmd/server`와 같다(8080). 함께 실행하면 `ADDR`을 바꾼다.

## 기획과 다른 점 `[Assumption]`

- D-05의 원문은 "서비스 중지 같은 파괴적 동작을 차단"한다고 쓴다. 이 PR은 삭제와 종료 tool 4개만 차단 대상으로 등록했다. 중지(stop) tool은 없다.
- BE 이슈 #6의 본문에는 GCP, NCP와 "가벼운 수정"이 있다. 이 PR에는 없다. 후속 묶음의 범위다.
- BE 이슈 #6의 본문에는 "구독제"가 있다. 이 PR은 구독을 확인하지 않는다.
- 로그인 방식(이메일 링크), OAuth 2.1, 키의 등록 방식, SQLite는 PR의 작성자가 인터뷰에서 고른 구현 결정이다. `plan.md`에 없다.

## 남은 확인

- 실제 AWS에 대한 키 등록과 조회를 확인하지 않았다. 테스트는 가짜 AWS를 쓴다. 수동 확인 1회가 필요하다.
- PR #8의 계정과 이 서버의 계정을 합칠지 정하지 않았다.
- D-06(키 관리 서비스)과 이 서버의 AWS 키 저장의 관계를 정하지 않았다.
- S3 region 값을 정규화하는 코드에 테스트가 없다.

## 알려진 한계

- IP 단위의 요청 제한이 없다.
- 마스터 키를 바꾸는 절차가 없다. 키를 바꾸면 저장된 AWS 키를 복호화할 수 없다.
- 토큰을 폐기해도 브라우저의 JWT는 최대 15분 동안 쓸 수 있다. MCP access token은 바로 쓸 수 없게 된다.
- 운영 노트: MCP SDK의 localhost 보호가 기본으로 켜져 있다. 리버스 프록시가 원본 Host를 유지하고 `127.0.0.1`로 넘기면 `/mcp` 요청이 403이다.
