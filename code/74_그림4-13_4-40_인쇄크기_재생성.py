#!/usr/bin/env python3
"""74. 논문 그림 4-13~4-40(대표단어·연도 효과·출처 효과·상관 히트맵·네트워크) 인쇄 크기 재생성 (2026-11-28, 심사위원 의견 6).
원본 그림은 33cm 안팎 폭으로 그려 12.6cm로 축소되어 인쇄 글자가 3pt 수준이었다. 여기서는 논문에 실리는 실제 폭(인치)으로
그리고 글자를 6~8pt로 둔다. 그림 안 큰 제목은 캡션과 중복되므로 빼고 범례만 남긴다.
입력: 도메인별 figdata(prev.csv, grid.csv, year_effect.csv, source_effect.csv, corr.csv — 48/71번 산출)
사용: python3 74_….py <out_dir>
"""
import sys, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D

plt.rcParams.update({"font.family": "NanumSquare_ac", "axes.unicode_minus": False, "axes.linewidth": 0.5,
                     "xtick.major.width": 0.4, "ytick.major.width": 0.4, "xtick.major.size": 2, "ytick.major.size": 2})
COL = {"A": "#E69F00", "M": "#0072B2", "I": "#CC79A7", "O": "#B0B0B0"}
TXT = {"A": "#C07F00", "M": "#0072B2", "I": "#B0508A", "O": "#777777"}
LEG = {"A": "적응(A)", "M": "완화(M)", "I": "통합(I)", "O": "기타(O)"}
DPI = 400
B = "PROJECT_ROOT/STM_분석"
SRC = {"academic": B + "/결과_그림_최종/figdata/academic", "news": B + "/결과_그림_최종/figdata/news",
       "kr_policy": B + "/결과_국문정책_최종/figdata/kr_policy", "en_academic": B + "/결과_2026제외/figdata_번호유지/en_academic",
       "en_policy": B + "/결과_2026제외/figdata_번호유지/en_policy", "en_news": B + "/결과_그림_최종/figdata/en_news"}
W = 4.97          # 대표단어·연도·출처 그림 인쇄 폭(인치, 한글 문서 35,780 HWPUNIT)
WH, WN = 2.45, 3.47   # 히트맵(17,668)·네트워크(약 25,000) 인쇄 폭


def legend(fig, y, size=6.3):
    fig.legend(handles=[Patch(color=COL[c], label=LEG[c]) for c in "AMIO"], loc="lower center", bbox_to_anchor=(0.5, y),
               ncol=4, frameon=False, fontsize=size, handlelength=1.0, handleheight=0.7, columnspacing=1.2)


def spines(ax):
    for s in ["top", "right"]: ax.spines[s].set_visible(False)


def grid(K):
    rows = int(np.ceil(K / 4)); return rows, 4


def words(prev, g, out):
    K = len(prev); r, c = grid(K); cd = dict(zip(prev.topic, prev.code)); pv = dict(zip(prev.topic, prev.prev))
    H = 0.35 + r * 1.45
    fig, axs = plt.subplots(r, c, figsize=(W, H))
    for i, ax in enumerate(axs.ravel()):
        k = i + 1
        if k > K: ax.axis("off"); continue
        d = g[g.topic == k].sort_values("rank")
        ax.barh(np.arange(len(d))[::-1], d.beta, color=COL[cd[k]], height=0.75)
        ax.set_yticks(np.arange(len(d))[::-1]); ax.set_yticklabels(d.word, fontsize=5.8)
        ax.tick_params(axis="x", labelsize=4.3, pad=1); ax.tick_params(axis="y", length=0, pad=1.5)
        ax.xaxis.set_major_locator(plt.MaxNLocator(2)); spines(ax)
        ax.set_title(f"T{k} ({cd[k]}) {pv[k] * 100:.1f}%", fontsize=6.4, color=TXT[cd[k]], pad=2.5, fontweight="bold")
    legend(fig, 0.0)
    fig.tight_layout(rect=(0, 0.035 * 6 / H, 1, 1), h_pad=0.9, w_pad=0.6)
    fig.savefig(out, dpi=DPI); plt.close(fig); return W, H


