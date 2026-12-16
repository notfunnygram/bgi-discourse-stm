#!/usr/bin/env python3
"""51. 논문 그림 4-36 (H2 검증 대상 통합(I) 토픽 6개의 연도별 원자료 및 Mann-Kendall 추세) 재생성.

원본은 R 기본 그래픽(진한 빨강 #A0111A, 굵은 테두리 상자, 점 = 연도별 평균 θ, 직선 = Sen 추세선).
입력: 패널별 yearly_mean.csv(topic, year, mean), mk.csv(topic, n, tau, S, p, sen_pp).
사용: python3 51_MK그림_재생성.py <out_png> <label>:<dir>:<topic> ...   (패널 순서대로)
  예) python3 51_MK그림_재생성.py out.png 국문정책:figdata/kr_policy:1 영문학술:figdata/en_academic:19 ...
"""
import sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

RED = "#A0111A"
plt.rcParams["font.family"] = "Apple SD Gothic Neo"
plt.rcParams["axes.unicode_minus"] = False


def sen_line(x, y, slope):
    """Theil-Sen 직선: 중앙값 점 (median(x), median(y))을 지나는 Sen 기울기 직선 (원본 그림과 대조해 확인)."""
    return np.median(y) - slope * np.median(x)


def panel(ax, label, d, mk, k):
    x = d["year"].to_numpy(float); y = d["mean"].to_numpy(float)
    slope = mk["sen_pp"] / 100.0
    b0 = sen_line(x, y, slope)
    pad_x = 0.04 * (x.max() - x.min()); pad_y = 0.04 * (y.max() - y.min())
    ax.set_xlim(x.min() - pad_x, x.max() + pad_x); ax.set_ylim(y.min() - pad_y, y.max() + pad_y)
    xs = np.array([x.min() - pad_x, x.max() + pad_x])
    ax.plot(xs, b0 + slope * xs, color=RED, lw=2.0, zorder=2)
    ax.scatter(x, y, s=16, color=RED, zorder=3)
    ptxt = "p<0.001" if mk["p"] < 0.001 else f"p={mk['p']:.3f}"
    ax.text(0.06, 0.95, f"tau={mk['tau']:.3f}, {ptxt}\nSen’s slope={mk['sen_pp']:.4f}%p/yr",
            transform=ax.transAxes, ha="left", va="top", fontsize=8.2, linespacing=1.25)
    ax.set_title(f"{label} T{k} (Hot)", color=RED, fontsize=9.5, pad=8)
    ax.set_xticks(range(2005 if x.min() > 2002 else 2000, 2026, 5))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
    ax.tick_params(labelsize=9, length=3.5, width=0.9)
    for t in ax.get_yticklabels():
        t.set_rotation(90); t.set_va("center")
    for sp in ax.spines.values():
        sp.set_color(RED); sp.set_linewidth(2.4)
    ax.set_xlabel("연도", fontsize=9, labelpad=10)
    ax.set_ylabel("Expected Topic Proportion", fontsize=8.5, labelpad=6)


def main(out, specs):
    fig, axs = plt.subplots(2, 3, figsize=(11, 7.5))
    for ax, sp in zip(axs.ravel(), specs):
        label, dr, k = sp.split(":"); k = int(k)
        ym = pd.read_csv(f"{dr}/yearly_mean.csv"); mk = pd.read_csv(f"{dr}/mk.csv")
        ym = ym[ym.topic == k]; mk = mk[mk.topic == k].iloc[0]
        panel(ax, label, ym, mk, k)
    fig.suptitle("H2(시간적 수렴) 검증 대상 통합(I) 토픽 6개 — 연도별 원자료 및 Mann-Kendall 추세", fontsize=14, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.965), h_pad=2.2, w_pad=1.8)
    fig.savefig(out, dpi=200)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
