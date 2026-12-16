# -*- coding: utf-8 -*-
"""
10. Scopus 수동 export 배치(9개, PUBYEAR 구간별) 병합
입력: ~/Downloads/export_*.csv (library.uos.ac.kr 경유 Scopus 웹 export, 각 배치 20,000건 이하)
출력: 코퍼스_수집/학술_국외/scopus_master.csv

9개 배치(2026-09-21 실행):
  2000-2009=14,089 / 2010-2014=17,561 / 2015-2017=16,973 / 2018-2019=15,020 /
  2020-2021=19,836 / 2022=11,274 / 2023=11,398 / 2024=13,234 / 2025=16,135
  합계 135,520 (전체 검색결과 135,521과 거의 일치, 자연 변동 1건)
"""
import pandas as pd
import glob

DOWNLOADS = "DOWNLOADS_DIR"
OUT_PATH = "PROJECT_ROOT/코퍼스_수집/학술_국외/scopus_master.csv"


def main():
    files = sorted(glob.glob(f'{DOWNLOADS}/export_*.csv'))
    print(f'{len(files)}개 파일 발견')
    dfs = [pd.read_csv(f, dtype=str) for f in files]
    merged = pd.concat(dfs, ignore_index=True)
    print('병합 전 총 행수:', len(merged))

    # EID(Scopus 고유 식별자) 기준 중복 확인 — 연도구간으로 나눠 받았으므로 이론상 중복 없어야 함
    dup = merged.duplicated(subset=['EID'], keep=False)
    print('EID 중복 행수:', dup.sum())
    merged = merged.drop_duplicates(subset=['EID'], keep='first')

    merged.to_csv(OUT_PATH, index=False)
    print('저장 완료:', OUT_PATH, len(merged), '건')
    print('초록 있는 행:', merged['Abstract'].notna().sum())


if __name__ == '__main__':
    main()
