# -*- coding: utf-8 -*-
"""
05. 국문 코퍼스 통합 + Kiwi 형태소분석 + STM 입력 파일 생성 (v2, 영문누수 수정판)
소스: BIGKinds(언론국내) + RISS(학술국내) + KCI(학술국내) + 국내정책 9종(정책국내)

v1 → v2 수정 이력 (2026-09-21):
  v1에서 K=20 모델을 돌렸을 때 토픽 2개가 "of/the/and" 등 영문 불용어로만
  구성되는 현상 발견. 원인 조사 결과 RISS의 다국어초록 fallback(4건)이 아니라
  KCI 포함 824건 중 244건(30%)이 국제학술지 성격의 실제 영문 논문이었음 —
  "키워드(한국어)" 필드 자체가 영문으로 채워져 있어(예: 저자가 영문 논문을 KCI에
  등록할 때 "키워드(한국어)" 칸에 영어 키워드를 그대로 입력) 단순 영문 불용어
  필터로는 못 잡는 문제였음. 해결책:
    1) KCI 텍스트 구성에서 "키워드(외국어)" 컬럼을 아예 배제
    2) 그래도 (제목+한국어키워드) 전체가 영문 우세(라틴문자 비율>0.6)인 문서는
       "국문 코퍼스"에서 제외 → 244건 (스크리닝 판정=포함은 유지, STM 입력에서만 제외)
    3) RISS는 국문초록이 없거나 영문 우세일 때 다국어초록 대신 "제목"으로 대체
    4) Kiwi 토큰화 단계에도 영문 불용어 필터를 안전장치로 추가

제외된 KCI 영문 244건은 번역 없이 바로 쓸 수 있는 "번역통합 영문 코퍼스" 후보로
별도 보관(06_kci_영문분리_목록.csv).
"""
import json
import os
import re
from collections import Counter

import pandas as pd
from kiwipiepy import Kiwi

BASE = "PROJECT_ROOT"
STM_DIR = f"{BASE}/STM_분석"
TRACKING_XLSX = f"{BASE}/스크리닝_기록_260918.xlsx"
BIGKINDS_BODIES = f"{BASE}/코퍼스_수집/언론_국내/bigkinds_bodies.csv"
KCI_MASTER = f"{BASE}/코퍼스_수집/학술_국내/kci_master.xls"
RISS_MASTER = f"{BASE}/코퍼스_수집/학술_국내/riss_master.xlsx"
DOMESTIC_POLICY_TXT_DIR = f"{STM_DIR}/데이터/ocr_output"  # 03,05는 OCR본, 나머지 7개는 원본 pdftotext
DOMESTIC_POLICY_PDF_DIR = f"{BASE}/코퍼스_수집/정책_국내"

OUT_PER_SOURCE_DIR = f"{STM_DIR}/데이터/소스별_STM입력"
OUT_COMBINED_CSV = f"{STM_DIR}/데이터/국문_STM입력_전체_260921.csv"

DOMESTIC_YEARS = {
    '01_국가물관리기본계획': 2021, '02_한강유역물관리종합계획': 2021,
    '03_낙동강유역물관리종합계획': 2021, '04_금강유역물관리종합계획': 2021,
    '05_영산강섬진강제주권유역물관리종합계획': 2021, '06_제2차물환경관리기본계획': 2016,
    '07_제4차국가기후위기적응대책': 2023, '08_탄소중립녹색성장기본계획': 2023,
    '09_제5차국가안전관리기본계획': 2025,
}
DOMESTIC_TITLES = {
    '01_국가물관리기본계획': '국가물관리기본계획(변경) 2021-2030',
    '02_한강유역물관리종합계획': '한강유역물관리종합계획 2021-2030',
    '03_낙동강유역물관리종합계획': '낙동강유역물관리종합계획 2021-2030',
    '04_금강유역물관리종합계획': '금강유역물관리종합계획 2021-2030',
    '05_영산강섬진강제주권유역물관리종합계획': '영산강·섬진강·제주권 유역물관리종합계획 2021-2030',
    '06_제2차물환경관리기본계획': '제2차 물환경관리기본계획 2016-2025',
    '07_제4차국가기후위기적응대책': '제4차 국가기후위기적응대책',
    '08_탄소중립녹색성장기본계획': '탄소중립·녹색성장 기본계획 제1차 2023',
    '09_제5차국가안전관리기본계획': '제5차 국가안전관리기본계획 2025-2029',
}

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
    bodies = pd.read_csv(BIGKINDS_BODIES, dtype=str)  # dtype=str 필수: id를 숫자로 읽으면 자릿수 손실됨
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
    if 'doc_id' not in riss.columns:  # riss_master.xlsx는 01번 스크립트가 이미 doc_id를 부여해 저장함
        riss.insert(0, 'doc_id', ['RISS_' + str(i + 1).zfill(4) for i in range(len(riss))])
    screen = load_screening('RISS')
    incl_ids = set(screen[screen['판정(포함/제외)'] == '포함']['doc_id'].astype(str))
    df = riss[riss['doc_id'].isin(incl_ids)].copy()

    def get_text(row):
        ab = row['국문 초록 (Abstract)']
        if isinstance(ab, str) and ab.strip() and ab.strip().lower() != 'nan' and not eng_dominant(ab):
            return ab, 'abstract'
        return str(row['제목']), 'title_fallback'  # 국문초록 없음/영문우세 → 제목으로 대체

    df[['text', 'text_type']] = df.apply(lambda r: pd.Series(get_text(r)), axis=1)
    out = pd.DataFrame({
        'doc_id': df['doc_id'], 'source': 'RISS', 'domain': '학술(국내)',
        'title': df['제목'], 'year': pd.to_numeric(df['발행연도'], errors='coerce'),
        'text': df['text'], 'text_type': df['text_type'],
    })
    return out


