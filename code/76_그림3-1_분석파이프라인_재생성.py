#!/usr/bin/env python3
"""76. 그림 3-1(본 연구의 7단계 분석 파이프라인) 재생성 (2026-11-29).
최종본(v7) 기준으로 내용을 갱신: 코퍼스 건수(85,197건), S3는 사후 확인, STM 다음 견고성 점검(LDA 포함), 검정 방법 갱신.
논문 인쇄 폭(12.6cm)으로 그려 본문 글자 7.3pt, 단계 제목 8.6pt.
사용: python3 76_….py <out.png>
"""
import sys, textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams.update({"font.family": "NanumSquare_ac"})
STEPS = [
 ("Step 0", "설계", "키워드 선정과 검색식 구성",
  ["S1 법규범(17개 시드 개념) · S2 국제 기준어휘(8종) → 최종 54개 키워드",
   "검색식: Cluster A(BGI·인접 개념 17개) AND Cluster B(기능어 37개)",
   "S3 코퍼스 TF-IDF는 구축 후 사후 확인(채택 규칙에는 미포함)"]),
 ("Step 1", "수집", "코퍼스 구축(6개 도메인, 85,197건)",
  ["국문: 학술(RISS·KCI) 1,536 · 언론(BIGKinds 12개사) 537 · 정책(국가계획·KEI·KRIHS) 63",
   "영문: 학술(Scopus·OpenAlex) 79,801 · 정책(6개 기관) 958 · 언론(ProQuest) 2,302",
   "중복 제거 · term-density 스크리닝 · 2026년 문헌 제외 · 국문 정책 관련성 재점검"]),
 ("Step 2", "전처리", "국문·영문 개별 전처리",
  ["국문: Kiwi 형태소 분석(명사) · BGI 복합어 사용자 사전 34개 · 불용어 제거",
   "영문: quanteda 토큰화·소문자화 · 복합어 33개 결합 · 불용어·3자 미만 제거",
   "도메인별 문서–특성 행렬(최소 출현 문서 수, 최대 50% 기준) · 문서당 텍스트 상한"]),
 ("Step 3", "탐색", "탐색적 텍스트 분석",
  ["단어빈도(상위 100개) · TF-IDF(1~2-gram, 최소 5개 문서, 최대 50%)",
   "연관어 네트워크(문장 단위 공출현, Louvain 군집)"]),
 ("Step 4", "모델링·검정", "도메인별 STM, A/M/I/O 코딩, 가설 검정",
  ["STM: K=15/16/8/20/20/20, prevalence ~ source + s(year) 또는 ~ s(year)",
   "코딩: 확률순·FREX 대표어 1차 근거, 대표문헌(findThoughts) 보조 근거",
   "H1 A-M 부트스트랩 CI · H2 Mann-Kendall(Hamed–Rao·BH) + estimateEffect",
   "H3 대응 쌍 부트스트랩·순열검정, 국가기관 대 국제기구 · 문서 수준 통합 지표"]),
 ("Step 5", "견고성 점검", "결론의 견고성 점검",
  ["경계 토픽 대안 코딩(S0~S3, 하나씩 바꾸기) · 토픽 수 K±5 재적합",
   "핵심 BGI 용어 하위 코퍼스 · 영문 언론 주요 전국지 하위집단",
   "LDA 비교(Gibbs, α=50/K, δ=0.1, 2,000회) · 문서별 토픽 비중 Spearman 상관"]),
 ("Step 6", "해석", "담론구조 해석과 시사점",
  ["견고한 결론과 조건부 결론 구분",
   "적응·완화 담론구조 해석 → 정책적 시사점 · 연구의 한계"]),
]
W = 4.96                       # 인치(12.6cm)
LH = 0.155                     # 본문 한 줄 높이(인치)
heights = [0.30 + LH * len(b) + 0.10 for *_, b in STEPS]
GAP = 0.17
H = sum(heights) + GAP * (len(STEPS) - 1) + 0.04
fig = plt.figure(figsize=(W, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
DARK, MID, BOX, EDGE, TXT = "#3D4F63", "#5A7896", "#F2F5F8", "#C5D0DB", "#222222"
y = H - 0.02
for (step, stage, title, body), h in zip(STEPS, heights):
    top = y; bot = y - h
    ax.add_patch(FancyBboxPatch((0.02, bot), 0.58, h, boxstyle="round,pad=0,rounding_size=0.06", fc=DARK, ec="none"))
    ax.text(0.31, bot + h / 2 + 0.07, step, ha="center", va="center", color="white", fontsize=8.2, fontweight="bold")
    ax.text(0.31, bot + h / 2 - 0.09, stage, ha="center", va="center", color="#DCE5EE", fontsize=6.6)
    ax.add_patch(FancyBboxPatch((0.68, bot), W - 0.70, h, boxstyle="round,pad=0,rounding_size=0.06", fc=BOX, ec=EDGE, lw=0.6))
    ax.text(0.80, top - 0.17, title, ha="left", va="center", color=DARK, fontsize=8.6, fontweight="bold")
    for i, line in enumerate(body):
        ax.text(0.86, top - 0.36 - LH * i, "· " + line, ha="left", va="center", color=TXT, fontsize=7.0)
    y = bot - GAP
    if step != "Step 6":
        ax.add_patch(FancyArrowPatch((W / 2 + 0.35, bot - 0.015), (W / 2 + 0.35, bot - GAP + 0.015), arrowstyle="-|>", mutation_scale=8, color=MID, lw=1.1))
fig.savefig(sys.argv[1], dpi=400)
print("saved", sys.argv[1], f"{W:.2f}x{H:.2f}in")
