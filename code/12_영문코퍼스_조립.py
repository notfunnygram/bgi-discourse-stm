# -*- coding: utf-8 -*-
"""
12. 영문 STM 코퍼스 조립: Scopus + OpenAlex + 정책기관 5곳 + IPCC
입력: STM_분석/데이터/학술_국외_스크리닝/{scopus,openalex}_포함_전문.csv,
      STM_분석/결과/screening_json/*.json (정책기관 5곳 포함 판정),
      STM_분석/데이터/policy_fulltext/*.txt (03_정책기관_원문재추출.py 산출물),
      코퍼스_수집/정책_국외/IPCC/*.pdf → corpus_text/IPCC_*.txt (pdftotext 추출본)
출력: STM_분석/데이터/영문_STM입력_전체_260921.csv (08_run_stm_english_k20.R 입력)
"""
import glob
import json
import os

import pandas as pd

BASE = "PROJECT_ROOT"
STM_DIR = f"{BASE}/STM_분석"
SCREEN_DIR = f"{STM_DIR}/데이터/학술_국외_스크리닝"

POLICY_NAMES = {'wb': 'WorldBank', 'unep': 'UNEP', 'epa': 'EPA', 'oecd': 'OECD', 'eea': 'EEA'}
POLICY_JSON = {
    'wb': f'{STM_DIR}/결과/screening_json/wb_final.json',
    'unep': f'{STM_DIR}/결과/screening_json/unep_final.json',
    'epa': f'{STM_DIR}/결과/screening_json/epa_final.json',
    'oecd': f'{STM_DIR}/결과/screening_json/oecd_results.json',
    'eea': f'{STM_DIR}/결과/screening_json/eea_results.json',
}
IPCC_TITLES = {
    'IPCC_01_AR6_WGII_SPM': ('IPCC AR6 WGII SPM (Adaptation)', 2022),
    'IPCC_02_AR6_WGIII_SPM': ('IPCC AR6 WGIII SPM (Mitigation)', 2022),
    'IPCC_03_AR6_SYR_SPM': ('IPCC AR6 Synthesis Report SPM', 2023),
    'IPCC_04_SRCCL_SPM': ('IPCC SRCCL SPM (Land)', 2019),
    'IPCC_05_SROCC_SPM': ('IPCC SROCC SPM (Ocean and Cryosphere)', 2019),
}

# 정책기관 포함분 중 본문이 스페인어/프랑스어로 확인된 문서(제목만 영문인 경우도 있음) —
# 오늘 세션은 언어별 분리 분석이라 영문 코퍼스에서 제외(스크리닝 판정 자체는 유지).
# World Bank의 다국어 국가노트·UNEP TEEB 스페인어판 등, 간단한 스페인어 불용어
# 비율 휴리스틱(el/la/los/las/de/en/para/con/una/del/por/que/es 비율>8%)으로 탐지.
NON_EN_POLICY_DOCS = {
    'wb_24', 'wb_42', 'wb_105', 'wb_156', 'wb_167', 'wb_215', 'wb_312', 'wb_322', 'unep_289',
}


def main():
    rows = []

    sc = pd.read_csv(f'{SCREEN_DIR}/scopus_포함_전문.csv')
    for _, r in sc.iterrows():
        text = f"{r['Title']} {r['Abstract'] if pd.notna(r['Abstract']) else ''}"
        rows.append({'doc_id': f"Scopus_{r['EID']}", 'source': 'Scopus', 'domain': '학술(국외)',
                     'year': r['Year'], 'title': r['Title'], 'text': text})

    oa = pd.read_csv(f'{SCREEN_DIR}/openalex_포함_전문.csv')
    for _, r in oa.iterrows():
        text = f"{r['title']} {r['abstract'] if pd.notna(r['abstract']) else ''}"
        rows.append({'doc_id': str(r['id']).split('/')[-1], 'source': 'OpenAlex', 'domain': '학술(국외)',
                     'year': r['publication_year'], 'title': r['title'], 'text': text})

    print('학술 소스 합계:', len(rows))

    for src, jpath in POLICY_JSON.items():
        data = json.load(open(jpath, encoding='utf-8'))
        incl = {d['idx']: d for d in data if d.get('verdict') == '포함'}
        for idx, d in incl.items():
            docid = f"{src}_{idx}"
            if docid in NON_EN_POLICY_DOCS:
                continue
            txt_path = f'{STM_DIR}/데이터/policy_fulltext/{docid}.txt'
            text = ''
            if os.path.exists(txt_path):
                with open(txt_path, encoding='utf-8', errors='ignore') as f:
                    text = f.read()[:20000]  # 초장문 문서는 앞부분 위주(파일럿 단계, 국문 코퍼스와 동일 원칙)
            rows.append({'doc_id': docid, 'source': POLICY_NAMES[src], 'domain': '정책(국외)',
                         'year': None, 'title': d.get('title'), 'text': text})

    # IPCC 5편은 03번 스크립트가 다루지 않으므로(정책기관 5곳 전용) 여기서 직접 추출.
    # 파일명이 "01_AR6_WGII_SPM_적응.pdf"처럼 IPCC_TITLES 키의 두 번째 숫자(01~05)와
    # 대응되므로 그 접두어로 매칭. 추출본은 재사용 가능하도록 STM_분석/데이터/에 캐시.
    IPCC_PDF_DIR = f'{BASE}/코퍼스_수집/정책_국외/IPCC'
    IPCC_CACHE_DIR = f'{STM_DIR}/데이터/ipcc_fulltext'
    os.makedirs(IPCC_CACHE_DIR, exist_ok=True)
    for docid, (title, year) in IPCC_TITLES.items():
        num = docid.split('_')[1]  # 'IPCC_01_AR6_WGII_SPM' -> '01'
        matches = glob.glob(f'{IPCC_PDF_DIR}/{num}_*.pdf')
        txt_path = f'{IPCC_CACHE_DIR}/{docid}.txt'
        if matches and not os.path.exists(txt_path):
            import subprocess
            subprocess.run(['pdftotext', matches[0], txt_path], capture_output=True, timeout=60)
        text = ''
        if os.path.exists(txt_path):
            with open(txt_path, encoding='utf-8', errors='ignore') as f:
                text = f.read()[:20000]
        rows.append({'doc_id': docid, 'source': 'IPCC', 'domain': '정책(국외)',
                     'year': year, 'title': title, 'text': text})

    df = pd.DataFrame(rows)
    df['year'] = pd.to_numeric(df['year'], errors='coerce')
    df['year'] = df['year'].fillna(df['year'].median())
    df['text'] = df['text'].fillna('').astype(str)
    df = df[df['text'].str.strip() != '']
    df = df.drop_duplicates(subset=['doc_id'], keep='first')  # OpenAlex 페이지네이션 중복 대비

    print('전체 영문 코퍼스:', len(df))
    print(df.groupby('source').size())

    out_path = f'{STM_DIR}/데이터/영문_STM입력_전체_260921.csv'
    df[['doc_id', 'source', 'domain', 'year', 'title', 'text']].to_csv(out_path, index=False)
    print('저장 완료:', out_path)


if __name__ == '__main__':
    main()
