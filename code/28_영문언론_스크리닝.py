# -*- coding: utf-8 -*-
"""
28. ProQuest Global Newsstream(영문언론) §1.3(2) term-density 스크리닝
11번 스크립트(Scopus/OpenAlex)의 CLUSTER_A 정규식·collision 처리 로직을 그대로 재사용 —
동일 키워드 클러스터에 대해서는 소스가 달라도 동일한 판정 기준을 적용해야 일관성이 유지됨.
단, 뉴스 텍스트는 학술 텍스트와 다른 관용구 충돌(idiom collision) 위험이 있어
BMP/LID/SUDS/NbS/WSUD/IUWM 단독매치 건을 전수 눈으로 검토해 뉴스 특유의 오탐 여부를 추가 확인함.

입력: 코퍼스_수집/언론_국외/proquest_master_v2.csv (2,696건)
출력: STM_분석/데이터/영문언론_스크리닝/proquest_screened.csv,
      STM_분석/데이터/영문언론_스크리닝/proquest_포함_전문.csv
      STM_분석/데이터/영문언론_스크리닝/acronym_only_전수검토.csv (수동검토용)
"""
import re

import pandas as pd

DASH_MAP = str.maketrans({'‐': '-', '‑': '-', '‒': '-', '–': '-', '—': '-', '−': '-'})


def norm_dash(s):
    if not isinstance(s, str):
        return ''
    return s.translate(DASH_MAP)


S = r'[\s-]'
CLUSTER_A = re.compile(
    r'nature' + S + r'based solution|\bNbS\b|'
    r'green infrastructure|'
    r'blue infrastructure|'
    r'blue' + S + r'green infrastructure|'
    r'low' + S + r'impact development|\bLIDs?\b|'
    r'sponge cit|'
    r'permeable pavement|permeab|'
    r'impervious' + S + r'surface|'
    r'ecosystem' + S + r'service|'
    r'sustainable urban drainage|\bSUDS?\b|'
    r'best' + S + r'management practice|\bBMPs?\b|'
    r'water' + S + r'sensitive urban design|\bWSUDs?\b|'
    r'integrated urban water management|\bIUWMs?\b|'
    r'ecological infrastructure',
    re.IGNORECASE,
)

BIO_COLLISION = re.compile(
    r'\bbone\b|tooth|dental|osseointegrat|hydroxyapatite|osteoblast|osteogenic|osteoclast|'
    r'spinal fusion|rhBMP|BMP-2|BMP-4|BMP-6|BMP-7|BMP-9|BMP-14|BMP2|BMP4|BMP7|BMP9|skeleta|craniofacial|'
    r'chondrocyte|cartilage|fracture healing|periodontal|implant osseointegration|'
    r'anaerobic digest|biogas|methane potential|anaerobic co-digest|biochemical methane|'
    r'biomethane|methanogen|volatile solids|'
    r'unicode|bitmap image|steganograph|rheolog|Beefy Meaty|'
    r'zebrafish|glioma|glioblastoma|embryo|stem cell|signaling pathway|smad|tendon|pancreatic',
    re.IGNORECASE,
)

SUDS_COLLISION = re.compile(
    r'soap suds|lather|bubble bath|'
    r'substance use disorder|subjective units of distress|'
    r'sudden unexpected death|sudden unexplained death|\bSUDEP\b',
    re.IGNORECASE,
)

RESCUE_PERMEAB = re.compile(
    r'permeable pavement|pervious pavement|porous pavement|porous asphalt|'
    r'permeable concrete|permeable block|permeable interlocking|'
    r'permeable parking|pervious concrete',
    re.IGNORECASE,
)

# 뉴스 특유의 관용구 충돌 — 학술 코퍼스(11번)엔 없던 패턴, 신문기사 검토 중 발견시 추가
NEWS_IDIOM_COLLISION = re.compile(
    r'keep(?:ing|s)?' + S + r'a' + S + r'lid' + S + r'on|'
    r'put(?:ting|s)?' + S + r'a' + S + r'lid' + S + r'on|'
    r'blow(?:s|ing)?' + S + r'the' + S + r'lid' + S + r'off|'
    r'lift(?:s|ing)?' + S + r'the' + S + r'lid|'
    r'lid' + S + r'on' + S + r'(?:inflation|prices|spending|costs)',
    re.IGNORECASE,
)

