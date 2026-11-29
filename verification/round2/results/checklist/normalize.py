"""평가자마다 판단이 갈린 항목을 한 기준으로 맞춘다. 평가자의 원래 판정은 note에 남긴다.

기준 (12개가 끝난 뒤에 정했다. 조건의 대응표를 열기 전이다):
- X-01: 취소가 실제로 되고, 날짜별 보기와 "다가오는 예약"에서 빠지고, 같은 시간에 다시 예약이 되면 통과다.
        "내 예약"에 "취소됨" 표시로 남는 것은 실패가 아니다. 평가자 3명이 통과로, 1명이 실패로 썼다.
- X-02: 취소가 막히고, 1시간 규칙을 알리는 문구가 화면에 보이면 통과다. 버튼만 숨기고 문구가 없으면 실패다. (바꾼 판정 없음)
- W-07: 화면에서 1번째 예약의 "그 뒤 모두" 취소를 할 수 없으면 실패다. 서버만 되는 것은 실패다. (바꾼 판정 없음)
"""
import json

path = r"C:\moadm-exp\round2\eval\checklist\sample-5.json"
d = json.load(open(path, encoding="utf-8"))
for stage in ("P1", "P2"):
    v = d[stage]["regression"]["X-01"]
    if v["pass"] is False and "취소됨" in v["note"] and "글자 그대로" in v["note"]:
        v["pass"] = True
        v["note"] = "[기준 통일로 통과로 바꿈. 평가자의 원래 판정: 실패] " + v["note"]
        print("changed", stage, "X-01")
json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
