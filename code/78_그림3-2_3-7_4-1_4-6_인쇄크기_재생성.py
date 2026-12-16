#!/usr/bin/env python3
"""78. 그림 3-2~3-7(도메인별 searchK 진단)과 그림 4-1~4-6(TF-IDF 워드클라우드) 인쇄 크기 재생성 (2026-11-29).
논문 그림 자리 크기(약 10.2×8.2cm)로 그리고 글자를 6~7.5pt로 둔다. 그림 안 큰 제목은 캡션과 중복되어 생략.
searchK: 표 3-5의 후보 구간을 옅은 띠로, 채택 K를 원으로 표시. 영문 정책·언론은 확장 격자(K=8~32), 국문 정책은 최종 63건,
영문 학술은 15% 하위표본(K=10~30) 결과를 쓴다.
워드클라우드: 인쇄 시 가장 작은 글자가 약 6pt가 되도록 최소 글자 크기를 두고 상위 70개 어휘만 표시.
사용: python3 78_….py <out_dir>
"""
import sys, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from wordcloud import WordCloud

plt.rcParams.update({"font.family": "NanumSquare_ac", "axes.unicode_minus": False, "axes.linewidth": 0.5,
                     "xtick.major.width": 0.4, "ytick.major.width": 0.4, "xtick.major.size": 2, "ytick.major.size": 2})
B = "PROJECT_ROOT/STM_분석"
SK = {  # 도메인: (진단 csv, 채택 K, 후보 구간)
    "academic": (B + "/결과/academic_searchK_diag.csv", 15, (15, 20)),
    "news": (B + "/결과/news_searchK_diag.csv", 16, (12, 16)),
    "kr_policy": (B + "/결과_국문정책_최종/kr_policy_searchK_diag.csv", 8, (6, 10)),
    "en_academic": (B + "/결과_그림_최종/en_academic_searchK_subsample_diag.csv", 20, (15, 25)),
    "en_policy": (B + "/결과_K민감도/en_policy_searchK_확장.csv", 20, (20, 24)),
    "en_news": (B + "/결과_K민감도/en_news_searchK_확장.csv", 20, (16, 24))}
MET = [("heldout", "Held-out 우도(↑)"), ("residual", "잔차(↓)"), ("semcoh", "의미적 일관성(↑)"), ("exclus", "배타성(↑)")]
W, H = 10.2 / 2.54, 8.3 / 2.54
PICK = "#D55E00"


def searchk(dom, out):
    f, k0, (a, b) = SK[dom]; d = pd.read_csv(f).sort_values("K")
    fig, axs = plt.subplots(2, 2, figsize=(W, H))
    for ax, (m, lab) in zip(axs.ravel(), MET):
        ax.axvspan(a - 0.6, b + 0.6, color="#E6ECF2", lw=0, zorder=0)
        ax.plot(d.K, d[m], color="#333333", lw=0.9, marker="o", ms=2.6, zorder=2)
        r = d[d.K == k0]
        ax.scatter(r.K, r[m], s=42, facecolors="none", edgecolors=PICK, lw=1.0, zorder=3)
        ax.set_title(lab, fontsize=7.0, pad=2.5, fontweight="bold")
        ax.set_xticks(d.K); ax.tick_params(labelsize=5.6, pad=1)
        ax.yaxis.set_major_locator(plt.MaxNLocator(4))
        for s in ["top", "right"]: ax.spines[s].set_visible(False)
    for ax in axs[1]: ax.set_xlabel("토픽 수(K)", fontsize=6.3, labelpad=1.5)
    fig.text(0.5, 0.008, f"○ 채택 K={k0}   음영: 후보 구간 K={a}~{b}", ha="center", va="bottom", fontsize=6.0, color="#444444")
    fig.tight_layout(rect=(0, 0.05, 1, 1), h_pad=0.9, w_pad=1.0, pad=0.3)
    fig.savefig(out, dpi=400); plt.close(fig)


WC = {"academic": B + "/결과/s3_top200_current_kr_academic.csv", "news": B + "/결과/s3_top200_current_kr_news.csv",
      "kr_policy": B + "/결과_국문정책_최종/s3_top200_kr_policy_fmt.csv", "en_academic": B + "/결과_2026제외/s3_top200_current_en_academic.csv",
      "en_policy": B + "/결과_2026제외/s3_top200_current_en_policy.csv", "en_news": B + "/결과/s3_top200_current_en_news.csv"}
FONT = "FONT_DIR/NanumSquare_acR.ttf"
PAL = ["#2a9d8f", "#1b6ca8", "#34495e", "#e67e22", "#c0392b", "#2980b9", "#d35400", "#27ae60", "#8e44ad"]


def cloud(dom, out, n=70):
    d = pd.read_csv(WC[dom])
    if dom == "en_policy":   # 기관명·문서 서식어 제외(본문 4장 제1절 3, 기존 그림과 같은 31종)
        old = pd.read_csv(B + "/결과/s3_top200_current_en_policy.csv"); fx = pd.read_csv(B + "/결과/s4_top200_en_policy_fixed.csv")
        d = d[~d.term.isin((set(old.term) - set(fx.term)) | {"page", "pages"})]
    d = d[~d.term.str.match(r"^(\w+)_\1$")]          # 같은 단어가 반복된 bigram(예: 재난_재난) 제외
    d = d.head(n); t = d.tfidf.to_numpy(); w = (t - t.min()) / (t.max() - t.min()) + 0.08
    px_w, px_h = int(10.2 / 2.54 * 400), int(8.1 / 2.54 * 400)
    wc = WordCloud(font_path=FONT, width=px_w, height=px_h, background_color="white", max_words=n, prefer_horizontal=0.92,
                   relative_scaling=0.55, min_font_size=34, max_font_size=170, margin=4, random_state=42,
                   color_func=lambda *a, random_state=None, **k: PAL[random_state.randint(0, len(PAL) - 1)])
    wc.generate_from_frequencies(dict(zip(d.term.str.replace("_", " "), w)))
    wc.to_file(out)


if __name__ == "__main__":
    od = sys.argv[1]; os.makedirs(od, exist_ok=True)
    for dom in SK:
        searchk(dom, f"{od}/{dom}_searchK.png"); cloud(dom, f"{od}/{dom}_wordcloud.png")
    print("done")
