# -*- coding: utf-8 -*-
"""
14. 카테고리(도메인)별 분리 코퍼스 조립 — 학술/언론 각각 별도 STM 파일럿용
배경: 통합(05번) 모델에서 source 효과를 진단해보니 국내정책(9건)이 토픽 18·9·7을
     거의 전담하는 등, 문서 9개짜리 소스가 문서수 대비 과대한 영향력을 갖는
     현상을 확인(토큰 총량 기준으로는 KCI 601건보다 국내정책 9건이 더 큼).
     "카테고리별로 나눠서 STM 돌려보고 판단"을 위해 학술/언론을 각각 독립
     코퍼스로 분리. 국내정책(9건)은 K=20은커녕 K=5도 통계적으로 무리라
     이번 분리 STM 대상에서 제외(참조 문서로만 유지, 05번 통합모델에는 계속 포함).

입력:
  - 코퍼스_수집/학술_국내/kci_master_v2_초록포함.xlsx (신규: 재다운로드로 초록 확보)
  - 코퍼스_수집/학술_국내/riss_master.xlsx, 코퍼스_수집/언론_국내/bigkinds_bodies.csv
  - 스크리닝_기록_260918.xlsx (포함/제외 판정)
출력:
  - STM_분석/데이터/카테고리분리_학술_STM입력.csv (RISS+KCI, 1,537건 예상)
  - STM_분석/데이터/카테고리분리_언론_STM입력.csv (BIGKinds, 537건)
  - STM_분석/데이터/소스별_STM입력/KCI_영문분리목록_v2.csv (초록 기준 재판정)
"""
import os
import re
from collections import Counter

import pandas as pd
from kiwipiepy import Kiwi

BASE = "PROJECT_ROOT"
STM_DIR = f"{BASE}/STM_분석"
TRACKING_XLSX = f"{BASE}/스크리닝_기록_260918.xlsx"
BIGKINDS_BODIES = f"{BASE}/코퍼스_수집/언론_국내/bigkinds_bodies.csv"
KCI_MASTER_V2 = f"{BASE}/코퍼스_수집/학술_국내/kci_master_v2_초록포함.xlsx"
RISS_MASTER = f"{BASE}/코퍼스_수집/학술_국내/riss_master.xlsx"

OUT_DIR = f"{STM_DIR}/데이터"
OUT_PER_SOURCE_DIR = f"{STM_DIR}/데이터/소스별_STM입력"

# 05번 스크립트와 동일 사전(비교 가능성 유지를 위해 그대로 재사용)
COMPOUND_TERMS = [
    '자연기반해법', '그린인프라', '블루인프라', '블루그린인프라', '녹색인프라', '청색인프라', '녹색청색인프라',
    '저영향개발', '스펀지도시', '투수성포장', '불투수면', '생태계서비스', '생태인프라',
    '물환경', '물순환', '물관리', '물재이용', '우수관리', '재생수', '수생태', '생물다양성', '자연환경',
    '온실가스', '블루카본', '도시열섬', '도시숲', '기후위기', '강우유출', '우수유출', '비점오염', '유역관리',
    '기후변화', '탄소중립', '탄소흡수원',
]

ENG_STOPWORDS = set("""
the of and in on at by for with from to as is are was were be been being
this that these those it its their his her they he she we you i
study analysis research using based approach method results result effect
data also than then can could may might not no but or if so such
""".split())

KR_STOPWORDS = set("""
연구 분석 결과 이용 통해 대한 위한 경우 기존 최근 본고 논문 자료 방법 검토 조사
필요 관련 이상 이하 대해 대상 실시 활용 목적 효과 가능 전체 각각 이러한 다양
개발 향후 제시 파악 확인 도출 우리 사용 진행 측면 부분 문제 상황 비교 참고
지역 국가 기관 시행 계획 추진 마련 강화 지원 제도 정책 사업 관리 운영 구축
""".split())


def eng_dominant(t, thresh=0.6):
    if not isinstance(t, str) or not t.strip():
        return True
    letters = re.findall(r'[A-Za-z가-힣]', t)
    if not letters:
        return True
    eng = sum(1 for c in letters if re.match(r'[A-Za-z]', c))
    return eng / len(letters) > thresh


def load_screening(sheet_name):
    import openpyxl
    wb = openpyxl.load_workbook(TRACKING_XLSX, data_only=True)
    ws = wb[sheet_name]
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    return pd.DataFrame(rows, columns=[c.value for c in ws[1]])


def build_bigkinds():
    screen = load_screening('BIGKinds')
    incl_ids = set(screen[screen['판정(포함/제외)'] == '포함']['doc_id'].astype(str))
    bodies = pd.read_csv(BIGKINDS_BODIES, dtype=str)
    df = bodies[bodies['id'].isin(incl_ids)].copy()
    out = pd.DataFrame({
        'doc_id': 'BIGKinds_' + df['id'],
        'source': 'BIGKinds', 'domain': '언론(국내)',
        'title': df['title'], 'year': df['date'].str[:4].astype(int),
        'text': df['content'], 'text_type': 'full_text',
    })
    return out


def build_riss():
    riss = pd.read_excel(RISS_MASTER)
    if 'doc_id' not in riss.columns:
        riss.insert(0, 'doc_id', ['RISS_' + str(i + 1).zfill(4) for i in range(len(riss))])
    screen = load_screening('RISS')
    incl_ids = set(screen[screen['판정(포함/제외)'] == '포함']['doc_id'].astype(str))
    df = riss[riss['doc_id'].isin(incl_ids)].copy()

    def get_text(row):
        ab = row['국문 초록 (Abstract)']
        if isinstance(ab, str) and ab.strip() and ab.strip().lower() != 'nan' and not eng_dominant(ab):
            return ab, 'abstract'
        return str(row['제목']), 'title_fallback'

    df[['text', 'text_type']] = df.apply(lambda r: pd.Series(get_text(r)), axis=1)
    out = pd.DataFrame({
        'doc_id': df['doc_id'], 'source': 'RISS', 'domain': '학술(국내)',
        'title': df['제목'], 'year': pd.to_numeric(df['발행연도'], errors='coerce'),
        'text': df['text'], 'text_type': df['text_type'],
    })
    return out


