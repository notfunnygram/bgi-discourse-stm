# -*- coding: utf-8 -*-
"""
61. 국문정책 코퍼스 — 국가급 문서 원문·메타데이터 정정 (2026-11-23, 최종심사 보완)

발견 경위(60번 점검분석 후 77건 관련성 점검 중):
  - NP_05 영산강섬진강제주권유역물관리종합계획: 원본이 'Microsoft Print to PDF' 스캔본이라 텍스트
    레이어가 없음. 04번에서 ocrmypdf로 OCR은 해두었으나 23번이 원본 PDF를 읽어 '농식품부' 반복
    119토큰만 들어가 있었음 → 300dpi + tesseract kor 직접 OCR로 재추출.
    (기존 ocrmypdf 결과는 '기 후 변'처럼 음절이 띄어져 형태소 분석이 깨지므로 쓰지 않음)
  - NP_03 낙동강유역물관리종합계획: 같은 스캔본 문제로 0토큰 → 23번 조립 단계에서 자동 탈락해
    있었음 → NP_05와 같은 방식으로 OCR해 포함.
  - NP_14 제3차 국가 기후위기 적응 강화대책(2023.6): 텍스트 레이어 없는 이미지 PDF라 0토큰 →
    자동 탈락해 있었음 → 같은 방식으로 OCR해 포함.
  - NP_07: 원문 표지가 '국가 기후위기 적극 대응 대책(제4차 국가 기후위기 적응대책)', 2025.12,
    발간등록번호 11-1482000-100071-13. 261004 사실확인에서 '제3차 강화대책(2023)'으로 정정한 것은
    오류였음 → 제목·연도를 제4차(2025)로 재정정.
  - NP_23 2030 NDC 상향안: UNFCCC 제출 영문본이 국문 도메인에 들어가 있었음 → 국문본
    '2030 국가 온실가스 감축목표(NDC) 상향안'(2021.10.18, 관계부처 합동; 정책브리핑 korea.kr
    보도자료 '2050 탄소중립, 미래 생존을 위한 마지막 기회' 별첨2)으로 교체.

원칙: 23번 파이프라인(추출·Kiwi 토큰화·문서빈도 필터 c>=3, c/n<=0.5, 불용어)을 그대로 재사용하고,
      토큰화 입력도 23번과 같은 81건(문서빈도 필터의 분모 유지). 최종 문서 집합은 현 77건 +
      NP_03 + NP_14 = 79건. 연도·제목은 현 77건(45번 사실확인 반영본)을 따르되 위 정정만 덮어씀.
입력 : 데이터/카테고리분리_국문정책_STM입력.csv (현 77건, 메타데이터 기준)
출력 : 데이터/카테고리분리_국문정책_STM입력_v2_국가문서정정.csv (기존 파일은 덮어쓰지 않음)
       결과_심사보완/10_국문정책_국가문서정정_토큰변화.csv
실행 : 구글 드라이브 스트리밍에서 pdftotext 시간초과가 나면
       POLICY_DIR_LOCAL=<원문 폴더 로컬 복사본> python3 61_....py
"""
import importlib.util
import os
import sys

import pandas as pd

BASE = "PROJECT_ROOT"
STM_DIR = f"{BASE}/STM_분석"

spec = importlib.util.spec_from_file_location("asm23", f"{STM_DIR}/코드/23_국문정책_코퍼스조립.py")
asm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(asm)
if os.environ.get("POLICY_DIR_LOCAL"):
    asm.POLICY_DIR = os.environ["POLICY_DIR_LOCAL"]

NEW_INPUTS = {
    "NP_03": ["OCR:03_낙동강_tesseract300.txt"],
    "NP_05": ["OCR:05_영산강섬진강제주권_tesseract300.txt"],
    "NP_14": ["OCR:14_제3차국가기후위기적응강화대책_tesseract300.txt"],
    "NP_23": ["2030_NDC_상향안_국문_관계부처합동_20211018.pdf"],
}
asm.NATIONAL_DOCS = [(d, t, y, NEW_INPUTS.get(d, f), h) for (d, t, y, f, h) in asm.NATIONAL_DOCS]

ADD_DOCS = ["NP_03", "NP_14"]
META_FIX = {  # doc_id: (year, title)
    "NP_03": (2023, "낙동강유역물관리종합계획 2021-2030"),  # 4대강 유역계획 최초수립 2023.10(261004 사실확인과 동일 기준)
    "NP_14": (2023, "제3차 국가 기후위기 적응 강화대책(2023~2025)"),
    "NP_07": (2025, "국가 기후위기 적극 대응 대책(제4차 국가 기후위기 적응대책, 2026~2030)"),
    "NP_23": (2021, "2030 국가 온실가스 감축목표(NDC) 상향안(국문) 2021"),
}


