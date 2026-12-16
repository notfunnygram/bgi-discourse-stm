# -*- coding: utf-8 -*-
"""
19. 영문 카테고리(도메인)별 분리 코퍼스 조립 — 학술/정책 각각 별도 STM용
배경: 국문(14번 스크립트)에서 도메인분리로 전환(v33)한 것과 동일 논리를 영문에도 적용.
     단 영문은 국문과 구조가 다름 — 언론 카테고리 없음(ProQuest는 제목만 확보돼 본문
     텍스트가 없어 애초에 STM 불가), 정책기관+IPCC가 988건으로 국문 정책 9건과 달리
     자체 K를 지탱할 수 있는 규모. 이번 스크립트는 12번(통합 조립)과 완전히 동일한
     데이터소스·전처리 로직을 재사용하되, 출력만 학술/정책 두 파일로 분리.

입력: 12번 스크립트와 동일(학술_국외_스크리닝/*.csv, screening_json/*.json, policy_fulltext/*.txt, IPCC PDF)
출력: STM_분석/데이터/카테고리분리_영문학술_STM입력.csv (Scopus+OpenAlex, 79,803건 예상)
      STM_분석/데이터/카테고리분리_영문정책_STM입력.csv (5개 기관+IPCC, 988건 예상)

[2026-09-28 수정] 정책 문서 cutoff를 20,000자 → 200,000자로 상향(지도교수 피드백 반영,
23번 국문정책과 동일 조치). policy_fulltext/*.txt 997개 중 959개(96.2%)가 20,000자에서
절단되었고, 중앙값이 196,021자로 애초 cutoff 자체가 전형적 문서 길이보다 훨씬 작았음을
확인(최장 문서는 EPA 납 통합과학평가서 101,536,668자). 200,000자는 이 중앙값에 맞춘
값으로, 절반은 전문 보존되고 나머지 절반(주로 수백 페이지급 기술보고서)도 기존 대비
10배 더 보존되며, 극단적으로 긴 문서 소수가 코퍼스 전체 어휘를 지배하는 것은 여전히
방지한다.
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
NON_EN_POLICY_DOCS = {
    'wb_24', 'wb_42', 'wb_105', 'wb_156', 'wb_167', 'wb_215', 'wb_312', 'wb_322', 'unep_289',
    # [2026-09-28] cutoff 200,000자 상향 후 searchK 토픽에 "yang/dan"(인도네시아어) 다수 노출되어
    # 재점검 — wb_28·wb_32는 제목 자체가 인도네시아어("Kerangka Nasional Pengelolaan Air
    # Perkotaan Terpadu di Indonesia" 등, yang 556~830회)라 v31 당시 언어검증에서 누락된
    # 기존 결함으로 확인. unep_100은 "yang" 33회지만 제목·본문 확인 결과 정상 영문 보고서
    # (Third Pole 지역 고유명사 일부로 추정)라 오탐 — 제외 목록에 넣지 않음.
    'wb_28', 'wb_32',
    # [2026-09-29] 영문정책 topic2가 러시아어 FREX(для/биоразнообразия/также 등)로 오염된 원인 추적 —
    # policy_fulltext/*.txt 전수를 키릴문자 비율로 스캔한 결과 unep_158·unep_244 두 건이 전체
    # 200,000자 중 각각 79%·69%가 키릴문자로 확인됨. 두 건 모두 메타데이터 title은 영문
    # 정식명("The State of the World's Forests 2020...", "GEO-6: Global Environment Outlook:
    # Regional Assessment for the Pan-European Region")이나, 실제 다운로드된 PDF 본문은 같은
    # 보고서의 러시아어판(제목 확인: "СОСТОЯНИЕ ЛЕСОВ МИРА", "ГЭП 6 ГЛОБАЛЬНАЯ ЭКОЛОГИЧЕСКАЯ
    # ПЕРСПЕКТИВА")이었음 — 원문 수집 단계에서 언어판 선택 오류로 확인. topic2 theta 1·2위
    # (0.9998, 0.9997)를 독점해 사실상 전담 러시아어 토픽을 형성한 원인이 이 두 건으로 특정됨.
    'unep_158', 'unep_244',
    # [2026-09-29] 러시아어 2건을 찾은 김에 "대표문서 관련성 재검토"(지도교수 피드백) 차원에서
    # policy_fulltext 전체(981건)를 비ASCII 문자비율로 전수 재스캔 — topic2 4위 문서(wb_214,
    # theta=0.9373)가 포르투갈어판("Biodiversidade e Serviços Ecossistêmicos...")임을 직접 본문
    # 확인으로 추가 발견(주석/참고문헌만 영문이라 term-density 스크리닝을 통과). 이를 계기로
    # 비ASCII 비율 상위 후보 전수를 육안 검토해 두 건 더 확인: wb_159(전체 354,602자 중 200,000자
    # 절단분이 100% 베트남어, "SỔ TAY QUẢN LÝ RỦI RO NGẬP LỤT ĐÔ THỊ"=도시 홍수위험관리 편람),
    # unep_129(100% 중국어, "可持续基础设施"=지속가능 인프라, UNEP 중국어판). 총 5건 모두 동일
    # 결함 유형(비영문 언어판이 영문 정식명 메타데이터로 등재되어 term-density 게이트를 통과) —
    # 비ASCII 비율 5~15% 수준의 나머지 후보(unep_191·218·222·239·261·281·572·850 등)는 직접 본문
    # 대조 결과 실질적으로 영문 보고서이며 외국 고유명사·참고문헌 인용 수준의 잡음으로 판단해 유지.
    'wb_159', 'wb_214', 'unep_129',
}


def build_academic_rows():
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
    return rows


def build_policy_rows():
    rows = []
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
                    text = f.read()[:200000]
            rows.append({'doc_id': docid, 'source': POLICY_NAMES[src], 'domain': '정책(국외)',
                         'year': None, 'title': d.get('title'), 'text': text})

    IPCC_PDF_DIR = f'{BASE}/코퍼스_수집/정책_국외/IPCC'
    IPCC_CACHE_DIR = f'{STM_DIR}/데이터/ipcc_fulltext'
    os.makedirs(IPCC_CACHE_DIR, exist_ok=True)
    for docid, (title, year) in IPCC_TITLES.items():
        num = docid.split('_')[1]
        matches = glob.glob(f'{IPCC_PDF_DIR}/{num}_*.pdf')
        txt_path = f'{IPCC_CACHE_DIR}/{docid}.txt'
        if matches and not os.path.exists(txt_path):
            import subprocess
            subprocess.run(['pdftotext', matches[0], txt_path], capture_output=True, timeout=60)
        text = ''
        if os.path.exists(txt_path):
            with open(txt_path, encoding='utf-8', errors='ignore') as f:
                text = f.read()[:200000]
        rows.append({'doc_id': docid, 'source': 'IPCC', 'domain': '정책(국외)',
                     'year': year, 'title': title, 'text': text})
    return rows


def finalize(rows, label, out_name):
    df = pd.DataFrame(rows)
    df['year'] = pd.to_numeric(df['year'], errors='coerce')
    df['year'] = df['year'].fillna(df['year'].median())
    df['text'] = df['text'].fillna('').astype(str)
    df = df[df['text'].str.strip() != '']
    df = df.drop_duplicates(subset=['doc_id'], keep='first')
    print(f'\n=== {label} ===')
    print('총', len(df), '건')
    print(df.groupby('source').size())
    out_path = f'{STM_DIR}/데이터/{out_name}'
    df[['doc_id', 'source', 'domain', 'year', 'title', 'text']].to_csv(out_path, index=False)
    print('저장 완료:', out_path)
    return df


def main():
    academic = finalize(build_academic_rows(), '영문 학술(Scopus+OpenAlex)', '카테고리분리_영문학술_STM입력.csv')
    policy = finalize(build_policy_rows(), '영문 정책(5개기관+IPCC)', '카테고리분리_영문정책_STM입력.csv')


if __name__ == '__main__':
    main()