def build_kci_v2():
    """v2: kci_master_v2_초록포함.xlsx의 실제 초록 사용(기존은 제목+키워드만 사용해 평균 14토큰).
    초록이 원천적으로 없는 건(90건, §직전 진단에서 확인)만 제목+한국어키워드로 폴백."""
    kci_master = pd.read_excel(KCI_MASTER_V2)
    screen = load_screening('KCI')
    incl = screen[(screen['판정(포함/제외)'] == '포함')].copy()
    df = incl.merge(
        kci_master[['논문ID', '키워드(한국어)', '초록']], left_on='doc_id', right_on='논문ID', how='left'
    )

    def get_text(row):
        ab = row.get('초록')
        if isinstance(ab, str) and ab.strip() and ab.strip().lower() != 'nan':
            return ab, 'abstract'
        # 초록 없음 → 기존 방식(제목+한국어키워드)으로 폴백
        parts = []
        if pd.notna(row.get('title')):
            parts.append(str(row['title']))
        if pd.notna(row.get('키워드(한국어)')):
            parts.append(str(row['키워드(한국어)']))
        return ' '.join(parts), 'title_fallback'

    df[['text', 'text_type']] = df.apply(lambda r: pd.Series(get_text(r)), axis=1)

    # 영문 우세 판정을 초록 기준으로 재실행(기존 244→223건은 제목+키워드 기준이었음 — 초록 기준으로 달라질 수 있음)
    excl_eng = df['text'].apply(eng_dominant)
    print(f'[KCI v2] 영문 우세로 국문 코퍼스에서 분리: {excl_eng.sum()}건 '
          f'(기존 제목+키워드 기준 223건과 비교 참고, 스크리닝 판정은 포함 유지)')
    print(f'[KCI v2] text_type 분포:')
    print(df[~excl_eng]['text_type'].value_counts())

    df[excl_eng][['doc_id', 'title', 'date/year']].to_csv(
        f'{OUT_PER_SOURCE_DIR}/KCI_영문분리목록_v2.csv', index=False
    )

    df_kr = df[~excl_eng].copy()
    out = pd.DataFrame({
        'doc_id': df_kr['doc_id'], 'source': 'KCI', 'domain': '학술(국내)',
        'title': df_kr['title'], 'year': pd.to_numeric(df_kr['date/year'], errors='coerce'),
        'text': df_kr['text'], 'text_type': df_kr['text_type'],
    })
    return out


def tokenize_corpus(df, label):
    kiwi = Kiwi()
    for w in COMPOUND_TERMS:
        kiwi.add_user_word(w, 'NNG', 0)

    def tokenize(text):
        if not isinstance(text, str) or not text.strip():
            return []
        text = text[:20000]
        tokens = kiwi.tokenize(text)
        keep_tags = {'NNG', 'NNP', 'SL'}
        out = []
        for t in tokens:
            if t.tag in keep_tags and len(t.form) > 1:
                if t.tag == 'SL' and t.form.lower() in ENG_STOPWORDS:
                    continue
                out.append(t.form)
        return out

    df = df.copy()
    df['tokens'] = df['text'].apply(tokenize)

    df_counts = Counter()
    for toks in df['tokens']:
        for w in set(toks):
            df_counts[w] += 1
    n_docs = len(df)
    vocab = {w for w, c in df_counts.items() if c >= 3 and c / n_docs <= 0.5 and w not in KR_STOPWORDS}
    print(f'[{label}] 문서수={n_docs}, 필터 후 어휘 수={len(vocab)}')

    df['tokens_f'] = df['tokens'].apply(lambda toks: [w for w in toks if w in vocab])
    df['doc_text'] = df['tokens_f'].apply(lambda toks: ' '.join(toks))
    df['n_tokens'] = df['tokens_f'].apply(len)
    before = len(df)
    df = df[df['n_tokens'] > 0].copy()
    if before != len(df):
        print(f'[{label}] 토큰 0개(빈 문서) {before - len(df)}건 제외')
    return df


def main():
    os.makedirs(OUT_PER_SOURCE_DIR, exist_ok=True)

    riss = build_riss()
    kci = build_kci_v2()
    academic = pd.concat([riss, kci], ignore_index=True)
    print('\n=== 학술(RISS+KCI) 통합 ===')
    print(academic.groupby('source').size())
    academic = tokenize_corpus(academic, '학술')
    academic[['doc_id', 'source', 'domain', 'year', 'title', 'n_tokens', 'doc_text']].to_csv(
        f'{OUT_DIR}/카테고리분리_학술_STM입력.csv', index=False
    )

    news = build_bigkinds()
    print('\n=== 언론(BIGKinds) ===')
    print(len(news), '건')
    news = tokenize_corpus(news, '언론')
    news[['doc_id', 'source', 'domain', 'year', 'title', 'n_tokens', 'doc_text']].to_csv(
        f'{OUT_DIR}/카테고리분리_언론_STM입력.csv', index=False
    )

    print('\n저장 완료:')
    print(f'  {OUT_DIR}/카테고리분리_학술_STM입력.csv ({len(academic)}건)')
    print(f'  {OUT_DIR}/카테고리분리_언론_STM입력.csv ({len(news)}건)')


if __name__ == '__main__':
    main()