def year(prev, ye, out):
    K = len(prev); r, c = grid(K); cd = dict(zip(prev.topic, prev.code)); H = 0.45 + r * 1.05
    fig, axs = plt.subplots(r, c, figsize=(W, H))
    for i, ax in enumerate(axs.ravel()):
        k = i + 1
        if k > K: ax.axis("off"); continue
        d = ye[ye.topic == k]; cc = cd[k]
        ax.fill_between(d.year, d.lo, d.hi, color=COL[cc], alpha=0.22, lw=0)
        ax.plot(d.year, d["mean"], color=COL[cc], lw=1.0)
        ax.axhline(0, color="#999999", lw=0.4, ls=":")
        ax.set_xlim(2000, 2025); ax.set_xticks([2000, 2010, 2020]); ax.tick_params(labelsize=5, pad=1)
        ax.yaxis.set_major_locator(plt.MaxNLocator(3)); spines(ax)
        ax.set_title(f"T{k} ({cc})", fontsize=6.5, color=TXT[cc], pad=2, fontweight="bold")
    fig.supylabel("예상 토픽 비중(95% CI)", fontsize=6.3, x=0.01); legend(fig, 0.0)
    fig.tight_layout(rect=(0.02, 0.05 * 5 / H, 1, 1), h_pad=0.8, w_pad=0.7)
    fig.savefig(out, dpi=DPI); plt.close(fig); return W, H


def source(prev, se, out):
    K = len(prev); r, c = grid(K); cd = dict(zip(prev.topic, prev.code)); n = se.source.nunique()
    H = 0.45 + r * (0.75 + 0.09 * n)
    fig, axs = plt.subplots(r, c, figsize=(W, H))
    for i, ax in enumerate(axs.ravel()):
        k = i + 1
        if k > K: ax.axis("off"); continue
        d = se[se.topic == k].reset_index(drop=True); cc = cd[k]; y = np.arange(len(d))[::-1]
        ax.errorbar(d["mean"], y, xerr=[d["mean"] - d.lo, d.hi - d["mean"]], fmt="o", color=COL[cc], ecolor=COL[cc], elinewidth=0.8, capsize=1.5, ms=2.5)
        ax.axvline(0, color="#999999", lw=0.4, ls=":")
        ax.set_yticks(y); ax.set_yticklabels(d.source.str.replace("국가급정책", "국가급"), fontsize=5.3); ax.set_ylim(-0.7, len(d) - 0.3)
        ax.tick_params(axis="x", labelsize=4.6, pad=1); ax.tick_params(axis="y", length=0, pad=1)
        ax.xaxis.set_major_locator(plt.MaxNLocator(3)); spines(ax)
        ax.set_title(f"T{k} ({cc})", fontsize=6.5, color=TXT[cc], pad=2, fontweight="bold")
    fig.supxlabel("예상 토픽 비중(95% CI)", fontsize=6.3, y=0.035 * 5 / H + 0.005); legend(fig, 0.0)
    fig.tight_layout(rect=(0, 0.07 * 5 / H, 1, 1), h_pad=0.8, w_pad=0.6)
    fig.savefig(out, dpi=DPI); plt.close(fig); return W, H


def heat(prev, corr, out):
    K = corr.shape[0]; M = np.full((K - 1, K - 1), np.nan)
    for i in range(1, K):
        for j in range(i): M[i - 1, j] = corr[i, j]
    vmax = np.nanmax(np.abs(M)); pos = int(np.nansum(M > 0.01))
    H = WH / 1.09
    fig, ax = plt.subplots(figsize=(WH, H))
    im = ax.imshow(M, cmap="RdBu_r", vmin=-vmax, vmax=vmax, aspect="equal")
    for i in range(K - 1):
        for j in range(i + 1):
            v = M[i, j]
            if K <= 10: ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=4.6, color="white" if abs(v) > 0.6 * vmax else "#222222")
            if v > 0.01: ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, ec="black", lw=0.9))
    fs = 5.6 if K <= 16 else 4.8
    ax.set_xticks(range(K - 1)); ax.set_xticklabels([f"T{t}" for t in range(1, K)], rotation=90, fontsize=fs)
    ax.set_yticks(range(K - 1)); ax.set_yticklabels([f"T{t}" for t in range(2, K + 1)], fontsize=fs)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0, pad=1)
    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.02); cb.ax.tick_params(labelsize=4.8, width=0.4, length=1.5); cb.outline.set_linewidth(0.4)
    ax.set_title(f"검은 테두리: 상관 > 0.01 ({pos}쌍)", fontsize=6, pad=3)
    fig.savefig(out, dpi=DPI, bbox_inches="tight", pad_inches=0.03); plt.close(fig); return WH, H


