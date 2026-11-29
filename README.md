# Moadm 원본 기획 (true-plan)

이 레포는 Moadm의 원본 기획이다. AI가 만든 내용에 할루시네이션이 있는지 분석할 때 기준으로 쓴다.

## 읽는 규칙

- **`plan.md`만 기준이다.** 기획자가 직접 결정한 내용만 있다.
- **`unconfirmed/`는 기준이 아니다.** 아직 결정하지 않은 내용이다. 이 폴더의 내용을 확정으로 다루지 않는다.

## 파일

| 파일 | 상태 | 내용 |
| --- | --- | --- |
| [`plan.md`](plan.md) | 확정 | 서비스 정의, 구성, 제공 방식, 대상, 설문의 원칙. 항목마다 기획자의 원문이 있다. |
| [`unconfirmed/survey.md`](unconfirmed/survey.md) | 미확정 | 하네스 구성 설문의 초안. 조각 목록, 질문 15개, 조합 규칙, 결과지 예시. |
| [`unconfirmed/proposals.md`](unconfirmed/proposals.md) | 미확정 | AI가 제안한 내용. 구성 요소의 이름, 첫 출시 범위, 수익 모델, 로드맵, 리스크. |
| [`verification/`](verification/hypothesis-plan.md) | 검증 | 이슈 #2의 가설 검증 계획. AI Kit이 있는 경우와 없는 경우를 비교한다. 기준이 아니다. 실측 요약은 [`verification/measured-summary.md`](verification/measured-summary.md), 크기별 예상 점수는 [`verification/size-projection.md`](verification/size-projection.md)에 있다. |

## 확정 항목의 형식

`plan.md`의 항목은 아래 4개를 갖는다.

- **ID**: `D-01`처럼 쓴다.
- **결정**: 결정한 내용이다.
- **원문**: 기획자가 쓴 문장 그대로다.
- **결정한 날**: 한국 시간 기준이다.

## 미확정을 확정으로 바꾸는 방법

1. 기획자가 결정한다.
2. 그 내용을 `plan.md`에 새 ID로 넣는다. 원문과 날짜를 같이 넣는다.
3. `unconfirmed/`에서 그 내용을 지운다.