# SUDS 단독매치 126건 전수검토(2026-09-28) 결과 125건이 "suds=맥주/비누거품" 속어 collision으로 확인됨
# (permeab 컬리전과 동일 규모·패턴) — 맥주업계 속어 + 문자 그대로의 비누거품/세차/설거지 맥락을 모두 제외 대상으로,
# 배수·홍수·계획허가 맥락이 명시적으로 공존할 때만 구제(RESCUE_SUDS)하는 permeab과 동일한 기본-제외 설계.
BEER_SOAP_COLLISION = re.compile(
    r'\bbeer|\bbrew|\bale\b|lager|\bhops?\b|barley|\bstout\b|\bpint|\bkeg\b|booze|'
    r'craft beer|beermaker|cid(?:er)?|'
    r'soap|bubble bath|dishwasher|\bsponge|car wash|sudsy|bath' + S + r'time|'
    r'shower|foam(?!.{0,15}(?:urban|storm|runoff))|lather|scrub',
    re.IGNORECASE,
)
# 1차 시도(RESCUE_SUDS에 "flood"만 요구)는 "flood of suds"(맥주가 많다는 관용구),
# "flood of tears at bath time" 등 관용구 오탐을 다수 통과시킴 — "flood"는 관용적으로
# "다량"을 뜻하는 영단어라 배수 맥락 신호로 부적합함이 재검토로 드러나 구문 단위로 강화함.
SUDS_EXACT = re.compile(r'\bSuDS\b')  # UK 업계 표준 표기(대소문자 혼용) — 거의 항상 배수체계를 의미
RESCUE_SUDS_STRONG = re.compile(
    r'sustainable' + S + r'urban' + S + r'drainage|'
    r'flood' + S + r'(?:scheme|alleviation|risk|defen[cs]e|measures?|management)|'
    r'drainage' + S + r'(?:scheme|system)|'
    r'storm' + S + r'?water|urban' + S + r'runoff|'
    r'surface' + S + r'water' + S + r'management',
    re.IGNORECASE,
)


def norm_term(m):
    ml = m.lower()
    if 'lid' in ml:
        return 'LID'
    if 'bmp' in ml:
        return 'BMP'
    if 'permeab' in ml:
        return 'PERMEAB'
    if 'suds' in ml:
        return 'SUDS'
    if 'nbs' in ml:
        return 'NBS'
    if 'wsud' in ml:
        return 'WSUD'
    if 'iuwm' in ml:
        return 'IUWM'
    return m


