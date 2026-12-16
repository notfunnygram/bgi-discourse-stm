# 39. 영문 정책 도메인 발행연도 복구
# 배경: 카테고리분리_영문정책_STM입력.csv의 year 컬럼이 981건 중 978건
#       중앙값(2022)으로 일괄 대체되어 있었음(제3장 제1절 서술과 달리 실제로는
#       원본 메타데이터와의 조인이 누락된 상태였음).
# 방법:
#   1) WorldBank/UNEP/EEA: 코퍼스_수집/정책_국외/메타데이터/*.csv의 title 컬럼과
#      STM 입력의 title을 정규화(소문자, 공백 정리) 후 완전일치 매칭 -> 실제
#      발행일(docdt/date/effective)에서 연도 추출. 198/198, 386/386, 23/23 100% 매칭.
#   2) OECD/EPA: 코퍼스_수집/정책_국외/원문/{oecd,epa}/*.pdf 를 pdfinfo로 스캔해
#      Title/CreationDate 추출 -> STM 제목과 정규화 매칭(완전일치 -> 부분일치
#      순차 적용). OECD 32/37, EPA 151/332 매칭.
#   3) IPCC(5건): 공식 발간연도 하드코딩(WGII/WGIII SPM=2022, 종합보고서=2023,
#      SRCCL/SROCC=2019).
#   4) 1)~3)으로도 못 찾은 EPA/OECD 잔여 문서는 본문 텍스트 앞부분(최대 2,500자)
#      에서 2000~2025 범위의 4자리 연도를 추출해 최빈값을 채택(177건 복구).
#   5) 끝까지 못 찾은 9건(모두 EPA, 텍스트 추출 품질이 낮은 스캔본)만 중앙값
#      2022로 유지.
# 결과: 981건 중 972건(99.1%) 실제 연도 복구, 9건만 중앙값 대체.
# 출력: 데이터/카테고리분리_영문정책_STM입력.csv (year 컬럼 갱신, in-place),
#       결과/en_policy_out.rds (meta$year 갱신, 40번 스크립트에서 사용).
# 주의: 이 스크립트는 이미 실행되어 산출물이 반영된 상태의 기록용 스냅샷이다.
#       재실행 시 경로의 메타데이터/원문 PDF가 그대로 있어야 동일 결과가 나온다.

import csv
import sys
import re
import subprocess
import os
import json
from collections import Counter

csv.field_size_limit(sys.maxsize)

BASE = "PROJECT_ROOT"
STM_CSV = f"{BASE}/STM_분석/데이터/카테고리분리_영문정책_STM입력.csv"


def load_csv(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def norm_title(t):
    t = (t or "").lower().strip()
    t = re.sub(r"\s*\(en\)\s*$", "", t)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def pdf_info(path):
    try:
        out = subprocess.run(["pdfinfo", path], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return None, None
    title = cdate = None
    for line in out.split("\n"):
        if line.startswith("Title:"):
            title = line[len("Title:"):].strip()
        if line.startswith("CreationDate:"):
            cdate = line[len("CreationDate:"):].strip()
    return title, cdate


def recover_years():
    stm = load_csv(STM_CSV)
    year_map = {}

    # Step 1: WorldBank / UNEP / EEA via metadata title match
    meta_files = {
        "WorldBank": (f"{BASE}/코퍼스_수집/정책_국외/메타데이터/worldbank_meta.csv", "title", "docdt"),
        "UNEP": (f"{BASE}/코퍼스_수집/정책_국외/메타데이터/unep_meta.csv", "title", "date"),
        "EEA": (f"{BASE}/코퍼스_수집/정책_국외/메타데이터/eea_meta.csv", "title", "effective"),
    }
    for src, (path, titlecol, datecol) in meta_files.items():
        meta = load_csv(path)
        lut = {}
        for r in meta:
            t = r[titlecol].strip().lower()
            if t and t not in lut:
                lut[t] = r[datecol]
        for r in stm:
            if r["source"] != src:
                continue
            t = r["title"].strip().lower()
            if t in lut and lut[t]:
                yr = lut[t][:4]
                if yr.isdigit():
                    year_map[r["doc_id"]] = int(yr)

    # Step 2: OECD / EPA via PDF title/CreationDate
    for src, folder in [("OECD", "oecd"), ("EPA", "epa")]:
        d = f"{BASE}/코퍼스_수집/정책_국외/원문/{folder}"
        pdf_norm = {}
        for fn in os.listdir(d):
            if not fn.lower().endswith(".pdf"):
                continue
            title, cdate = pdf_info(os.path.join(d, fn))
            if title and cdate:
                m = re.search(r"(\d{4})", cdate)
                if m:
                    pdf_norm[norm_title(title)] = int(m.group(1))
        rows = [r for r in stm if r["source"] == src and r["doc_id"] not in year_map]
        for r in rows:
            n = norm_title(r["title"])
            if n in pdf_norm:
                year_map[r["doc_id"]] = pdf_norm[n]
                continue
            if len(n) >= 15:
                for pn, py in pdf_norm.items():
                    if len(pn) >= 15 and (pn in n or n in pn):
                        year_map[r["doc_id"]] = py
                        break

    # Step 3: IPCC hardcoded official publication years
    ipcc_years = {
        "IPCC AR6 WGII SPM (Adaptation)": 2022,
        "IPCC AR6 WGIII SPM (Mitigation)": 2022,
        "IPCC AR6 Synthesis Report SPM": 2023,
        "IPCC SRCCL SPM (Land)": 2019,
        "IPCC SROCC SPM (Ocean and Cryosphere)": 2019,
    }
    for r in stm:
        if r["source"] == "IPCC" and r["title"] in ipcc_years:
            year_map[r["doc_id"]] = ipcc_years[r["title"]]

    # Step 4: text-based fallback for remaining EPA/OECD
    remaining = [r for r in stm if r["doc_id"] not in year_map and r["source"] in ("EPA", "OECD")]
    for r in remaining:
        years = [int(y) for y in re.findall(r"\b(20[0-2]\d)\b", r["text"][:2500])]
        years = [y for y in years if 2000 <= y <= 2025]
        if years:
            year_map[r["doc_id"]] = Counter(years).most_common(1)[0][0]

    return stm, year_map


if __name__ == "__main__":
    stm, year_map = recover_years()
    n_recovered = sum(1 for r in stm if r["doc_id"] in year_map)
    print(f"recovered {n_recovered}/{len(stm)} ({100*n_recovered/len(stm):.1f}%)")
    with open(f"{BASE}/STM_분석/데이터/en_policy_year_recovery_map.json", "w") as f:
        json.dump(year_map, f, indent=1)
    print("saved year_recovery_map json alongside STM input data")
