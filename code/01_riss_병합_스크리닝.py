# -*- coding: utf-8 -*-
"""
01. RISS 배치 export(23개 .xls) 병합 + §1.3(2) 스크리닝
- 입력: 코퍼스_수집/학술_국내/riss_master.xlsx (23개 배치 병합본, 이미 생성됨)
- 출력: 스크리닝_기록_260918.xlsx 의 RISS 시트에 판정 반영

핵심 로직:
1) Cluster-A(BGI·NbS·저영향개발 17개 키워드) 정규식으로 제목/주제어/초록/다국어초록/목차에서 매칭
2) BMP·투수성·불투수 collision 필터링 (KCI 스크리닝에서 확립된 것과 동일한 원리)
   - BMP: Best Management Practices(진짜) vs Biochemical Methane Potential(collision, 혐기성소화/메탄발생 분야)
   - 투수성/불투수: 도시 불투수면(진짜) vs 지질·차수재·매립지·방사성폐기물(collision)
3) Cluster-A 매칭이 전혀 없는 행은 제외①(검색엔진 매칭 아티팩트로 추정) — 5개 국외 정책기관
   term-density 스크리닝에서 이미 확립된 동일 원칙 적용
4) 제목+저자+발행연도 정규화 매칭으로 RISS 내부 중복(사유⑤) 처리
"""
import pandas as pd
import re
import glob
import openpyxl

RAW_DIR = "DOWNLOADS_DIR"  # 원본 23개 배치 파일이 위치했던 곳(참고용, 이미 병합됨)
MASTER_XLSX = "PROJECT_ROOT/코퍼스_수집/학술_국내/riss_master.xlsx"
TRACKING_XLSX = "PROJECT_ROOT/스크리닝_기록_260918.xlsx"


def build_search_text(row):
    parts = []
    for c in ['제목', '주제어', '국문 초록 (Abstract)', '다국어 초록 (Multilingual Abstract)', '목차']:
        v = row.get(c)
        if isinstance(v, str):
            parts.append(v)
    return ' '.join(parts)


CLUSTER_A = re.compile(
    r'자연기반해법|자연기반\s*솔루션|nature-based solution|nature based solution|\bNbS\b|'
    r'그린인프라|green infrastructure|'
    r'블루인프라|blue infrastructure|'
    r'블루그린인프라|블루-그린\s*인프라|블루\s*그린\s*인프라|blue-green infrastructure|blue green infrastructure|'
    r'녹색인프라|청색인프라|녹색청색인프라|녹색\s*청색\s*인프라|'
    r'저영향개발|low impact development|\bLID\b|'
    r'스펀지\s*도시|스펀지\s*시티|sponge cit|'
    r'투수성|permeab|'
    r'불투수|impervious surface|'
    r'생태계\s*서비스|ecosystem service|'
    r'\bSUDS\b|\bSuDS\b|sustainable urban drainage|'
    r'\bBMP\b|best management practice|'
    r'\bWSUD\b|water sensitive urban design|'
    r'\bIUWM\b|integrated urban water management|'
    r'생태\s*인프라|ecological infrastructure',
    re.IGNORECASE,
)

BMP_BIO_COLLISION = re.compile(
    r'뼈|골\s|골절|치아|임플란트|bone|tooth|dental|osseointegrat|hydroxyapatite|조골세포|osteoblast|'
    r'척추|spinal fusion|rhBMP|BMP-2|BMP-4|BMP-7|BMP2|BMP4|BMP7|'
    r'혐기성소화|혐기성\s*통합소화|메탄발생|생분해도|바이오가스|biogas|methane potential|anaerobic diges|'
    r'DOCf|DOC\s*f|병합소화|병합\s*혐기|매립지|매립폐기물|슬러지|랜더링|폐사축|PDMS|글리세롤|음폐수|음료제조업|'
    r'유니코드|unicode|비트맵|bitmap|스테가노그래피|유변학|rheology|베어링|bearing|정미성분|육수|조미|뇌지도|neuroimaging',
    re.IGNORECASE,
)

GEO_COLLISION = re.compile(
    r'매립지\s*차수|매립\s*시설.*차수|차수재|차수층|차수벽|라이너\b|liner|점토\s*차수|'
    r'지하수\s*오염.*차단|오염\s*지하수.*차단|반응성\s*라이너|'
    r'암반|rock mass|균열암|절리|지열발전|방사성폐기물|해수담수화|역삼투|나노재료\s*기반\s*복합막|'
    r'제방.*차수벽|댐\s*코어|댐\s*차수|저수지\s*제체|입체녹화|옥상녹화.*에너지|생육기반재|고흡수성\s*고분자|'
    r'노면\s*마찰소음|미끄럼저항|타이어',
    re.IGNORECASE,
)

RESCUE = re.compile(
    r'투수\s*포장|투수성\s*포장|투수\s*블록|투수성\s*블록|투수성\s*아스콘|투수\s*아스콘|불투수면|불투수율|'
    r'불투수\s*면적|Green\s*Block|permeable pavement|porous asphalt|투수성\s*아스팔트',
    re.IGNORECASE,
)