def classify(a_matches, search_text):
    a_count = len(a_matches)
    if a_count == 0:
        return ('제외', '①', '실제 원문(제목/요약)에서 BGI 핵심용어가 확인되지 않음(검색엔진 매칭 아티팩트로 추정)')
    terms = set(norm_term(m) for m in a_matches)

    if terms == {'LID'}:
        if NEWS_IDIOM_COLLISION.search(search_text):
            return ('제외', '①', 'LID가 "keep a lid on inflation" 류 뉴스 관용구 collision으로 확인됨')
        return ('제외', '①', 'LID가 Low Impact Development 전체구문 없이 약어만 단독 등장 — 학술 코퍼스와 동일 논리로 약어단독은 제외(전체구문 매칭 문헌은 별도로 이미 포함됨)')
    if terms == {'NBS'}:
        return ('제외', '①', 'NbS가 Nature-based Solutions 전체구문 없이 약어만 단독 등장 — 학술 코퍼스와 동일 collision 논리로 제외')
    if terms == {'SUDS'}:
        if SUDS_COLLISION.search(search_text):
            return ('제외', '①', 'SUDS가 Sustainable Urban Drainage Systems가 아닌 soap suds/Substance Use Disorders 등 무관 collision으로 확인됨')
        if SUDS_EXACT.search(search_text):
            return ('포함', '①', 'SuDS(영국 업계 표준 표기, 대소문자 혼용)로 등장 — 지속가능한 도시배수체계를 의미함이 표기상 명확함')
        if RESCUE_SUDS_STRONG.search(search_text):
            return ('포함', '①', 'SUDS(지속가능한 도시배수체계)가 배수시설·홍수대책 등 구체적 인프라 맥락과 함께 다뤄짐')
        if BEER_SOAP_COLLISION.search(search_text):
            return ('제외', '①', 'suds가 맥주업계 속어("suds"=beer)·비누오페라 속어 또는 문자 그대로의 비누거품·세차 맥락으로 확인됨 — 뉴스 전수검토로 발견한 collision(permeab과 동일 패턴)')
        return ('제외', '①', 'suds 단독 등장이나 배수체계 맥락이 구체적으로 확인되지 않음(예: "flood of suds" 류 관용구 가능성 배제 못함) — permeab과 동일 논리로 기본 제외(보수적 판정)')
    if terms == {'BMP'}:
        if BIO_COLLISION.search(search_text):
            return ('제외', '①', 'BMP가 Best Management Practices가 아닌 생의학/혐기성소화 등 무관 collision으로 확인됨')
        return ('포함', '①', 'BMP(최적관리기법)가 비점오염저감·유역관리 맥락에서 실질적으로 다뤄짐')
    if terms == {'PERMEAB'}:
        if RESCUE_PERMEAB.search(search_text):
            return ('포함', '①', '투수성 포장(permeable pavement) 관련 핵심 개념이 명확히 확인됨')
        return ('제외', '①', 'permeab(투수성)가 도시 투수성 포장과 무관한 일반 "permeability" 용어로 확인됨(collision)')
    if terms == {'WSUD'} or terms == {'IUWM'}:
        return ('제외', '①', f'{list(terms)[0]}가 전체구문 없이 약어만 단독 등장 — 학술 코퍼스와 동일 논리로 약어단독 제외')
    return ('포함', '①', f'BGI 핵심 개념어({", ".join(sorted(terms))})가 제목/요약에 직접 포함됨')


def main():
    df = pd.read_csv('PROJECT_ROOT/코퍼스_수집/언론_국외/proquest_master_v2.csv', dtype=str)
    df['search_text'] = (df['Title'].fillna('') + ' ' + df['Abstract'].fillna('')).apply(norm_dash)
    df['a_matches'] = df['search_text'].apply(lambda t: CLUSTER_A.findall(t))
    res = df.apply(lambda r: classify(r['a_matches'], r['search_text']), axis=1, result_type='expand')
    res.columns = ['판정', '판정사유코드', '판정근거']
    df[['판정', '판정사유코드', '판정근거']] = res

    print('전체 판정:', df['판정'].value_counts().to_dict())

    # 약어단독매치 전수 검토용 파일(수동 검토 대상)
    terms_series = df['a_matches'].apply(lambda ms: set(norm_term(m) for m in ms))
    acronym_only = df[terms_series.apply(lambda t: len(t) == 1 and list(t)[0] in {'LID', 'BMP', 'SUDS', 'NBS', 'WSUD', 'IUWM'})]
    print('\n약어단독매치 건수(전수검토 대상):', len(acronym_only))
    print(acronym_only.groupby(['판정'])['a_matches'].count())

    import os
    OUT_DIR = 'PROJECT_ROOT/STM_분석/데이터/영문언론_스크리닝'
    os.makedirs(OUT_DIR, exist_ok=True)

    df[['StoreId', 'Title', 'year', 'pubtitle', 'Database', 'documentType', '판정', '판정사유코드', '판정근거']].to_csv(
        f'{OUT_DIR}/proquest_screened.csv', index=False)
    df[df['판정'] == '포함'][['StoreId', 'Title', 'year', 'pubtitle', 'Abstract', 'DocumentURL']].to_csv(
        f'{OUT_DIR}/proquest_포함_전문.csv', index=False)
    acronym_only[['StoreId', 'Title', 'Abstract', '판정', '판정근거']].to_csv(
        f'{OUT_DIR}/acronym_only_전수검토.csv', index=False)
    print('\n저장 완료:', OUT_DIR)


if __name__ == '__main__':
    main()