def main(check_only=False):
    cur = pd.read_csv(f"{STM_DIR}/데이터/카테고리분리_국문정책_STM입력.csv")
    print("현재 STM 입력:", len(cur), "건")

    national = asm.build_national()
    kei = asm.build_kei()
    krihs = asm.build_krihs()
    combined = pd.concat([national, kei, krihs], ignore_index=True)
    print("토큰화 입력(23번과 동일 집합):", len(combined), "건")
    tok = asm.tokenize_corpus(combined)

    # [어휘 고정] 문서빈도 필터(c/n<=0.5)는 문서 집합에 따라 어휘가 바뀌므로, 물관리 계획 3건이 추가되면
    # '비점오염'·'재난'·'배수' 같은 핵심어가 50%를 넘어 통째로 빠진다(1차 실행에서 확인, 235개 탈락).
    # 정정 대상이 아닌 문서까지 바뀌지 않도록 기존 STM 입력의 어휘집을 그대로 고정하고,
    # 모든 문서의 원 토큰열을 이 어휘로만 거른다(VOCAB_MODE=refilter 로 실행하면 1차 방식).
    if os.environ.get("VOCAB_MODE", "fixed") == "fixed":
        vocab = set(w for t in cur["doc_text"] for w in str(t).split())
        tok["tokens_f"] = tok["tokens"].apply(lambda t: [w for w in t if w in vocab])
        tok["doc_text"] = tok["tokens_f"].apply(" ".join)
        tok["n_tokens"] = tok["tokens_f"].apply(len)
        print("어휘 고정 모드: 기존 어휘", len(vocab), "개")

    keep_ids = list(cur["doc_id"]) + ADD_DOCS
    tok = tok[tok["doc_id"].isin(keep_ids)].copy()
    meta = cur.set_index("doc_id")[["year", "title"]]
    tok["year"] = tok["doc_id"].map(meta["year"])
    tok["title"] = tok["doc_id"].map(meta["title"])
    for d, (y, t) in META_FIX.items():
        tok.loc[tok["doc_id"] == d, ["year", "title"]] = [y, t]
    missing = set(keep_ids) - set(tok["doc_id"])
    assert not missing, f"누락 문서: {missing}"

    m = cur.merge(tok[["doc_id", "n_tokens", "doc_text"]], on="doc_id", how="outer", suffixes=("_old", "_new"))
    m["same_text"] = m["doc_text_old"] == m["doc_text_new"]
    m["d_tokens"] = m["n_tokens_new"].fillna(0) - m["n_tokens_old"].fillna(0)
    fixed = list(NEW_INPUTS)
    print("\n[정정 문서]")
    print(m[m.doc_id.isin(fixed)][["doc_id", "n_tokens_old", "n_tokens_new"]].to_string(index=False))
    others = m[~m.doc_id.isin(fixed)]
    print(f"\n[나머지 {len(others)}건] 토큰열 동일: {others.same_text.sum()}건, "
          f"토큰 수 변화 합계 {others.d_tokens.sum():.0f} (평균 {others.d_tokens.mean():.1f})")
    m[["doc_id", "n_tokens_old", "n_tokens_new", "d_tokens", "same_text"]].to_csv(
        f"{STM_DIR}/결과_심사보완/10_국문정책_국가문서정정_토큰변화{'' if os.environ.get('VOCAB_MODE','fixed')=='fixed' else '_어휘재계산'}.csv", index=False, encoding="utf-8-sig")

    # [정정 문서만 교체] 2차 실행에서 어휘를 고정해도 나머지 75건 토큰열이 원본과 달랐음(문서당 평균 +213,
    # '정보'·'시스템'·'지원' 등 — 9월 이후 kiwipiepy 버전 변경으로 복합명사 분절이 달라진 것으로 판단).
    # 따라서 정정 대상이 아닌 문서는 기존 STM 입력의 doc_text를 그대로 쓰고, 정정 대상 4건
    # (NP_03·NP_05·NP_14·NP_23)만 새 토큰열(기존 어휘로 필터)로 넣는다. NP_07은 메타데이터만 정정.
    if os.environ.get("VOCAB_MODE", "fixed") == "fixed":
        keep_old = ~tok["doc_id"].isin(list(NEW_INPUTS))
        old_text = cur.set_index("doc_id")
        tok.loc[keep_old, "doc_text"] = tok.loc[keep_old, "doc_id"].map(old_text["doc_text"])
        tok.loc[keep_old, "n_tokens"] = tok.loc[keep_old, "doc_id"].map(old_text["n_tokens"])
        chk = cur.merge(tok[["doc_id", "doc_text"]], on="doc_id", suffixes=("_o", "_n"))
        print("정정 외 문서 토큰열 원본과 동일:", (chk.doc_text_o == chk.doc_text_n).sum(), "/", len(chk) - 2)

    if check_only:
        return
    order = keep_ids
    out = tok.set_index("doc_id").loc[order].reset_index()
    suffix = "" if os.environ.get("VOCAB_MODE", "fixed") == "fixed" else "_어휘재계산"
    out_path = f"{STM_DIR}/데이터/카테고리분리_국문정책_STM입력_v2_국가문서정정{suffix}.csv"
    out[["doc_id", "source", "domain", "year", "title", "n_tokens", "doc_text"]].to_csv(out_path, index=False)
    print("\n저장:", out_path, len(out), "건")


if __name__ == "__main__":
    main(check_only="--check" in sys.argv)
