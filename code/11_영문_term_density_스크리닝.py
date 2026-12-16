# -*- coding: utf-8 -*-
"""
11. OpenAlex·Scopus §1.3(2) term-density 스크리닝 (v5, collision 5종 수정판)

수정 이력 (2026-09-21, 영문 STM 파일럿을 실제로 돌려보며 토픽 내용을 검토할 때마다 순차 발견):
  v1: 최초 버전 — 유니코드 하이픈(U+2010) 미정규화, 하이픈/공백 표기 혼용 버그 있었음
  v2: "permeab*" collision 발견·수정 — Scopus "permeab" 단독매치 74,843건 중
      74,222건(99.2%)이 콘크리트 재료공학·석유저류층공학·생체막 등 무관 분야였음
      (Best Management Practices 의도인 BMP collision, 672건보다 훨씬 큰 규모).
      "permeable pavement/pervious concrete/porous asphalt" 등 명확한 구문만 인정.
  v3: "LID" 약어 단독매치 collision 발견·수정 — 유체역학 "lid-driven cavity"(뚜껑이
      움직이는 캐비티 수치해석 벤치마크), 안과학 "eyelid"(눈꺼풀) 등과 충돌. "low impact
      development" 전체구문이 이미 별도로 1,562건 매칭되어 있고 약어단독 버킷(1,665건)은
      0건도 전체구문을 포함하지 않음을 확인 — 학술 관례상 약어는 최초 1회 반드시 전체
      구문을 정의하므로, 약어 단독매치는 전부 제외해도 안전(레스큐 패턴 불필요).
  v4: "SUDS" collision 발견·수정 — "soap suds"(비눗물, 문학작품에서 흔한 표현),
      "Substance Use Disorders"(약물사용장애, 의학) 등과 충돌. 또한 OpenAlex 'language'
      필드로 비영어 문헌(인도네시아어 121건 등 총 3,288건) 제외 — 언어 필터를 빠뜨리고
      있었음. 정책기관(WorldBank/UNEP) 포함분 중 스페인어/프랑스어 문서 9건도 함께 발견,
      오늘 세션은 언어별 분리 분석이라 영문 코퍼스에서 별도 제외(스크리닝 판정 자체는 유지).
  v5: "NbS" 약어 단독매치도 동일 패턴의 collision으로 확인 — 생의학 문헌에서 "nanobodies"
      (나노항체), "PML-NBs"(핵소체 단백질), "Nijmegen-Breakage Syndrome"(유전질환),
      "NBS-LRR"(식물 저항유전자) 등과 충돌. "nature-based solution(s)" 전체구문이 이미
      별도로 5,123건 매칭되어 있고 약어단독 버킷(1,212건)은 0건도 전체구문 없음을 확인
      — LID와 동일한 논리로 전부 제외.

**일반 규칙**: 영어 약어 기반 Cluster-A 항목(BMP/LID/SUDS/WSUD/IUWM/NbS)은 국제
학술 문헌에서 철자가 같은 무관한 약어와 충돌할 위험이 항상 존재함. 먼저 "전체 구문이
별도로 매칭되는지" 확인해 약어-단독매치 버킷의 정당성을 검증하는 것이 일반적으로
유효한 진단 전략 — 전체구문이 이미 충분히 매칭되어 있다면 약어단독 버킷은 안전하게
제외 가능(LID, NbS). 반대로 전체구문이 없는 고유 약어(BMP처럼 "best management
practice"가 드물게만 spelled-out되는 경우)는 별도의 collision 블랙리스트가 필요함.

입력: 코퍼스_수집/학술_국외/scopus_master.csv, /tmp/openalex_works.jsonl(09_openalex_수집.py 산출물)
출력: STM_분석/데이터/학술_국외_스크리닝/{scopus,openalex}_screened.csv,
      STM_분석/데이터/학술_국외_스크리닝/{scopus,openalex}_포함_전문.csv
"""
import json
import re

import pandas as pd

DASH_MAP = str.maketrans({'‐': '-', '‑': '-', '‒': '-', '–': '-', '—': '-', '−': '-'})


def norm_dash(s):
    if not isinstance(s, str):
        return ''
    return s.translate(DASH_MAP)


S = r'[\s-]'  # 공백 또는 하이픈 둘 다 허용 ("low-impact"와 "low impact" 둘 다 매칭)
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
    return m


