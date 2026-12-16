# -*- coding: utf-8 -*-
"""
29. [카테고리분리] 영문언론(ProQuest Global Newsstream) 단독 코퍼스 조립 — 6번째 도메인
14번(국문 학술/언론 분리), 19번(영문 학술/정책 분리)과 동일한 도메인분리 설계 원칙 적용.
단일 소스(ProQuest만)이므로 17/18번(국문언론, 역시 단일소스 BIGKinds) 방식을 따라
prevalence 공식에 source 공변량 없이 ~ s(year)만 사용.

입력: STM_분석/데이터/영문언론_스크리닝/proquest_포함_전문.csv (28번 스크립트 산출물, 2,389건)
출력: STM_분석/데이터/카테고리분리_영문언론_STM입력.csv
"""
import pandas as pd

BASE = "PROJECT_ROOT"
STM_DIR = f"{BASE}/STM_분석"


def main():
    df = pd.read_csv(f'{STM_DIR}/데이터/영문언론_스크리닝/proquest_포함_전문.csv')

    rows = []
    for _, r in df.iterrows():
        title = r['Title'] if pd.notna(r['Title']) else ''
        abstract = r['Abstract'] if pd.notna(r['Abstract']) else ''
        text = f"{title} {abstract}"
        rows.append({
            'doc_id': f"ProQuest_{r['StoreId']}",
            'source': 'ProQuest',
            'domain': '언론(국외)',
            'year': r['year'],
            'title': title,
            'text': text,
        })

    out = pd.DataFrame(rows)
    out['year'] = pd.to_numeric(out['year'], errors='coerce')
    out['text'] = out['text'].fillna('').astype(str)
    out = out[out['text'].str.strip() != '']
    out = out.drop_duplicates(subset=['doc_id'], keep='first')

    print('영문언론(ProQuest) 최종:', len(out), '건')
    print(out.groupby(out['year'].astype('Int64')).size().tail(15))

    out_path = f'{STM_DIR}/데이터/카테고리분리_영문언론_STM입력.csv'
    out[['doc_id', 'source', 'domain', 'year', 'title', 'text']].to_csv(out_path, index=False)
    print('저장 완료:', out_path)


if __name__ == '__main__':
    main()
