# -*- coding: utf-8 -*-
"""
03. 국외 정책기관 5곳(World Bank/EEA/UNEP/EPA/OECD) "포함" 판정 문서의 본문 텍스트 재추출
- 스크리닝 단계(term-density 방식)에서 이미 pdftotext로 카운트만 했던 것을,
  STM 입력용으로 전체 텍스트를 다시 뽑아 corpus_text/policy/ 에 저장
- 입력: 스크리닝 결과 JSON (idx/fname/verdict) — 각 기관 term-density 스크리닝 스크립트의 산출물
- 출력: STM_분석/데이터/policy_fulltext/{source}_{idx}.txt
"""
import json
import os
import subprocess

SCREENING_JSON = {
    'wb': 'PROJECT_ROOT/STM_분석/결과/screening_json/wb_final.json',
    'unep': 'PROJECT_ROOT/STM_분석/결과/screening_json/unep_final.json',
    'epa': 'PROJECT_ROOT/STM_분석/결과/screening_json/epa_final.json',
    'oecd': 'PROJECT_ROOT/STM_분석/결과/screening_json/oecd_results.json',
    'eea': 'PROJECT_ROOT/STM_분석/결과/screening_json/eea_results.json',
}
SRC_DIR = {
    'wb': 'PROJECT_ROOT/코퍼스_수집/정책_국외/원문/worldbank',
    'unep': 'PROJECT_ROOT/코퍼스_수집/정책_국외/원문/unep',
    'epa': 'PROJECT_ROOT/코퍼스_수집/정책_국외/원문/epa',
    'oecd': 'PROJECT_ROOT/코퍼스_수집/정책_국외/원문/oecd',
    'eea': 'PROJECT_ROOT/코퍼스_수집/정책_국외/원문/eea',
}
OUT_DIR = "PROJECT_ROOT/STM_분석/데이터/policy_fulltext"


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    summary = {}
    for src, jpath in SCREENING_JSON.items():
        data = json.load(open(jpath, encoding='utf-8'))
        incl = [d for d in data if d.get('verdict') == '포함']
        ok, fail = 0, 0
        for d in incl:
            fname = d.get('fname')
            if not fname:
                fail += 1
                continue
            path = os.path.join(SRC_DIR[src], fname)
            if not os.path.exists(path):
                fail += 1
                continue
            docid = f"{src}_{d['idx']}"
            outpath = os.path.join(OUT_DIR, f'{docid}.txt')
            if path.lower().endswith('.pdf'):
                r = subprocess.run(['pdftotext', path, outpath], capture_output=True, timeout=60)
                ok += (r.returncode == 0)
            else:
                with open(path, encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                with open(outpath, 'w', encoding='utf-8') as f:
                    f.write(content)
                ok += 1
        summary[src] = {'포함': len(incl), '추출성공': ok, '실패': fail}
        print(src, summary[src])


if __name__ == '__main__':
    main()