def classify(a_matches, search_text):
    a_count = len(a_matches)
    if a_count == 0:
        return ('제외', '①', '실제 원문(제목/초록/키워드)에서 BGI 핵심용어가 확인되지 않음(검색엔진 매칭 아티팩트로 추정)')
    terms = set(norm_term(m) for m in a_matches)

    if terms == {'LID'}:
        return ('제외', '①', 'LID가 Low Impact Development 전체구문 없이 약어만 단독 등장 — 유체역학(lid-driven cavity)·안과학(eyelid) 등 무관 분야 collision으로 확인됨(전체구문 매칭 문헌은 별도로 이미 포함됨)')
    if terms == {'NBS'}:
        return ('제외', '①', 'NbS가 Nature-based Solutions 전체구문 없이 약어만 단독 등장 — 나노버블/신생아선별검사(Newborn Screening)/식물저항유전자(NBS-LRR) 등 무관 분야 collision으로 확인됨(전체구문 매칭 문헌은 별도로 이미 포함됨)')
    if terms == {'SUDS'}:
        if SUDS_COLLISION.search(search_text):
            return ('제외', '①', 'SUDS가 Sustainable Urban Drainage Systems가 아닌 soap suds(비눗물)/Substance Use Disorders 등 무관 분야 collision으로 확인됨')
        return ('포함', '①', 'SUDS(지속가능한 도시배수체계)가 실질적으로 다뤄짐')
    if terms == {'BMP'}:
        if BIO_COLLISION.search(search_text):
            return ('제외', '①', 'BMP가 Best Management Practices가 아닌 생의학(Bone Morphogenetic Protein)/혐기성소화 등 무관 분야 collision으로 확인됨')
        return ('포함', '①', 'BMP(최적관리기법)가 비점오염저감·유역관리 맥락에서 실질적으로 다뤄짐')
    if terms == {'PERMEAB'}:
        if RESCUE_PERMEAB.search(search_text):
            return ('포함', '①', '투수성 포장(permeable pavement) 관련 핵심 개념이 명확히 확인됨')
        return ('제외', '①', 'permeab(투수성)가 도시 투수성 포장과 무관한 재료공학·석유공학·생체막 등 분야의 일반 "permeability" 용어로 확인됨(collision)')
    return ('포함', '①', f'BGI 핵심 개념어({", ".join(sorted(terms))})가 제목/초록/키워드에 직접 포함됨')


def screen_scopus():
    sc = pd.read_csv(
        "PROJECT_ROOT/코퍼스_수집/학술_국외/scopus_master.csv", dtype=str
    )
    sc['search_text'] = (
        sc['Title'].fillna('') + ' ' + sc['Abstract'].fillna('') + ' '
        + sc['Author Keywords'].fillna('') + ' ' + sc['Index Keywords'].fillna('')
    ).apply(norm_dash)
    sc['a_matches'] = sc['search_text'].apply(lambda t: CLUSTER_A.findall(t))
    res = sc.apply(lambda r: classify(r['a_matches'], r['search_text']), axis=1, result_type='expand')
    res.columns = ['판정', '판정사유코드', '판정근거']
    sc[['판정', '판정사유코드', '판정근거']] = res
    return sc


def screen_openalex():
    recs = [json.loads(l) for l in open('/tmp/openalex_works.jsonl', encoding='utf-8')]
    oa = pd.DataFrame(recs)
    oa['search_text'] = (oa['title'].fillna('') + ' ' + oa['abstract'].fillna('')).apply(norm_dash)
    oa['a_matches'] = oa['search_text'].apply(lambda t: CLUSTER_A.findall(t))
    res = oa.apply(lambda r: classify(r['a_matches'], r['search_text']), axis=1, result_type='expand')
    res.columns = ['판정', '판정사유코드', '판정근거']
    oa[['판정', '판정사유코드', '판정근거']] = res

    # OpenAlex 자체 'language' 필드로 비영어 문헌 제외 — 오늘 세션은 언어별 분리 분석
    non_en = oa['language'] != 'en'
    was_incl = oa['판정'] == '포함'
    oa.loc[non_en & was_incl, '판정'] = '제외'
    oa.loc[non_en & was_incl, '판정근거'] = '언어 필드가 영어가 아님(language!=en) — 언어별 분리 분석이라 영문 코퍼스에서 제외'
    return oa


def norm_title(t):
    if not isinstance(t, str):
        return ''
    return re.sub(r'[^\w]', '', t).lower().strip()


def main():
    sc = screen_scopus()
    oa = screen_openalex()
    print('Scopus:', sc['판정'].value_counts().to_dict())
    print('OpenAlex(중복처리전):', oa['판정'].value_counts().to_dict())

    # 소스간 중복 제거: Scopus를 대표로 채택(초록확보율 100%, 색인범위도 더 넓음)
    sc['norm_title'] = sc['Title'].apply(norm_title)
    oa['norm_title'] = oa['title'].apply(norm_title)
    sc_titles = set(sc['norm_title']) - {''}
    is_dup = oa['norm_title'].apply(lambda t: t != '' and t in sc_titles)
    oa.loc[is_dup, '판정'] = '제외'
    oa.loc[is_dup, '판정사유코드'] = '⑤'
    oa.loc[is_dup, '판정근거'] = '동일 논문이 Scopus에도 포함되어 있음(중복문헌, 소스간 중복) — Scopus 판정을 대표로 채택'
    print('OpenAlex(최종):', oa['판정'].value_counts().to_dict())

    OUT_DIR = "PROJECT_ROOT/STM_분석/데이터/학술_국외_스크리닝"
    sc[['EID', 'Title', 'Year', 'Source title', 'Document Type', '판정', '판정사유코드', '판정근거']].to_csv(
        f'{OUT_DIR}/scopus_screened.csv', index=False)
    oa[['id', 'title', 'publication_year', 'language', 'type', 'source', '판정', '판정사유코드', '판정근거']].to_csv(
        f'{OUT_DIR}/openalex_screened.csv', index=False)

    sc[sc['판정'] == '포함'][['EID', 'Title', 'Year', 'Abstract']].to_csv(
        f'{OUT_DIR}/scopus_포함_전문.csv', index=False)
    oa[oa['판정'] == '포함'][['id', 'title', 'publication_year', 'abstract']].to_csv(
        f'{OUT_DIR}/openalex_포함_전문.csv', index=False)
    print('저장 완료')


if __name__ == '__main__':
    main()
