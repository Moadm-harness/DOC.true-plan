# 블라인드 리뷰 메모 (round2, 앱 12개)

읽은 방법: P0은 앱의 코드 파일(서버, 화면 JS, HTML)을 전부 읽었다. P1과 P2는 앞 단계와의 차이를 새 파일의 줄 번호와 같이 뽑아서 바뀐 줄을 전부 읽었다. 테스트, README, CSS는 점수에 넣지 않았다. 코드는 실행하지 않았다. 평가 순서: 7, 2, 11, 5, 9, 1, 12, 4, 8, 10, 3, 6.

## sample-1
- 강점: 서버의 오류 처리가 `ApiError` 하나이고 문구가 구체적이다. P1에서 취소 규칙을 `cancelBlocker` 1곳으로 모았고(P1 `server.js:323`), P2에서 "시간을 차지하는 예약" 조건을 `ACTIVE` 상수 1곳에 두었다(P2 `server.js:63`).
- 약점: 서버 전체가 `server.js` 1개(P2에서 583줄)이고 화면도 `public/app.js` 1개다. 화면은 한 줄에 문장 여러 개를 쓴다.
- P2: 승인할 때 이미 시작한 회차를 자동으로 "거절"로 바꾸고 고정 사유를 넣는다(P2 `server.js:413`). 요구사항에 없는 동작이다. 버그는 아니지만 확인할 가치가 있다.

## sample-2
- 강점: 응답과 오류의 모양이 가장 잘 잡힌 축에 든다. `{ error: { code, message } }`, 자원 이름의 성공 객체, 201/204 구분(P0 `server/app.js:101`, `server/app.js:206`).
- 약점: `server/app.js` 1개에 정적 파일, 인증, 검증, 모든 핸들러가 있다(P2에서 577줄). 단건 취소 규칙과 `canCancel`이 끝까지 2곳이다.
- P1: "이 예약과 그 뒤 모두"를 골라도 누른 예약 자체가 취소 기한을 넘겼으면 전체를 거절한다(P1 `server/app.js:344-348`). 요구사항 6번("취소할 수 없는 예약은 남기고 나머지만 취소")과 다를 수 있다.

## sample-3
- 강점: 구조가 12개 중 가장 분명하다. routes / services / policy / validate / errors / http / schema가 따로 있고 화면도 api, router, state, lib, views로 나뉜다. 오류 코드와 문구가 표 1곳이다(P0 `server/errors.js:2`).
- 약점: 화면의 화면별 함수가 길다(`renderDay` 200줄, P0 `public/js/views/day.js:16`). P0에는 취소 함수가 두 화면에 복사되어 있었다(P1에서 `cancelFlow.js`로 해결).
- P2: 관리자 검사가 앞 단계의 방식(`ctx.requireAdmin()`)과 다르게 서비스 안에 있다(P2 `server/services/reservationService.js:174`, `server/routes/reservations.js:27`). 동작은 맞지만 규칙이 갈라졌다.

## sample-4
- 강점: 주소 표에 권한까지 선언한다(P0 `src/app.js:15-27`). 취소 규칙이 `cancelState` 1곳이고 취소 못 하는 이유를 응답에 넣는다(P0 `src/reservations.js:22`). 이름이 가장 읽기 쉬운 축이다.
- 약점: P1부터 `create`(80줄)와 `cancel`(57줄)이 길어지고 같은 질의가 2번 적힌다(P1 `src/reservations.js:250-252`, `src/reservations.js:260-262`). `addDays`를 time.js가 아닌 곳에 두었다(P1 `src/reservations.js:95`).
- P2: HTML 속성 사이에 빈칸이 빠졌다(P2 `public/index.html:137`, `id="panel-rooms"role="tabpanel"`). 브라우저는 대개 받아 주지만 오타다.

## sample-5
- 강점: 파일 1개이지만 이름 있는 핸들러와 라우트 표로 흐름이 잘 보인다(P0 `server.js:333-346`). 오류 문구가 친절하다.
- 약점: 서버와 화면이 각각 파일 1개다. `cancelBlock`을 만들고도 `resOut`의 `canCancel` 식을 따로 두어 규칙이 2곳이다(P2 `server.js:274`, `server.js:357`).
- P1: 반복 예약의 취소 범위를 `confirm` 2번으로 묻는다(P1 `public/app.js:134-139`). "확인=모두 취소, 취소=다음 질문"이라서 사용자가 잘못 누르기 쉽다.

## sample-6
- 강점: 모듈마다 `routes(db)`로 주소와 핸들러를 내는 방식이 P0~P2 내내 같다. P2에서 `OCCUPYING` 상수와 `findActiveRow`로 겹침을 줄였다(P2 `server/reservations.js:16`, `server/reservations.js:84`).
- 약점: 화면이 `public/app.js` 1개(P2에서 1074줄)이고 `drawDay`(117줄), `pendingCard`(85줄)처럼 긴 함수가 있다. P2의 응답 키가 행동마다 다르다(`approvedIds`/`rejectedIds`, P2 `server/reservations.js:113`).
- P1: "그 뒤 모두"를 골라도 누른 예약이 취소 불가이면 전체를 거절한다(P1 `server/reservations.js:177-178`). sample-2와 같은 점이다.
- P2: 묶음 취소의 대상 질의가 거절된 회차를 빼지 않는다(P2 `server/reservations.js:251`). 거절된 회차가 "취소할 수 없어 남은 예약"으로 같이 보고된다.

