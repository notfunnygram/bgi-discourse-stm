#!/bin/bash
# 24. 제4차 국가기후위기적응대책(07번 문서) OCR 재추출
# 배경: pdftotext/PyMuPDF 둘 다 본문 폰트의 ToUnicode 매핑이 깨져 있어 텍스트가 전부 깨진 글자로
# 나옴(원래 08~09월 세션에서 이 파일이 통합모델(v29~v32)·국문학술/언론 분리모델(v33)에 계속
# 이 상태로 투입되고 있었을 가능성 있음 — 이번에 국문정책 도메인 조립 중 처음 발견).
# 04번 스크립트(낙동강·영산강섬진강 OCR)와 동일하게 Tesseract 한국어팩으로 재추출.
set -e
BASE="PROJECT_ROOT"
PDF="$BASE/코퍼스_수집/정책_국내/07_제4차국가기후위기적응대책_전체본.pdf"
WORK="/tmp/np07_ocr_full"
OUT="$BASE/STM_분석/데이터/ocr_output/07_제4차국가기후위기적응대책_전체본.txt"

mkdir -p "$WORK"
echo "PDF -> 이미지 변환 중..."
pdftoppm -jpeg -r 200 "$PDF" "$WORK/page"

echo "OCR 실행 중..."
> "$OUT"
for img in "$WORK"/page-*.jpg; do
  tesseract "$img" stdout -l kor 2>/dev/null >> "$OUT"
  echo "" >> "$OUT"
done

echo "완료: $OUT ($(wc -c < "$OUT") bytes)"
