# -*- coding: utf-8 -*-
"""85. 정책 문서의 Cluster B 용어 포함률 — 정책 도메인을 Cluster A 단독 검색 후 스크리닝한 근거 점검 (2026-12-15, 최종심사 심사위원 의견)
최종 분석 문서(영문 정책 958건: STM 입력 텍스트 = 원문 앞 200,000자, 국문 정책 63건: 81번 원문 앞 200,000자)에
Cluster B 용어(표 3-2)가 하나라도 나오는지 센다. 학술 초록·기사와 달리 보고서 전문에서는 A∩B 조건이 거의 모든 문서를 통과시켜
선별력이 없다는 점을 수치로 확인하기 위한 것이다. 비교용으로 영문 학술 초록(Scopus·OpenAlex 제목+초록)의 포함률도 계산한다
(학술은 검색 단계에서 이미 A∩B를 적용했으므로 100%에 가까워야 정상)."""
import csv, re, sys, glob, importlib.util
csv.field_size_limit(10**9)
B = "PROJECT_ROOT/STM_분석"
EN_B = [r"water environment", r"water cycle", r"hydrologic\w* cycle", r"water management", r"water reuse", r"water recycling", r"water resources?",
        r"water quality", r"groundwater", r"rainwater", r"stormwater management", r"reclaimed water", r"recycled water", r"watershed", r"river basin",
        r"lakes?", r"reservoirs?", r"rivers?", r"streams?", r"riparian", r"aquatic ecosystems?", r"coastal zones?", r"coastal areas?", r"wetlands?",
        r"biodiversity", r"natural environment", r"climate change", r"greenhouse gas\w*", r"ghg", r"carbon", r"blue carbon", r"urban heat islands?", r"uhi",
        r"green spaces?", r"urban forests?", r"heat ?waves?", r"climate crisis", r"flood\w*", r"inundation", r"drought\w*", r"rainfall runoff",
        r"stormwater runoff", r"nonpoint source pollution", r"detention basins?", r"retention basins?", r"watershed management", r"greening"]
KR_B = ["물환경","물순환","물관리","물재이용","수자원","수질","지하수","빗물","우수관리","재생수","유역","호소","하천","수변","수생태","연안","습지",
        "생물다양성","자연환경","기후변화","온실가스","탄소","블루카본","도시열섬","녹지","도시숲","폭염","기후위기","홍수","침수","가뭄","강우유출",
        "우수유출","비점오염","저류","유역관리","녹화"]
en_re = re.compile(r"\b(" + "|".join(EN_B) + r")\b", re.I)
def rate(texts, f):
    hits = [len(set(m.lower() for m in f(t))) for t in texts]
    return sum(h > 0 for h in hits), len(hits), sorted(hits)[len(hits)//2]
pol = [r for r in csv.DictReader(open(f"{B}/데이터/카테고리분리_영문정책_STM입력.csv", encoding="utf-8-sig")) if not r["year"] or float(r["year"]) < 2026]
print("영문 정책 (포함 문서 수, 전체, 문서당 서로 다른 B 용어 수 중앙값):", rate([r["text"] for r in pol], en_re.findall))
ac = list(csv.DictReader(open(f"{B}/데이터/카테고리분리_영문학술_STM입력.csv", encoding="utf-8-sig")))
print("영문 학술 제목+초록:", rate([r["text"] for r in ac], en_re.findall))
import pandas as pd
sp = importlib.util.spec_from_file_location("m81", f"{B}/코드/81_국문_문장토큰_상한민감도입력.py")
# 국문 정책 원문은 81번을 다시 돌리지 않고 원문 길이 파일만 있으므로, 원문 조립 함수만 불러온다
src = open(f"{B}/코드/81_국문_문장토큰_상한민감도입력.py", encoding="utf-8").read().split("kiwi = Kiwi()")[0]
g = {"__file__": "m81"}; exec(src, g)
fin = pd.read_csv(f"{B}/데이터/카테고리분리_국문정책_STM입력_v3_관련성제외.csv")
raw = pd.concat([g["m23"].build_national(), g["m23"].build_kei(), g["m23"].build_krihs()], ignore_index=True)
raw = raw[raw.doc_id.isin(set(fin.doc_id))].drop_duplicates("doc_id")
print("국문 정책:", rate([t[:200000] for t in raw.text], lambda t: [w for w in KR_B if w in t]))
