#!/bin/bash
# 04. 낙동강·영산강섬진강제주권 유역물관리종합계획 — 스캔 PDF OCR
#
# 발견 경위: pdftotext로 9개 국내정책 문서를 일괄 추출했을 때 이 2개 문서만
# 8~14KB로 비정상적으로 작음(나머지는 150~600KB) → 확인해보니 스캔 이미지 PDF라
# 텍스트 레이어가 없고, pdftotext가 장식용 글리프(❙ 등)만 추출한 것으로 판명.
#
# 조치: Homebrew로 tesseract(한국어 언어팩 포함) + ocrmypdf 설치 후 강제 OCR.
# 결과: 8KB → 218KB(낙동강), 14KB → 251KB(영산강) — 표/지도가 많은 구간은
# 여전히 글자가 깨지지만 서술형 본문은 대체로 읽을 수 있는 수준으로 개선됨.
#
# 사전 설치 (최초 1회):
#   brew install tesseract tesseract-lang ocrmypdf

set -e

SRC_DIR="PROJECT_ROOT/코퍼스_수집/정책_국내"
OUT_DIR="PROJECT_ROOT/STM_분석/데이터/ocr_output"
mkdir -p "$OUT_DIR"

ocrmypdf --force-ocr -l kor+eng --output-type pdf \
  "$SRC_DIR/03_낙동강유역물관리종합계획_2021-2030.pdf" \
  "$OUT_DIR/03_낙동강.pdf"

ocrmypdf --force-ocr -l kor+eng --output-type pdf \
  "$SRC_DIR/05_영산강섬진강제주권유역물관리종합계획_2021-2030.pdf" \
  "$OUT_DIR/05_영산강.pdf"

pdftotext "$OUT_DIR/03_낙동강.pdf" "$OUT_DIR/03_낙동강유역물관리종합계획.txt"
pdftotext "$OUT_DIR/05_영산강.pdf" "$OUT_DIR/05_영산강섬진강제주권유역물관리종합계획.txt"

echo "OCR 완료"