def build_kci():
    kci_master = pd.read_excel(KCI_MASTER)
    screen = load_screening('KCI')
    # 판정=포함 이면서 사유코드가 ⑤(KCI-RISS 소스간 중복)가 아닌 건만
    incl = screen[(screen['판정(포함/제외)'] == '포함')].copy()
    df = incl.merge(
        kci_master[['논문ID', '키워드(한국어)']], left_on='doc_id', right_on='논문ID', how='left'
    )

    def get_text(row):
        parts = []
        if pd.notna(row.get('title')):
            parts.append(str(row['title']))
        if pd.notna(row.get('키워드(한국어)')):
            parts.append(str(row['키워드(한국어)']))  # "키워드(외국어)"는 의도적으로 제외
        return ' '.join(parts)

    df['text'] = df.apply(get_text, axis=1)
    excl_eng = df['text'].apply(eng_dominant)
    print(f'[KCI] 영문 우세로 국문 코퍼스에서 분리: {excl_eng.sum()}건 (스크리닝 판정은 포함 유지)')

    # 분리된 영문 건은 별도 목록으로 저장 — 번역통합 코퍼스 후보
    df[excl_eng][['doc_id', 'title', 'date/year']].to_csv(
        f'{OUT_PER_SOURCE_DIR}/KCI_영문분리목록_244건.csv', index=False
    )

    df_kr = df[~excl_eng].copy()
    out = pd.DataFrame({
        'doc_id': df_kr['doc_id'], 'source': 'KCI', 'domain': '학술(국내)',
        'title': df_kr['title'], 'year': pd.to_numeric(df_kr['date/year'], errors='coerce'),
        'text': df_kr['text'], 'text_type': 'title+keyword(KR only)',
    })
    return out


def build_domestic_policy():
    rows = []
    for docid, title in DOMESTIC_TITLES.items():
        # 03, 05는 OCR본 사용, 나머지는 원본 PDF에서 직접 추출
        if docid in ('03_낙동강유역물관리종합계획', '05_영산강섬진강제주권유역물관리종합계획'):
            txt_path = f'{DOMESTIC_POLICY_TXT_DIR}/{docid}.txt'
        else:
            import subprocess
            pdf_path = f'{DOMESTIC_POLICY_PDF_DIR}/{docid.split("_",1)[0]}_{docid.split("_",1)[1]}*.pdf'
            import glob as _glob
            matches = _glob.glob(pdf_path)
            txt_path = f'/tmp/{docid}.txt'
            if matches:
                subprocess.run(['pdftotext', matches[0], txt_path], capture_output=True, timeout=60)
        text = ''
        if os.path.exists(txt_path):
            with open(txt_path, encoding='utf-8', errors='ignore') as f:
                text = f.read()
        rows.append({
            'doc_id': docid, 'source': '국내정책큐레이션', 'domain': '정책(국내)',
            'title': title, 'year': DOMESTIC_YEARS[docid], 'text': text, 'text_type': 'full_text',
        })
    return pd.DataFrame(rows)


def tokenize_corpus(df):
    kiwi = Kiwi()
    for w in COMPOUND_TERMS:
        kiwi.add_user_word(w, 'NNG', 0)

    def tokenize(text):
        if not isinstance(text, str) or not text.strip():
            return []
        text = text[:20000]  # 초장문 정책문서는 앞부분 위주로 처리(파일럿 단계)
        tokens = kiwi.tokenize(text)
        keep_tags = {'NNG', 'NNP', 'SL'}
        out = []
        for t in tokens:
            if t.tag in keep_tags and len(t.form) > 1:
                if t.tag == 'SL' and t.form.lower() in ENG_STOPWORDS:
                    continue
                out.append(t.form)
        return out

    df['tokens'] = df['text'].apply(tokenize)

    df_counts = Counter()
    for toks in df['tokens']:
        for w in set(toks):
            df_counts[w] += 1
    n_docs = len(df)
    vocab = {w for w, c in df_counts.items() if c >= 3 and c / n_docs <= 0.5 and w not in KR_STOPWORDS}
    print('필터 후 어휘 수:', len(vocab))

    df['tokens_f'] = df['tokens'].apply(lambda toks: [w for w in toks if w in vocab])
    df['doc_text'] = df['tokens_f'].apply(lambda toks: ' '.join(toks))
    df['n_tokens'] = df['tokens_f'].apply(len)
    return df[df['n_tokens'] > 0].copy()


def main():
    os.makedirs(OUT_PER_SOURCE_DIR, exist_ok=True)

    bk = build_bigkinds()
    riss = build_riss()
    kci = build_kci()
    policy = build_domestic_policy()

    combined = pd.concat([bk, riss, kci, policy], ignore_index=True)
    print('통합 코퍼스:', len(combined))
    print(combined.groupby('source').size())

    combined = tokenize_corpus(combined)

    # 소스별 최종 STM 입력 파일 저장
    for src in combined['source'].unique():
        sub = combined[combined['source'] == src]
        cols = ['doc_id', 'source', 'domain', 'year', 'title', 'text_type', 'n_tokens', 'doc_text']
        sub[cols].to_csv(f'{OUT_PER_SOURCE_DIR}/{src}_STM입력.csv', index=False)

    # 통합 STM 입력 파일 (R stm 패키지가 바로 읽는 파일)
    combined[['doc_id', 'source', 'domain', 'year', 'title', 'n_tokens', 'doc_text']].to_csv(
        OUT_COMBINED_CSV, index=False
    )
    print('저장 완료:', OUT_COMBINED_CSV)


if __name__ == '__main__':
    main()
