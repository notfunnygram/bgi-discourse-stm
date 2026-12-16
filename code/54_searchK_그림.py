#!/usr/bin/env python3
"""54. searchK 진단 그림(논문 그림 3-2~3-7 형식) 재생성. 입력: *_searchK_diag.csv(K, exclus, semcoh, heldout, residual).
사용: python3 54_searchK_그림.py <diag.csv> <out.png> "<도메인 표기>" <채택 K>
  예) python3 54_searchK_그림.py 결과_2026제외/en_policy_searchK_diag.csv out.png "영문 정책(5개기관+IPCC)" 20
"""
import sys
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "NanumSquare_ac"
plt.rcParams["axes.unicode_minus"] = False
TITLE = "NanumSquare_ac ExtraBold"
RING = "#D55E00"


def main(csv, out, name, kpick):
    d = pd.read_csv(csv).sort_values("K")
    panels = [("heldout", "Held-Out Likelihood"), ("residual", "Residuals"), ("semcoh", "Semantic Coherence"), ("exclus", "Exclusivity")]
    fig, axs = plt.subplots(2, 2, figsize=(8.9, 7.2))
    for ax, (col, ttl) in zip(axs.ravel(), panels):
        ax.plot(d.K, d[col], color="#2b2b2b", lw=1.3, marker="o", ms=5, zorder=2)
        sel = d[d.K == kpick]
        ax.scatter(sel.K, sel[col], s=230, facecolors="none", edgecolors=RING, linewidths=2.4, zorder=3)
        ax.set_title(ttl, fontfamily=TITLE, fontsize=10.5, pad=8)
        ax.set_xlabel("Number of Topics (K)", fontsize=8.5); ax.set_ylabel(ttl, fontsize=8.5)
        ax.tick_params(labelsize=8)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    fig.suptitle(f"Diagnostic Values by Number of Topics — {name} searchK 진단", fontfamily=TITLE, fontsize=11.5, y=0.985)
    fig.tight_layout(rect=(0, 0, 1, 0.94), h_pad=2.4, w_pad=2.8)
    fig.savefig(out, dpi=400)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))
