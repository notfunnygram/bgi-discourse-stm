# -*- coding: utf-8 -*-
"""86. TF 상위 100개 어휘의 물환경·GI·기후 범주 표시 (2026-12-15, 3장 제2절 1 "물환경·GI·기후의 세 범주를 기준으로 검토")
연구자가 정한 아래 사전으로 상위 100개 어휘를 세 범주로 표시한다. 어느 범주에도 넣기 어려운 일반어·행정어·지명은 표시하지 않는다.
홍수·침수·가뭄처럼 물과 관련된 재해어는 물환경으로, 폭염·열·온도는 기후로 둔다. 출력: 결과_TF_연관어/tf_top100_범주.csv"""
import csv
B = "PROJECT_ROOT/STM_분석/결과_TF_연관어"
W = set("""유출 유역 강우 하천 습지 수질 오염 비점오염 침투 지하수 물순환 순환 저류 빗물 하구 부하 하류 상류 수변 배수 영산강 섬진강 bod 유역관리
수문 수로 호소 상수도 분뇨 우수유출 강우유출 제방 갯벌 홍수 침수 하수 터널 지하 수자원 물 어류
water stormwater runoff watershed river rivers storm rain flood flooding floods wetlands lake bay stream streams creek water_quality water_management
sanitation nitrogen phosphorus discharge pollutant pollution irrigation infiltration rainwater coastal drought chesapeake""".split())
G = set("""생태계서비스 lid 저영향개발 투수 불투수면 불투수 포장 공원 녹지 산림 식생 생물다양성 복원 그린인프라 자연기반해법 정원 나무 녹색 경관 생태 생물
green ecosystem urban 
green_infrastructure nbs nature-based best_management_practices ecosystem_services impervious_surfaces impervious_surface park trees tree forest forests
vegetation biodiversity restoration landscape habitat mangroves mangrove coral reefs ecological ecosystems""".split()) - {"urban"}
C = set("""기후 기후변화 기후위기 탄소 탄소중립 온실가스 폭염 온도 흡수 수소
climate climate_change carbon ghg co2 greenhouse_gas warming heat cooling emissions renewable energy electricity biomass redd""".split())
rows = []
summ = []
for d in ['kr_academic', 'kr_news', 'kr_policy', 'en_academic', 'en_policy', 'en_news']:
    r = list(csv.DictReader(open(f'{B}/tf_top100_{d}.csv', encoding='utf-8-sig')))
    cnt = {'W': [], 'G': [], 'C': []}
    for x in r:
        t = x['term']; cat = 'W' if t in W else 'G' if t in G else 'C' if t in C else ''
        if cat: cnt[cat].append(t)
        rows.append({'domain': d, **x, 'category': cat})
    summ.append((d, len(cnt['W']), len(cnt['G']), len(cnt['C'])))
    print(d, {k: (len(v), ' '.join(v)) for k, v in cnt.items()})
with open(f'{B}/tf_top100_범주.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(summ)
