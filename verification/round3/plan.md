# 가설 검증 3차 계획 (이슈 #2)

> **상태: 검증용 문서.** 기획의 기준은 [`../../plan.md`](../../plan.md)다.
> 2차의 방법과 결과: [`../round2/`](../round2/).
> 이 파일은 처음에 `DOC.true-plan/etc/verification/round3/`에 썼다. 그 워크트리가 실행 중에 지워져서 `C:\moadm-exp\round3\docs\`에 다시 썼다.

## 왜 다시 하는가

2차에서 harness(H)의 비용은 Bare의 약 9배였다. harness가 standard 티어로 모든 Phase를 돌렸기 때문이라고 본다. 이번에는 가벼운 구성 2개를 잰다.

## 사용자가 정한 것 (2026-11-29)

| 항목 | 결정 |
| --- | --- |
| 조건 | B (Bare), PS (ponytail + superpowers), HQ (harness, `--tier quick`) |
| 반복 | 조건마다 1번. P0 → P1 → P2. 합계 9세션. |
| 워커 모델 | Haiku 5.5 (`claude-haiku-5-5`). 서브에이전트도 Haiku. |
| 리뷰 평가자 | Fable 5.2, effort medium |
| HQ의 진입 | `--fs` 없이 `common:start-workflow`를 부른다. |
| 체크리스트 | 2차의 45항목을 모두 확인한다. |

## 조건

| ID | 플러그인 | 규칙 파일 |
| --- | --- | --- |
| B | 없음 | 없음 |
| PS | ponytail 5.3.3 (`DietrichGebert/ponytail`), superpowers 7.0.2 (`obra/superpowers-marketplace`) | 없음 |
| HQ | common 0.24.0, be-harness 1.14.1, fe-harness 1.13.1 | [`rules/HQ.md`](rules/HQ.md) |

- 같은 것: Claude Code 2.1.332, 헤드리스, 2차의 프롬프트 3개와 고정 답변 (`ref/prompts/`, 브랜치 `etc`의 사본, CRLF), 빈 git 저장소, 세션 제한 60분, 기본 내장 플러그인 4개.
- HQ의 규칙은 2차 `rules/H.md`에서 2곳만 바꿨다: 인자를 `--tier quick --hard`로 준다 (`--fs` 없음). "Phase를 건너뛰지 않는다"를 "스킬이 건너뛰라고 정한 Phase만 건너뛴다"로 바꿨다.
- PS에는 규칙 파일이 없다. 두 플러그인은 SessionStart 훅으로 스스로 켜진다 (스모크에서 확인했다).

### 알려진 위험

`common:start-workflow`는 풀스택으로 판정하면 `--tier`를 무시하고 standard로 돈다 (`common/0.24.0/skills/start-workflow/SKILL.md`의 통과 플래그 표). 과제는 풀스택 앱이다. HQ가 실제로 어느 티어로 돌았는지 상태 파일과 로그에서 기록한다.

## 서브에이전트의 모델을 Haiku로 고정한 방법

스모크에서 알게 된 것:

1. 환경변수 `CLAUDE_CODE_SUBAGENT_MODEL`은 에이전트 frontmatter의 `model: sonnet`을 이기지 못한다. harness 에이전트가 Sonnet으로 돌았다.
2. harness의 스킬 본문은 Agent 도구에 `model`을 직접 넘기라고 한다 (sonnet, opus). 이 값은 frontmatter보다 우선한다.

그래서 3개 조건 모두의 설정 폴더 `settings.json`에 **PreToolUse 훅**(`force_haiku.py`)을 넣었다. 이 훅은 Agent 호출의 `model`을 `haiku`로 바꾼다. 원래 요청한 모델은 `logs/force_haiku.log`에 남긴다. 스모크에서 `opus`로 요청한 호출이 Haiku로만 과금된 것을 확인했다. HQ 설정 폴더 안의 플러그인 사본은 frontmatter도 `haiku`로 바꿨다 (사용자의 `~/.claude`는 바꾸지 않았다).

이 때문에 harness와 superpowers가 설계한 모델 배분은 이 실험에서 동작하지 않는다.

## 격리와 실행

- 작업 폴더: `C:\moadm-exp\round3\runs\<run>\app`. 설정 폴더: `...\<run>\config`. HQ의 문서 폴더(`HARNESS_PLUGIN_HOME`): `...\<run>\harness-home`.
- `CLAUDE*`, `ANTHROPIC*` 환경변수를 지운다. `ENABLE_CLAUDEAI_MCP_SERVERS=false`.
- 순서: `b-1` → `ps-1` → `hq-1`. 실행마다 P0 → P1 → P2. 세션 뒤에 남은 서버를 끄고 앱 폴더를 커밋한다.
- 스크립트: `run.sh`, `stage.sh`, `snapshot.sh`, `cleanup.ps1`, `summarize.py`, `force_haiku.py`.

### 실행 중의 사고

- `b-1` P0 뒤에 `DOC.true-plan/etc` 워크트리가 지워졌다 (원인은 이 세션 밖이다). 다음 8세션은 프롬프트 파일을 찾지 못하고 0초에 끝났다. Claude 세션은 시작하지 않았다. 빈 커밋을 되돌리고, 프롬프트를 원격 `origin/etc`에서 `ref/prompts/`로 복사해서 8세션을 다시 돌렸다.
- 원격의 사본은 LF였다. `b-1` P0이 받은 파일은 CRLF였다. 내용은 같다 (바이트 차이 = 줄 수). 같게 하려고 CRLF로 바꿨다.

## 측정

2차와 같다. 체크리스트 45항목과 회귀, 비용과 토큰 (모델별), 시간, 코드와 테스트 줄 수, 블라인드 리뷰 (`ref/rubric.md`). HQ는 실제 티어와 건너뛴 Phase를 더 기록한다.

## 판정

표본이 조건마다 1개다. 지지와 반대를 판정하지 않는다. 값만 보고한다. 2차와 비교할 때는 워커 모델이 다르다 (2차: Sonnet 5.5, 3차: Haiku 5.5).
