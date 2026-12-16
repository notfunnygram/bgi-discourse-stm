# -*- coding: utf-8 -*-
"""
02. KCI x RISS 소스간 중복 제거
- KCI(한국학술지인용색인)와 RISS(학술연구정보서비스)는 색인 대상이 크게 겹침
  (RISS가 KCI 등재지를 포함한 훨씬 넓은 범위를 색인) → 같은 논문이 두 소스 모두에서 "포함" 판정될 수 있음
- 제목 정규화(공백/기호 제거, "=" 뒤 영문 부제 제거) 매칭으로 겹치는 논문 탐지
- 텍스트 품질(RISS는 초록 보유, KCI는 제목+키워드뿐) 기준으로 RISS를 대표로 채택,
  KCI 쪽 중복 건은 사유⑤(중복문헌)로 재분류 — 스크리닝 판정 자체(포함)는 유지하고
  "국문 STM 입력 코퍼스"에서만 제외

발견: 438건이 양쪽에 모두 포함되어 있었음 (KCI 포함 1,262건의 35%, RISS 포함 936건의 47%)
"""
import re
import pandas as pd
import openpyxl

TRACKING_XLSX = "PROJECT_ROOT/스크리닝_기록_260918.xlsx"


def norm_title(t):
    if not isinstance(t, str):
        return ''
    t = t.split('=')[0]  # "국문제목 = English title" 형태에서 국문만 사용
    t = re.sub(r'[^\w가-힣]', '', t)
    return t.lower().strip()


def main():
    wb = openpyxl.load_workbook(TRACKING_XLSX)

    def sheet_to_df(name):
        ws = wb[name]
        header = [c.value for c in ws[1]]
        rows = [[c.value for c in r] for r in ws.iter_rows(min_row=2)]
        return pd.DataFrame(rows, columns=header), ws, header

    kci_df, kci_ws, kci_header = sheet_to_df('KCI')
    riss_df, _, _ = sheet_to_df('RISS')

    kci_df['norm_title'] = kci_df['title'].apply(norm_title)
    riss_df['norm_title'] = riss_df['title'].apply(norm_title)
    riss_titles = set(riss_df['norm_title']) - {''}

    is_dup_in_riss = kci_df['norm_title'].apply(lambda t: t != '' and t in riss_titles)
    print('KCI 중 RISS와 중복(재분류 대상):', is_dup_in_riss.sum())

    col_docid = kci_header.index('doc_id') + 1
    col_verdict = kci_header.index('판정(포함/제외)') + 1
    col_code = kci_header.index('판정사유코드') + 1
    col_reason = kci_header.index('판정근거') + 1

    dup_ids = set(kci_df.loc[is_dup_in_riss, 'doc_id'])
    updated = 0
    for row in kci_ws.iter_rows(min_row=2):
        if row[col_docid - 1].value in dup_ids:
            row[col_verdict - 1].value = '제외'
            row[col_code - 1].value = '⑤'
            row[col_reason - 1].value = (
                '동일 논문이 RISS에도 포함되어 있음(중복문헌, 소스간 중복) — '
                'RISS 판정을 대표로 채택(초록 확보로 텍스트 품질 우위)'
            )
            updated += 1
    print('실제 업데이트된 행:', updated)

    # 진행현황 대시보드의 KCI 행 갱신
    ws2 = wb['진행현황']
    for row in ws2.iter_rows(min_row=1, max_row=20):
        if row[0].value == 'KCI':
            r = row[0].row
            ws2.cell(row=r, column=5, value=824)    # 포함 (1262-438)
            ws2.cell(row=r, column=6, value=1455)   # 제외 (1017+438)
            ws2.cell(row=r, column=7, value=0)
            ws2.cell(row=r, column=8, value='KCI-RISS 소스간 중복 438건 제외(RISS 대표 채택, 2026-09-21)')
            break

    wb.save(TRACKING_XLSX)
    print('저장 완료')


if __name__ == '__main__':
    main()