def net(prev, corr, out):
    import networkx as nx
    K = corr.shape[0]; cd = dict(zip(prev.topic, prev.code))
    G = nx.Graph(); G.add_nodes_from(range(1, K + 1))
    for i in range(K):
        for j in range(i):
            if corr[i, j] > 0.01: G.add_edge(i + 1, j + 1, w=corr[i, j])
    pp = nx.spring_layout(G, seed=42, k=1.1 / np.sqrt(K), iterations=300)
    xy = np.array([pp[n] for n in range(1, K + 1)], dtype=float); xy += np.random.default_rng(42).normal(0, 1e-3, xy.shape)
    for _ in range(2000):
        moved = False
        for a in range(K):
            for b in range(a):
                dmin = 0.17 if G.has_edge(a + 1, b + 1) else 0.26
                v = xy[a] - xy[b]; dist = float(np.hypot(*v))
                if dist < dmin:
                    u = v / max(dist, 1e-9); push = (dmin - dist) / 2; xy[a] += u * push; xy[b] -= u * push; moved = True
        if not moved: break
    H = WN / 1.063
    fig, ax = plt.subplots(figsize=(WN, H))
    for u, v, dd in G.edges(data=True):
        ax.plot([xy[u - 1][0], xy[v - 1][0]], [xy[u - 1][1], xy[v - 1][1]], color="#A8A8A8", lw=0.5 + 30 * dd["w"], zorder=1, solid_capstyle="round")
    for n in G.nodes:
        ax.scatter(*xy[n - 1], s=150, color=COL[cd[n]], zorder=2, ec="white", lw=0.4)
        ax.text(*xy[n - 1], f"T{n}", color="white" if cd[n] != "O" else "#222222", fontsize=5.8, ha="center", va="center", fontweight="bold", zorder=3)
    ax.set_axis_off(); ax.margins(0.09)
    ax.set_title(f"상관 > 0.01인 양의 상관쌍 {G.number_of_edges()}개를 선으로 연결", fontsize=6.3, pad=2)
    hs = [Line2D([0], [0], marker="o", color="w", markerfacecolor=COL[c], markersize=5, label=LEG[c]) for c in "AMIO"]
    fig.legend(handles=hs, loc="lower center", ncol=4, frameon=False, fontsize=6, handletextpad=0.2, columnspacing=1.0)
    fig.tight_layout(rect=(0, 0.06, 1, 1), pad=0.3)
    fig.savefig(out, dpi=DPI); plt.close(fig); return WN, H


if __name__ == "__main__":
    od = sys.argv[1]; os.makedirs(od, exist_ok=True); sizes = []
    for dom, p in SRC.items():
        prev = pd.read_csv(f"{p}/prev.csv").sort_values("topic"); g = pd.read_csv(f"{p}/grid.csv")
        ye = pd.read_csv(f"{p}/year_effect.csv"); corr = pd.read_csv(f"{p}/corr.csv").values
        sizes.append((dom, "words", *words(prev, g, f"{od}/{dom}_words.png")))
        sizes.append((dom, "year", *year(prev, ye, f"{od}/{dom}_year.png")))
        se = pd.read_csv(f"{p}/source_effect.csv")
        if len(se) and "source" in se: sizes.append((dom, "source", *source(prev, se, f"{od}/{dom}_source.png")))
        sizes.append((dom, "heat", *heat(prev, corr, f"{od}/{dom}_heat.png")))
        sizes.append((dom, "net", *net(prev, corr, f"{od}/{dom}_net.png")))
    pd.DataFrame(sizes, columns=["domain", "kind", "w_in", "h_in"]).to_csv(f"{od}/sizes.csv", index=False)
    print(pd.DataFrame(sizes, columns=["domain", "kind", "w_in", "h_in"]))
