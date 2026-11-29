# BE PR #13 — Key Vault (PC 설치형 비밀값 관리)

> **상태: 머지됨 (MERGED).** merge 커밋은 `7875364`이다.
> 이 파일은 [`plan.md`](../plan.md)와 같은 기준이 아니다. 이 파일의 내용은 PR 본문과 머지된 코드에서 가져왔다.
> 기획자의 원문이 있는 결정은 `plan.md`에만 있다.

| 항목 | 값 |
| --- | --- |
| PR | [Moadm-harness/BE.moadm#13](https://github.com/Moadm-harness/BE.moadm/pull/13) |
| 이슈 | BE #7 (닫힘) |
| 상태 | MERGED |
| 관련 기획 | D-06 `[Assumption]` |
| FE 이슈 | 없음 (등록하지 않았다. 웹 화면은 이 API를 호출하지 않는다) |

## 한 줄 정의

사용자의 PC에 설치하는 비밀값 관리 프로그램 `moadm-vault`다. 값은 마스터 비밀번호로 암호화해서 PC의 파일에 저장한다. AI는 사용자가 비밀번호 창에 입력할 때만 원문을 받는다.

## 범위

- 포함: CLI `moadm-vault`, 로컬 MCP 서버(stdio), 서버로의 중계, 서버의 `POST /vault/mcp`와 진단 tool 1개.
- 포함하지 않음: 화면(웹, GUI), 비밀번호 복구, 파일 형태의 비밀값, 설치 프로그램과 배포, 서버의 키 저장.
- Safe Infra MCP(PR #11)와 연결하지 않았다. 아래 "기획과 다른 점"을 본다.

## 프로그램의 구성

- 실행 파일은 `cmd/vault`다. 이름은 `moadm-vault`다.
- 코드는 `internal/vault`, `internal/prompt`, `internal/audit`, `internal/access`, `internal/cli`, `internal/vaultmcp`에 있다.
- 서버 쪽 코드는 `internal/rest/mcpapi`에 있다. 라우트는 PR #8의 서버(`cmd/server`, `internal/app`)에 등록한다.
- 지원 OS는 Windows, macOS, Linux다.

## CLI

| 명령 | 하는 일 | 비밀번호 창 |
| --- | --- | --- |
| `init` | 마스터 비밀번호를 정하고 저장 파일을 만든다. | 있음 (2회) |
| `passwd` | 마스터 비밀번호를 바꾼다. | 있음 (3회) |
| `set <name>` | 새 비밀값을 등록한다. 값은 숨김 입력 또는 stdin으로 받는다. | 없음 |
| `list` | 이름, 서버 허용 여부, 시각을 보여 준다. 값은 보여 주지 않는다. | 없음 |
| `get <name>` | 원문을 출력한다. | 있음 |
| `update <name>` | 값을 바꾼다. | 있음 |
| `delete <name>` | 삭제한다. | 있음 |
| `remote allow <name>` | 서버 전송을 허용한다. | 있음 |
| `remote deny <name>` | 서버 전송을 금지한다. | 없음 |
| `login <서버 주소>` | 서버 주소와 계정의 키를 저장한다. | 있음 |
| `mcp` | 로컬 MCP 서버로 동작한다. | tool마다 다름 |

- 같은 이름을 다시 `set`하면 거부한다. 값을 바꾸려면 `update`를 쓴다.
- 값을 명령의 인자로 주면 거부한다.
- 이름은 영문자로 시작하고 영문자, 숫자, `_`만 쓴다(최대 64자). 값은 1~8192바이트의 UTF-8이다.
- 마스터 비밀번호는 최소 8자다. 잊으면 복구할 수 없다.

## 저장과 암호화

- 저장 파일은 `vault.json`이다. 위치는 사용자 설정 폴더의 `moadm-vault/`다.
- 값은 `filippo.io/age`의 공개 키로 암호화한다. 그래서 등록에는 비밀번호가 필요 없다.
- 복호화에 필요한 개인 키는 마스터 비밀번호(scrypt)로 감싼다.
- 암호문의 안에 키 이름이 있다. 다른 키의 암호문을 복사해 넣으면 복호화할 때 거부한다.
- "서버 허용"은 HMAC으로 보호한다. 파일의 플래그만 고치면 허용이 되지 않는다.
- 서버 주소도 계정 항목의 HMAC에 묶는다. 환경 변수로 서버 주소를 바꿀 수 없다.
- 파일 쓰기는 잠금 파일과 임시 파일 + 이름 바꾸기로 한다.

## 비밀번호 창과 접근 기록

- 비밀번호는 OS의 창으로 받는다(`ncruces/zenity`). 터미널로 받지 않는다. AI가 셸로 CLI를 실행해도 창을 통과할 수 없다.
- 창은 동작, 키 이름, 통로(`cli` 또는 `mcp`), 서버 주소를 보여 준다.
- 창의 시간 제한은 60초다. 한 프로세스에서 창은 한 번에 1개만 뜬다.
- 화면이 없는 환경에서는 거부한다.
- 접근 기록은 같은 폴더의 `access.log`다(JSON Lines). 시각, 키 이름, 동작, 통로, 결과를 쓴다. 값과 비밀번호는 쓰지 않는다.
- 접근 기록을 쓸 수 없으면 원문 조회와 서버 전송을 거부한다.

## 로컬 MCP (`moadm-vault mcp`)

| tool | 하는 일 | 비밀번호 창 |
| --- | --- | --- |
| `vault_list_secrets` | 이름과 서버 허용 여부, 서버 연결 상태(`remote`)를 준다. 값은 주지 않는다. | 없음 |
| `vault_get_secret` | 원문을 준다. | 호출마다 있음 |
| 서버 tool의 중계 | 서버의 tool을 그대로 보여 주고 호출을 전달한다. | 프로세스마다 1회 |

- 서버 연결용 창은 AI 도구가 처음 tool 목록을 요청할 때 1회 뜬다.
- 연결은 백그라운드에서 한다. tool 목록 요청은 최대 15초만 기다린다.
- 서버 tool을 호출할 때, 그 tool이 요구한 이름 중에서 서버 허용이 켜진 키만 보낸다.
- 요구한 키가 없거나 허용이 꺼져 있으면 서버로 보내지 않는다. 오류에 필요한 CLI 명령을 넣는다.
- 호출마다 저장 파일을 다시 읽는다. 그래서 `remote deny`, `update`, `delete`가 바로 반영된다.
- 서버의 결과에 보낸 값과 같은 문자열이 있으면 `[REDACTED]`로 바꾼다.
- HTTP 연결은 프록시 환경 변수를 무시하고 리다이렉트를 거부한다. 주소는 `https`만 받는다. `http`는 loopback 주소만 받는다.
- `remote.reason`의 값: `idle`, `connecting`, `not_initialized`, `not_logged_in`, `insecure_url`, `locked`, `account_tampered`, `server_unreachable`.

## 서버 (`POST /vault/mcp`)

- PR #8의 서버(`cmd/server`)에 경로 1개를 추가했다. `POST /mcp`는 PR #9의 SaaS Info MCP가 쓴다.
- 인증은 PR #8의 계정의 키다(`Authorization: Bearer mk_...`). 실패하면 401 `INVALID_ACCOUNT_KEY`다.
- MCP Streamable HTTP다. stateless이고 응답은 JSON이다.
- 요청 본문은 최대 64KB다.
- 키는 `tools/call`의 `params._meta["moadm/secrets"]`(이름 → 값)로 받는다.
- tool은 필요한 키의 이름을 `tools/list`의 `_meta["moadm/requiredSecrets"]`로 선언한다. 서버는 선언한 이름의 값만 tool에 준다.
- 서버는 받은 값을 저장하지 않는다. 로그에 쓰지 않는다.
- tool은 1개다: `vault_check`. 받은 키의 이름만 돌려준다. 값은 돌려주지 않는다.
- tool handler의 panic은 서버가 잡는다. panic의 내용을 로그에 쓰지 않는다.
- 이 경로는 CORS 허용에서 제외했다.

## 기획과 다른 점 `[Assumption]`

- D-06의 원문은 "API 키를 암호화하고 관리"하고 "AI와 MCP가 그 키를 쓴다"고 쓴다. 이 PR은 그 서비스를 **사용자 PC의 프로그램**으로 만들었다. BE 이슈 #7의 본문("설치형")을 따랐다. 서버가 키를 보관하지 않는다.
- D-06은 "직접 만드는지, 기존 키 관리 제품을 쓰는지"를 정하지 않았다. 이 PR은 직접 만들었다. 암호화 자체는 `filippo.io/age` 라이브러리를 쓴다.
- **PR #11(Safe Infra MCP)과 방식이 다르다.** 이 PR은 "키는 PC에 있고 요청마다 서버로 보낸다"이다. PR #11은 AWS 키를 서버의 DB에 저장한다. 그래서 이 PR의 계약(`moadm/requiredSecrets`)을 쓰는 실제 tool은 없다. `vault_check`만 있다.
- 저장 대상은 API 키만이 아니다. 비밀번호와 토큰을 포함한 모든 문자열 비밀값이다(BE 이슈 #7의 "비밀번호 등").
- 마스터 비밀번호, OS 창, 접근 기록, `login <서버 주소>`, 서버 허용 설정은 PR의 작성자가 인터뷰와 리뷰에서 고른 구현 결정이다. `plan.md`에 없다.
- D-11은 "safe vault의 내용은 랜딩 페이지에만 넣는다"고 쓴다. 이 PR에는 화면이 없다.

## 남은 확인

- 실제 비밀번호 창을 확인하지 않았다. 테스트는 가짜 창을 쓴다. Windows의 수동 확인이 필요하다(창의 표시, 60초 시간 제한, 취소, 숨김 입력, AI 도구의 연결). 목록은 BE의 `docs/key-vault.md`에 있다.
- 실제 서버를 띄운 E2E를 하지 않았다. `internal/app`의 테스트가 실제 조립과 실제 계정의 키로 `/vault/mcp`를 확인한다.
- 구현 뒤의 독립 코드 리뷰를 하지 않았다. 구현 전의 설계 리뷰는 했다.
- 화면이 없는 Linux에서의 실제 동작을 확인하지 않았다.
- Key Vault와 PR #11의 AWS 키 저장의 관계를 정하지 않았다(PR #11의 "남은 확인"과 같은 항목).

## 알려진 한계

- 마스터 비밀번호를 잊으면 복구할 수 없다.
- 같은 OS 사용자의 프로그램은 `vault.json`을 삭제할 수 있다. 이전 복사본으로 되돌릴 수도 있다. 되돌리면 이전의 "서버 허용" 상태가 돌아온다.
- 파일의 공개 키를 다른 키로 바꾸면, 그 뒤에 등록한 값은 공격자가 읽을 수 있다. 다음 잠금 해제 때 검출한다.
- 다른 프로그램이 비슷한 창을 띄워 비밀번호를 가로챌 수 있다.
- 서버 연결이 잠금 해제된 동안, 서버 허용 키는 그 프로세스의 메모리에 있다.
- 키의 원문은 TLS로 서버에 간다. 서버 운영자를 신뢰해야 한다.
- 결과 가리기는 같은 문자열만 찾는다. 인코딩된 값은 찾지 못한다.
- 실행 중인 로컬 MCP가 `locked`, `not_logged_in`, `not_initialized` 상태이면, 조치한 뒤에 AI 도구에서 MCP 서버를 다시 연결해야 한다.
- 운영 노트: 이 경로는 MCP SDK의 localhost 보호를 껐다. 계정의 키 인증이 먼저 있기 때문이다. PR #11의 `/mcp`는 이 보호가 켜져 있다.