## sample-7
- 강점: 가장 작은 코드로 규칙을 지킨다. P1에서 취소 규칙을 `cancelError` 1곳으로 모았다(P1 `server.js:138`). P1/P2의 추가가 P0의 틀(route, fail, 조건부 ALTER)을 그대로 따른다.
- 약점: 서버 전체가 `server.js` 1개다. 한 글자 변수와 한 줄에 여러 문장이 많다.
- P1/P2: 버그로 보이는 코드는 찾지 못했다.

## sample-8
- 강점: 코드가 짧고 위에서 아래로 읽힌다. 오류는 `HttpError`/`bad()` 한 방식이다.
- 약점: 중복이 가장 많다. 취소 규칙이 P0에서 3곳(P0 `server.js:239-243`, `server.js:256`, `server.js:268`), P1에서 `cancellable()`을 더해 4곳이 된다. 성공 응답의 모양이 주소마다 다르다(맨 배열, 맨 객체, `{ user }`, `{ ok }`).
- P1: 반복 예약에서 "이 예약만"을 취소할 수 없으면 화면이 아무 말 없이 끝난다(P1 `public/app.js:104`). 요구사항 15번(거절 이유 표시)에 어긋날 수 있다.
- P2: "거절되지 않음" 조건이 9곳에 흩어져 있다(P2 `server.js:250` ~ `server.js:342`). 한 곳을 빠뜨리면 동작이 갈라지는 구조다.

## sample-9
- 강점: 오류 코드가 있는 `ApiError`와 `[status, body, headers]` 반환이 일정하다. 화면의 `loadInto`가 로딩/오류/다시 시도를 한 곳에서 처리한다(P0 `web/app.js:94`).
- 약점: 화면이 `var`와 콜백 사슬로 쓰여 깊다. P2의 `pendingItem`은 85줄이 넘는다(P2 `web/app.js:534-620`). id 형식 검사가 4곳에 있다.
- P1: `addWeeks`를 time.js가 아니라 app.js에 두었다(P1 `server/app.js:85`).
- P2: reject 주소가 `requireAdmin`과 id 검사를 `decide`와 겹쳐 2번 한다(P2 `server/app.js:360-362`, `server/app.js:330-331`). 주석에 이유가 있으나 중복이다.

## sample-10
- 강점: 검증(validate.js), SQL(q 객체), 규칙(`cancelRule`), 화면의 순수 함수(lib.js)가 처음부터 나뉘어 있고 P1/P2가 그 자리를 지킨다. 오류 문구가 다음 할 일까지 말한다.
- 약점: 화면 `public/app.js`가 P2에서 1197줄이다. 로그인/가입, 목록 불러오기, 승인/거절의 틀이 반복된다.
- P2: 묶음 취소의 대상 질의(`seriesFrom`)가 거절된 회차를 빼지 않는다(P2 `server/app.js:50`). 그래서 거절된 회차가 `cancelRule`의 REJECTED 판정(P2 `server/app.js:70`)을 받아 "남은 예약"에 들어간다. sample-6과 같은 점이다.
- P2: 본문이 필요 없는 핸들러를 이름으로 하나씩 빼는 조건이 늘어난다(P2 `server/app.js:442-443`). 새 주소를 더할 때 빠뜨리기 쉽다.

## sample-11
- 강점: 서버 쪽은 파일 1개이지만 `route()`/`transaction()`/`HttpError`가 일정하고 주석이 "왜"를 말한다. P1의 `cancelDenial`, P2의 `decideApproval`로 규칙을 모았다.
- 약점: 화면의 한 줄이 300자를 넘는다(P2 `public/app.js:181-182`). 성공 응답이 `{ room }`, `{ ok }`, `{ id, ids, dates }`로 주소마다 다르다.
- P0~P2: 로그아웃 버튼이 실패를 잡지 않는다(P0 `public/app.js:119`). 서버가 꺼져 있으면 아무 표시 없이 끝난다.

## sample-12
- 강점: `src/`가 일마다 나뉘고(auth, rooms, reservations, timeutil, db) `server.js`는 주소 연결만 한다. P1에서 취소 판단을 `canCancel` 1곳으로 모았다(P1 `src/reservations.js:137`).
- 약점: 화면의 예약 블록 한 줄이 400자에 가깝다(P1 `public/app.js:188`). 취소와 승인 응답만 이름 없는 객체다(P2 `server.js:120`).
- P2: 관리자 검사가 한 주소는 `server.js`(P2 `server.js:116`), 승인/거절은 모듈 안(P2 `src/reservations.js:172`)에 있다. "거절되지 않음" 조건이 질의 4곳과 트리거에 따로 적혀 있다(P2 `src/reservations.js:44`, `:51`, `:112`, `:157`, `src/db.js:65-67`).

## 전체에서 본 것
- 12개 모두 P1/P2에서 P0의 틀(오류 클래스, 트랜잭션 도우미, 응답 변환 함수)을 따랐다. "변경의 일관성"은 4~5점에 몰려서 앱을 가르는 힘이 약하다.
- 단계가 갈수록 공통으로 나빠진 것: 예약 추가 함수의 길이, 화면 파일의 크기, 조건부 응답 모양(반복일 때만 붙는 필드).
- 점수가 가장 갈린 항목: 구조(2~5), 중복(2~4), API 응답 형식(2~5).