def norm_term(m):
    ml = m.lower()
    if ml in ('lid', 'low impact development'):
        return 'LID/저영향개발'
    if ml == 'bmp' or 'best management practice' in ml:
        return 'BMP'
    if 'permeab' in ml or '투수성' in m:
        return '투수성'
    if 'impervious' in ml or '불투수' in m:
        return '불투수'
    if 'suds' in ml or 'sustainable urban drainage' in ml:
        return 'SUDS'
    if 'wsud' in ml or 'water sensitive' in ml:
        return 'WSUD'
    if 'iuwm' in ml or 'integrated urban water' in ml:
        return 'IUWM'
    if 'ecosystem service' in ml or '생태계서비스' in m or '생태계 서비스' in m:
        return '생태계서비스'
    if 'blue-green' in ml or 'blue green' in ml or '블루그린' in m or '블루-그린' in m or '녹색청색' in m:
        return '블루그린인프라'
    if 'green infrastructure' in ml or '그린인프라' in m or '녹색인프라' in m:
        return '그린인프라'
    if 'blue infrastructure' in ml or '청색인프라' in m or '블루인프라' in m:
        return '블루인프라'
    if 'nature-based' in ml or 'nature based' in ml or 'nbs' in ml or '자연기반' in m:
        return 'NbS/자연기반해법'
    if 'sponge' in ml or '스펀지' in m:
        return '스펀지도시'
    if '생태인프라' in m or 'ecological infrastructure' in ml:
        return '생태인프라'
    return m


def classify(row):
    a_matches = row['a_matches']
    a_count = len(a_matches)
    terms = set(norm_term(m) for m in a_matches)
    text = row['search_text']

    if a_count == 0:
        return ('제외', '①', '실제 원문(제목/주제어/초록)에서 BGI 핵심용어가 확인되지 않음(검색엔진 매칭 아티팩트로 추정)')

    if terms <= {'BMP'}:
        if BMP_BIO_COLLISION.search(text):
            return ('제외', '①', 'BMP가 Best Management Practices가 아닌 Biochemical Methane Potential(혐기성소화·메탄발생잠재량) 등 무관 분야 collision으로 확인됨')
        return ('포함', '①', 'BMP(최적관리기법)가 비점오염저감·농업유출관리 맥락에서 실질적으로 다뤄짐')

    if terms <= {'투수성', '불투수'}:
        if RESCUE.search(text):
            return ('포함', '①', '투수성 포장/불투수면 등 BGI 핵심 개념이 제목/주제어/초록에 직접 포함됨')
        if GEO_COLLISION.search(text):
            return ('제외', '①', '투수성/불투수가 도시 불투수면·투수성 포장과 무관한 지질·차수재·매립 등 분야 용어로 확인됨(collision)')
        return ('포함', '①', 'BGI 핵심 개념어(투수성/불투수면)가 제목/주제어/초록에 포함됨')

    return ('포함', '①', f'BGI 핵심 개념어({", ".join(sorted(terms))})가 제목/주제어/초록에 직접 포함됨')


def main():
    df = pd.read_excel(MASTER_XLSX)
    if 'doc_id' not in df.columns:  # riss_master.xlsx가 이미 doc_id 부여된 채 저장된 경우 재부여하지 않음
        df.insert(0, 'doc_id', ['RISS_' + str(i + 1).zfill(4) for i in range(len(df))])
    df['search_text'] = df.apply(build_search_text, axis=1)
    df['a_matches'] = df['search_text'].apply(lambda t: CLUSTER_A.findall(t))

    results = df.apply(classify, axis=1, result_type='expand')
    results.columns = ['판정', '판정사유코드', '판정근거']
    df = pd.concat([df, results], axis=1)

    # 내부 중복(제목+저자+발행연도 정규화 매칭) → 최초 출현만 유지, 이후는 제외⑤
    dup_key = df['제목'].astype(str) + '||' + df['저자'].astype(str) + '||' + df['발행연도'].astype(str)
    df['dup_key'] = dup_key
    df['dup_rank'] = df.groupby('dup_key').cumcount()
    is_dup2nd = df['dup_rank'] > 0
    df.loc[is_dup2nd, '판정'] = '제외'
    df.loc[is_dup2nd, '판정사유코드'] = '⑤'
    df.loc[is_dup2nd, '판정근거'] = '동일 논문이 검색 결과에 중복 수록됨(중복문헌) — 최초 출현 건(doc_id 참조)에서 실질판정'

    print(df['판정'].value_counts())
    print(df.groupby(['판정', '판정사유코드']).size())

    # 스크리닝_기록_260918.xlsx의 RISS 시트에 반영
    wb = openpyxl.load_workbook(TRACKING_XLSX)
    ws = wb['RISS']
    for i, row in df.iterrows():
        r = i + 2
        ws.cell(row=r, column=1, value=row['doc_id'])
        ws.cell(row=r, column=2, value='RISS')
        ws.cell(row=r, column=3, value=str(row['제목'])[:250])
        ws.cell(row=r, column=4, value=row['발행연도'] if pd.notna(row['발행연도']) else None)
        ws.cell(row=r, column=5, value=str(row['학술지명'])[:200] if pd.notna(row['학술지명']) else None)
        ws.cell(row=r, column=6, value=row['판정'])
        ws.cell(row=r, column=7, value=row['판정사유코드'])
        ws.cell(row=r, column=8, value=str(row['판정근거'])[:400])
        ws.cell(row=r, column=11, value='Claude-1차')
        ws.cell(row=r, column=12, value='2026-09-21')
    wb.save(TRACKING_XLSX)
    print('저장 완료')


if __name__ == '__main__':
    main()
