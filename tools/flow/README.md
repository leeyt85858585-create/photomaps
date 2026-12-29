# 도로 유동인구(추정) 재생성 도구

인구(12월 자료)는 slot4.npy에 가공본이 있으니, 권역만 늘릴 때는 2~4만 하면 됨.

1. 인구 새로 받기(달이 바뀔 때): data.seoul.go.kr OA-22784(내국인), OA-22785(장기 외국인), OA-22786(단기 외국인)의 날짜별 zip → agg.py의 날짜(SL) 고치고 `python3 agg.py <zip 폴더> <출력 폴더>` → slot4.npy, slot4_ids.json. 이전 달은 slot4_YYMM.npy로 남김(격자 순서는 slot4_ids.json 앞부분과 같음).
2. 권역 추가: regions.json에 ["id", "이름", [남위도, 서경도, 북위도, 동경도]]. 겹치는 곳은 앞에 적힌 권역이 차지.
3. 도로·상가: https://download.bbbike.org/osm/bbbike/Seoul/Seoul.osm.gz (약 110MB)
4. `python3 build.py Seoul.osm.gz slot4.npy <출력 폴더> "<자료 문구>"` (30초) → flow_*.json은 저장소 루트로, freg.json 내용은 index.html의 /*FREG*/ 사이로.

- slot4.npy: 250m 격자 × 5시간대(주말13~18, 주말18~22, 금토22~24, 평일18~22, 평일15~18) × [내국인 전체, 내국인 10~39세 여성, 단기 외국인, 장기 외국인] 평균 인구. 2026.12.09~12.20 중 10일. slot4_2610.npy는 10.07~10.18(같은 요일, 9주 전).
- 색 구간은 index.html의 FBR로 고정(26.10 홍대 기준). 달과 동네를 견주려고 바꾸지 않음.
- v187부터 권역 가장자리 격자도 온전히 계산함. 그 전에는 가장자리 길이 조금 높게 나왔음.
- 서울 생활인구라 서울 밖 매장(고양·성남·수원 등)은 만들 수 없음.
- extract.py, flow3.py, agg2.py, bboxes.json은 v186까지 쓴 이전 방식.
