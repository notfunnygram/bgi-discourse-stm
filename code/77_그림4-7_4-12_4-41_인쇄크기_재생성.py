#!/usr/bin/env python3
"""77. 그림 4-7~4-12(도메인별 토픽 비중)와 그림 4-41(통합 토픽 MK 추세) 인쇄 크기 재생성 (2026-11-29).
논문 인쇄 폭 12.6cm(4.96in)로 그리고 높이는 현재 논문 그림 자리와 같게 둔다. 글자 6.5~7.5pt, 그림 안 큰 제목은 캡션과 중복되어 생략.
입력: 74번과 같은 figdata(prev.csv, yearly_mean.csv, mk.csv)
사용: python3 77_….py <out_dir>
"""
import sys, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

plt.rcParams.update({"font.family": "NanumSquare_ac", "axes.unicode_minus": False, "axes.linewidth": 0.5,
                     "xtick.major.width": 0.4, "ytick.major.width": 0.4, "xtick.major.size": 2, "ytick.major.size": 2})
COL = {"A": "#E69F00", "M": "#0072B2", "I": "#CC79A7", "O": "#B0B0B0"}
LEG = {"A": "적응(A)", "M": "완화(M)", "I": "통합(I)", "O": "기타(O)"}
B = "PROJECT_ROOT/STM_분석"
SRC = {"academic": B + "/결과_그림_최종/figdata/academic", "news": B + "/결과_그림_최종/figdata/news",
       "kr_policy": B + "/결과_국문정책_최종/figdata/kr_policy", "en_academic": B + "/결과_2026제외/figdata_번호유지/en_academic",
       "en_policy": B + "/결과_2026제외/figdata_번호유지/en_policy", "en_news": B + "/결과_그림_최종/figdata/en_news"}
W = 4.96
HCM = {"academic": 9.6, "news": 10.1, "kr_policy": 5.9, "en_academic": 12.2, "en_policy": 12.2, "en_news": 12.2}   # 현재 논문 그림 높이(cm)


def prevalence(prev, H, out):
    d = prev.sort_values("prev", ascending=False).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(W, H))
    y = np.arange(len(d))[::-1]
    ax.barh(y, d["prev"] * 100, color=[COL[c] for c in d["code"]], height=0.66)
    ax.set_yticks(y); ax.set_yticklabels([f"T{t}: {a}, {b}, {c}" for t, a, b, c in zip(d.topic, d.w1, d.w2, d.w3)], fontsize=6.7)
    for yi, v in zip(y, d["prev"] * 100):
        ax.text(v + 0.12, yi, f"{v:.1f}%", va="center", fontsize=6.0, color="#333333")
    top = d["prev"].max() * 100 * 1.15
    ax.set_xlim(0, top); ax.xaxis.grid(True, ls=":", color="#cccccc", lw=0.5); ax.set_axisbelow(True)
    for s in ["top", "right", "left"]: ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=2); ax.tick_params(axis="x", labelsize=6.0, pad=1.5)
    ax.set_xlabel("예상 토픽 비중(%)", fontsize=6.6, labelpad=2)
    codes = [c for c in "AMIO" if c in set(d.code)]
    ax.legend(handles=[Patch(color=COL[c], label=LEG[c]) for c in codes], loc="lower right", ncol=len(codes), frameon=False,
              fontsize=6.4, handlelength=1.0, handleheight=0.7, columnspacing=1.0)
    fig.tight_layout(pad=0.3)
    fig.savefig(out, dpi=400); plt.close(fig)


PANELS = [("국문 정책", "kr_policy", 1, "Hot(탐색적)"), ("영문 학술", "en_academic", 19, "Hot(경계 토픽)"), ("영문 학술", "en_academic", 20, "Hot(경계 토픽)"),
          ("영문 정책", "en_policy", 6, "Hot"), ("영문 정책", "en_policy", 8, "Hot"), ("영문 언론", "en_news", 9, "Hot")]
MKDIR = {"kr_policy": SRC["kr_policy"], "en_academic": SRC["en_academic"], "en_policy": SRC["en_policy"], "en_news": B + "/결과_2026제외/figdata_번호유지/en_news"}
RED = "#A0111A"


def mk(out, H=8.6 / 2.54):
    fig, axs = plt.subplots(2, 3, figsize=(W, H))
    for ax, (lab, dom, k, judge) in zip(axs.ravel(), PANELS):
        ym = pd.read_csv(f"{MKDIR[dom]}/yearly_mean.csv"); ym = ym[ym.topic == k]
        m = pd.read_csv(f"{MKDIR[dom]}/mk.csv"); m = m[m.topic == k].iloc[0]
        x = ym.year.to_numpy(float); yv = ym["mean"].to_numpy(float) * 100; slope = m.sen_pp
        b0 = np.median(yv) - slope * np.median(x)
        ax.scatter(x, yv, s=5, color=RED, zorder=3, lw=0)
        xx = np.array([x.min(), x.max()]); ax.plot(xx, b0 + slope * xx, color=RED, lw=0.9, zorder=2)
        p = "<0.001" if m.p < 0.001 else f"={m.p:.3f}"
        ax.set_title(f"{lab} T{k} · {judge}", fontsize=6.6, color=RED, pad=9.5, fontweight="bold")
        ax.text(0.5, 1.035, f"tau={m.tau:.3f}, p{p}, Sen={m.sen_pp:+.3f}%p/년", transform=ax.transAxes, ha="center", va="bottom", fontsize=5.5, color="#333333")
        ax.set_xlim(1999, 2026); ax.set_xticks([2000, 2010, 2020]); ax.tick_params(labelsize=5.4, pad=1)
        ax.yaxis.set_major_locator(plt.MaxNLocator(4)); ax.set_ylim(min(0, yv.min()), yv.max() * 1.08)
        for s in ["top", "right"]: ax.spines[s].set_visible(False)
    fig.subplots_adjust(left=0.085, right=0.99, top=0.9, bottom=0.1, hspace=0.62, wspace=0.28)
    fig.text(0.012, 0.5, "연도별 평균 토픽 비중(%)", rotation=90, ha="center", va="center", fontsize=6.4)
    fig.text(0.54, 0.012, "연도", ha="center", va="bottom", fontsize=6.4)
    fig.savefig(out, dpi=400); plt.close(fig)


if __name__ == "__main__":
    od = sys.argv[1]; os.makedirs(od, exist_ok=True)
    for dom, p in SRC.items():
        prevalence(pd.read_csv(f"{p}/prev.csv"), HCM[dom] / 2.54, f"{od}/{dom}_prevalence.png")
    mk(f"{od}/fig4-41_MK.png")
    print("done")
