# BE PR #18 — 설문 tag 매칭으로 Claude Code plugin 추천

> **상태: 머지됨 (MERGED).** merge 커밋은 `0ad60da`이다.
> 이 파일은 [`plan.md`](../plan.md)와 같은 기준이 아니다. 이 파일의 내용은 PR 본문과 머지된 코드에서 가져왔다.
> 기획자의 원문이 있는 결정은 `plan.md`에만 있다.

| 항목 | 값 |
| --- | --- |
| PR | [Moadm-harness/BE.moadm#18](https://github.com/Moadm-harness/BE.moadm/pull/18) |
| 이슈 | 없음 |
| 상태 | MERGED |
| 관련 기획 | D-10 `[Assumption]` |
| FE 이슈 | 등록하지 않았다. 화면은 이 PR에 없다. |

## 한 줄 정의

설문 답변의 성향 tag와 plugin의 tag를 맞춰서, 사용자에게 맞는 Claude Code plugin 목록과 설치 명령(`/plugin marketplace add`, `/plugin install`)을 API로 돌려준다. 서버는 plugin을 직접 설치하지 않는다.

## 범위

- 포함: tag 매칭, plugin 목록과 설치 명령, 저장된 kit의 plugin 스냅샷, remote manifest의 plugin 정보, catalog 검증.
- 포함하지 않음: FE 화면, 서버의 자동 설치, 운영 배포.
- 대상 마켓은 두 개다: `kangmomin/harness-plugins`와 `anthropics/claude-plugins-official`.
- 설문의 질문은 바꾸지 않았다. 옵션에 `tags`만 더했다. 질문은 PR #19(FE 퀴즈 맞춤)의 `tool`, `goal`, `screen`, `level`, `pain`이다.

## 동작

1. 사용자가 고른 옵션의 `tags`를 모은다.
2. plugin의 `core` 항목 중 하나가 맞는 vetted plugin만 후보가 된다. 항목이 `"backend+dev"`처럼 `+`로 묶여 있으면 모든 tag가 있어야 맞는다. `core`가 아닌 tag는 후보 자격을 주지 않는다. 점수만 올린다.
3. 점수 = 맞은 tag 수 + 맞은 `core` 항목 1개당 1점 (core 일치는 합쳐서 2배). 점수가 같으면 catalog 순서를 따른다.
4. 점수순으로 최대 10개를 고른다. 상한 때문에 뺀 plugin은 `warnings`에 이름을 적는다.
5. 각 plugin이 `requires`로 가리키는 plugin을 그 앞에 붙인다. 이 plugin은 상한 10개에 세지 않는다.
6. 설치 명령은 마켓마다 `marketplace add`를 한 번 쓴 뒤 `install`을 순서대로 쓴다. 공식 마켓(`builtin`)은 `add`를 쓰지 않는다.
7. 같은 답변은 항상 같은 목록을 준다. 답변의 순서는 결과에 영향을 주지 않는다.

`tool`이 `claude`가 아니면 `plugins`와 `installCommands`는 빈 목록이다. warning도 붙이지 않는다. warning은 remote manifest로 AI 도구에 전달되기 때문이다.

## 옵션 tag (`[Assumption]`)

| 질문 | 옵션 → tag |
| --- | --- |
| `goal` | `website` → frontend, ui / `webapp` → frontend, backend, ui, browser / `automation` → automation / `game` → ui, browser |
| `screen` | 모두 ui, design-quality. `mine`, `brand`는 design도 더한다. |
| `level` | `none`, `tutorial` → explain, workflow / `ai-built` → workflow / `dev` → dev |
| `pain` | `start` → workflow / `errors` → review, quality / `mistakes` → safety, security / `deploy` → deploy |
| `tool` | 없음 |

개발자용 하네스(`common`, `be-harness`, `fe-harness`, `harness-settings`, `code-review`)는 `dev` tag가 있어야 나온다. 코딩 초보자가 웹사이트를 만든다고 답해도 하네스는 나오지 않는다.

## catalog

`internal/domain/survey/catalog/survey.json`에 추가했다.

- `marketplaces[]`: `id`, `source`(`owner/repo`), `builtin`.
- `plugins[]`: `id`(마켓 안의 plugin 이름), `marketplace`, `title`, `description`, `tags`, `core`, `requires`, `vetted`. 14개를 등록했다.
  - harness-plugins 4개: `common`, `be-harness`, `fe-harness`, `harness-settings`
  - 공식 마켓 10개: `code-review`, `code-simplifier`, `security-guidance`, `frontend-design`, `figma`, `playwright`, `commit-commands`, `feature-dev`, `explanatory-output-style`, `vercel`
- 응답의 설문 목록(`GET /v1/survey`)에는 tag를 내보내지 않는다.

`Check()`가 거부하는 것:

- 없는 마켓, 없는 `requires`, 자기 자신을 `requires`, 순환
- vetted plugin이 vetted가 아닌 plugin을 `requires`
- 중복 id, 빈 tag, 중복 tag, `core`가 비었거나 `core`의 tag가 `tags`에 없음
- 설치 명령에 들어갈 `id`와 `source`가 `^[A-Za-z0-9][A-Za-z0-9._-]*$`(source는 `owner/repo`) 형태가 아님. 공백, `;`, 개행, `-`로 시작하는 값, URL을 막는다.

테스트가 "어떤 옵션도 만들 수 없는 `core` tag"를 잡는다(`TestPlugins_EveryCoreTagCanBeProduced`). `Check()`는 이것을 잡지 않는다.

## API 변화

기존 필드는 바꾸지 않았다. 추가만 했다.

| 엔드포인트 | 추가 필드 |
| --- | --- |
| `POST /v1/kits/preview` | `plugins[]`(`id`, `marketplace`, `title`, `description`, `matched`, `requiredBy`), `installCommands[]` |
| `POST /v1/kits`, `GET /v1/kits/{id}`, `PUT /v1/kits/{id}` | 위와 같다. **저장 시점**의 값이다. |
| `GET /v1/remote/kits/{id}` | `plugins[]`(`id`, `marketplace`, `title`, `description`), `installCommands[]`. **현재 catalog**로 다시 읽는다. 없어졌거나 vetted가 아닌 plugin은 빼고 warning을 붙인다. 저장 뒤에 catalog에 생긴 `requires`도 앞에 붙인다. |

- `matched`는 plugin을 고른 tag다. `requiredBy`는 tag가 아니라 다른 plugin이 요구해서 들어왔을 때 그 plugin의 id다.
- 목록은 항상 `[]`이다. `null`이 나가지 않는다.

## 저장

- `kits.composition_json`의 스냅샷에 `plugins`와 `installCommands`를 넣는다. `schemaVersion`은 1 그대로다. DB migration은 없다.
- 이 PR 이전에 저장한 kit에는 두 키가 없다. 읽을 때 빈 목록이 된다. `PUT`으로 답변을 다시 보내면 채워진다.

## 기획과 다른 점

- D-10은 "플러그인과 스킬의 성격을 기준으로 조합한다"고 쓴다. 이 PR은 그 "성격"을 tag로 정했다. 어떤 tag를 쓸지, 몇 개를 추천할지는 `plan.md`에 없다.
- 기존의 fragment 조합(옵션 → 고정된 fragment)은 그대로 두었다. plugin은 별도로 tag로 매칭한다.
- 이 PR은 처음에 옛 질문(`review`, `services`, `dev_area` 등)을 기준으로 만들었다. 머지 전에 PR #19가 질문을 FE 퀴즈로 바꿔서, tag와 plugin을 새 질문 기준으로 다시 정했다. 옛 질문 기준의 plugin(`work-log`, `github`, `notion`, `slack`, `context7`, `claude-md-management`)은 새 퀴즈에서 만들 수 없는 tag를 써서 뺐다.

## 남은 확인

- Codex 코드 리뷰는 실행되지 않았다. 설정된 모델 `gpt-6-astra`를 ChatGPT 계정에서 쓸 수 없다는 오류가 났다. 대신 `code-verifier` 에이전트로 검토했다. PR #19를 merge한 뒤의 tag 재배정은 독립 리뷰를 받지 않았다.
- 14개 plugin은 모두 `vetted: true`로 표시했다. 공식 마켓의 `figma`, `vercel`은 제3자 벤더 plugin이다. 검수 기준을 사람이 확인해야 한다.
- 실제 Claude Code에서 설치 명령을 실행해 보지 않았다.
- 운영 `moadm-be`에 배포하지 않았다.
- `harness-settings`는 `requires`가 없다. 하네스 plugin 없이 쓸 수 있는지 확인하지 못했다.
- `level=ai-built`나 `pain=start`이면 `feature-dev`가 나온다. 이 연결이 의도에 맞는지 확인이 필요하다.

## 알려진 한계

- `GET /v1/kits/{id}`는 저장 시점의 `installCommands`를 그대로 준다. plugin이 나중에 catalog에서 빠지거나 vetted가 아니게 되어도 경고가 없다. 현재 기준의 목록은 remote에서만 받는다. fragment도 같은 설계다.
- tag 점수는 단순한 합이다. 점수가 같은 plugin이 11개 이상이면 catalog 뒤쪽 plugin이 빠진다. 빠진 이름은 warning으로 알려 준다. 지금 14개 catalog에서 한 답변이 10개를 넘기는 경우는 드물다.
- FE 퀴즈가 바뀌면 옵션 tag도 같이 고쳐야 한다. 질문이 바뀌어도 서버는 시작한다.
- plugin 의존성(`requires`)은 catalog에 쓴 것만 안다. 마켓에 있는 실제 plugin의 의존성과 맞는지는 검사하지 않는다.
- Claude Code가 아닌 도구에는 plugin을 추천하지 않는다.

## `[Assumption]`

아래는 사용자의 명시적 지시 없이 PR의 작성자가 정했다.

- tag 이름과 옵션별 tag 배정, plugin별 `tags`와 `core`, `+` 문법
- 점수 계산(core 일치 2배), 상한 10개
- 14개 plugin의 선정과 `vetted: true` 표시
- `minmos-harness`와 `hyeondongs-harness`는 조직 전용이라 자동 추천에서 뺀 것
- 비Claude 도구에 빈 목록을 주고 warning을 붙이지 않는 것
- 개발자용 하네스를 `level=dev`일 때만 추천하는 것

사용자가 명시한 것: plugin은 실제 Claude Code plugin이다. tag는 상시 매칭이다. 범위는 harness-plugins와 공식 마켓이다. 전달은 API의 설치 명령 목록이다. PR #19 이후 tag를 새 퀴즈에 맞게 다시 배정하는 것.
