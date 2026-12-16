#!/usr/bin/env python3
"""49. 영문 정책·영문 학술 도메인 논문 그림 재생성 (48번 스크립트가 뽑은 CSV 입력).

사용: python3 49_그림_재생성.py <figdata_dir> <out_dir> [domain ...]
기존 논문 그림(결과/그래프/최종 그래프들)의 스타일(Okabe-Ito A/M/I/O 색, 점선 격자, NanumSquare_ac)을 따른다.
출력 파일명: <domain>_<종류>.png  (그림 번호는 논문 본문 순서에 맞춰 사용자가 매핑)
"""
import sys, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D

plt.rcParams["font.family"] = "NanumSquare_ac"
plt.rcParams["axes.unicode_minus"] = False
TITLE_FONT = "NanumSquare_ac ExtraBold"
COL = {"A": "#E69F00", "M": "#0072B2", "I": "#CC79A7", "O": "#B0B0B0"}
TXT = {"A": "#E69F00", "M": "#0072B2", "I": "#CC79A7", "O": "#AAAAAA"}
LEG = {"A": "적응(A)", "M": "완화(M)", "I": "통합(I)", "O": "기타(O)"}
DPI = 400

NAMES = {
    "en_policy": dict(prev="영문 정책(5개기관+IPCC, K=20) 토픽 비중", short="영문 정책", eff="영문 정책(5개기관+IPCC)", corr="영문 정책(K=20)"),
    "en_academic": dict(prev="영문 학술(Scopus+OpenAlex, K=20) 토픽 비중", short="영문 학술", eff="영문 학술(Scopus+OpenAlex)", corr="영문 학술(K=20)"),
}


def spines(ax, left=True):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    if not left:
        ax.spines["left"].set_visible(False)


def legend_row(fig, y=0.02):
    hs = [Patch(color=COL[c], label=LEG[c]) for c in "AMIO"]
    fig.legend(handles=hs, loc="lower center", ncol=4, frameon=False, fontsize=11, bbox_to_anchor=(0.5, y))


def fig_prev(d, nm, out):
    d = d.sort_values("prev", ascending=False).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(10, 9.7))
    y = np.arange(len(d))[::-1]
    ax.barh(y, d["prev"], color=[COL[c] for c in d["code"]], height=0.62)
    ax.set_yticks(y)
    ax.set_yticklabels([f"Topic {t}: {a}, {b}, {c}" for t, a, b, c in zip(d.topic, d.w1, d.w2, d.w3)], fontsize=9)
    for yi, v in zip(y, d["prev"]):
        ax.text(v + 0.0012, yi, f"{v * 100:.1f}%", va="center", fontsize=7.5, color="#333333")
    top = d["prev"].max() * 1.18          # 기존 그림: 최댓값의 약 1.18배까지 축을 연장, 눈금은 0.02 간격
    ax.set_xlim(0, top)
    ax.set_xticks(np.arange(0, top, 0.02))
    ax.xaxis.grid(True, ls=":", color="#cccccc", lw=0.6)
    ax.set_axisbelow(True)
    spines(ax, left=False)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Expected Topic Proportion", fontsize=10)
    ax.set_title(nm["prev"], fontfamily=TITLE_FONT, fontsize=12.5, pad=16)
    ax.legend(handles=[Patch(color=COL[c], label=LEG[c]) for c in "AMIO"], loc="lower right", ncol=4, frameon=False, fontsize=9.5)
    fig.tight_layout()
    fig.savefig(out, dpi=DPI)
    plt.close(fig)


def grid_axes(fig_size, rows=5, cols=4, **kw):
    return plt.subplots(rows, cols, figsize=fig_size, **kw)


def code_of(prev):
    return dict(zip(prev.topic, prev.code))


def fig_words(prev, grid, nm, out):
    cd = code_of(prev); pv = dict(zip(prev.topic, prev.prev))
    fig, axs = grid_axes((10.74, 10.1))
    for k, ax in zip(range(1, 21), axs.ravel()):
        g = grid[grid.topic == k].sort_values("rank")
        ax.barh(np.arange(8)[::-1], g.beta, color=COL[cd[k]], height=0.72)
        ax.set_yticks(np.arange(8)[::-1]); ax.set_yticklabels(g.word, fontsize=7)
        ax.tick_params(axis="x", labelsize=5.5); ax.tick_params(axis="y", length=0)
        spines(ax)
        ax.set_title(f"Topic {k} ({cd[k]})  {pv[k] * 100:.1f}%", fontsize=7.2, color=TXT[cd[k]], pad=6)
    fig.suptitle(f"{nm['short']} 토픽별 대표단어(확률순)  (막대=단어-토픽 확률 β)", fontfamily=TITLE_FONT, fontsize=11.5, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.97), h_pad=1.6, w_pad=2.2)
    fig.savefig(out, dpi=DPI); plt.close(fig)


def fig_year(prev, ye, nm, out):
    cd = code_of(prev)
    fig, axs = grid_axes((12.98, 11.6))
    for k, ax in zip(range(1, 21), axs.ravel()):
        d = ye[ye.topic == k]; c = cd[k]
        ax.fill_between(d.year, d.lo, d.hi, color=COL[c], alpha=0.2, lw=0)
        ax.plot(d.year, d["mean"], color=COL[c], lw=1.6)
        ax.axhline(0, color="#999999", lw=0.6, ls=":")
        ax.set_xlim(2000, 2025); ax.set_xticks([2000, 2005, 2010, 2015, 2020, 2025])
        ax.tick_params(labelsize=6); spines(ax)
        ax.set_title(f"Topic {k} ({c})", fontsize=8.5, color=TXT[c], pad=6)
    fig.supylabel("예상 토픽 비중 효과(estimateEffect, 95% CI)", fontsize=8.5, x=0.005)
    fig.supxlabel("연도", fontsize=8.5, y=0.005)
    fig.suptitle(f"{nm['eff']} 토픽별 연도 효과(estimateEffect)", fontfamily=TITLE_FONT, fontsize=12.5, y=0.995)
    fig.tight_layout(rect=(0.012, 0.012, 1, 0.97), h_pad=2.0, w_pad=2.4)
    fig.savefig(out, dpi=DPI); plt.close(fig)


def fig_source(prev, se, nm, out):
    cd = code_of(prev)
    fig, axs = grid_axes((12.9, 11.6))
    for k, ax in zip(range(1, 21), axs.ravel()):
        d = se[se.topic == k].reset_index(drop=True); c = cd[k]; n = len(d)
        y = np.arange(n)[::-1]
        ax.errorbar(d["mean"], y, xerr=[d["mean"] - d.lo, d.hi - d["mean"]], fmt="o", color=COL[c], ecolor=COL[c],
                    elinewidth=1.4, capsize=3, ms=5)
        ax.axvline(0, color="#999999", lw=0.6, ls=":")
        ax.set_yticks(y); ax.set_yticklabels(d.source, fontsize=6.5); ax.set_ylim(-1, n)
        ax.tick_params(axis="x", labelsize=6); spines(ax)
        ax.set_title(f"Topic {k} ({c})", fontsize=8.5, color=TXT[c], pad=6)
    fig.supxlabel("예상 토픽 비중 효과(estimateEffect, 95% CI)", fontsize=8.5, y=0.005)
    fig.suptitle(f"{nm['eff']} 토픽별 출처 효과(estimateEffect)", fontfamily=TITLE_FONT, fontsize=12.5, y=0.995)
    fig.tight_layout(rect=(0, 0.015, 1, 0.97), h_pad=2.0, w_pad=2.4)
    fig.savefig(out, dpi=DPI); plt.close(fig)


def fig_heat(prev, corr, nm, out):
    K = corr.shape[0]
    pos = int(sum(corr[i, j] > 0.01 for i in range(K) for j in range(i)))
    M = np.full((K - 1, K - 1), np.nan)
    for i in range(1, K):
        for j in range(i):
            M[i - 1, j] = corr[i, j]
    vmax = np.nanmax(np.abs(M))
    fig, ax = plt.subplots(figsize=(8.3, 7.6))
    im = ax.imshow(M, cmap="RdBu_r", vmin=-vmax, vmax=vmax, aspect="equal")
    for i in range(K - 1):
        for j in range(i + 1):
            v = M[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=6, color="white" if abs(v) > 0.09 else "#222222")
            if v > 0.01:
                ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, ec="black", lw=1.6))
    ax.set_xticks(range(K - 1)); ax.set_xticklabels([f"T{t}" for t in range(1, K)], rotation=90, fontsize=8)
    ax.set_yticks(range(K - 1)); ax.set_yticklabels([f"T{t}" for t in range(2, K + 1)], fontsize=8)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.03)
    cb.set_label("상관계수", fontsize=9); cb.ax.tick_params(labelsize=8)
    fig.suptitle(f"{nm['corr']} 토픽 간 상관관계 히트맵\n하삼각 행렬, 모든 상관계수 표시 (검은 테두리 = 상관계수 > 0.01, 양의 상관쌍 {pos}개)",
                 fontfamily=TITLE_FONT, fontsize=11, x=0.02, ha="left", y=0.985)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out, dpi=DPI); plt.close(fig)
    return pos


def fig_net(prev, corr, nm, out):
    import networkx as nx
    K = corr.shape[0]; cd = code_of(prev)
    G = nx.Graph(); G.add_nodes_from(range(1, K + 1))
    for i in range(K):
        for j in range(i):
            if corr[i, j] > 0.01:
                G.add_edge(i + 1, j + 1, w=corr[i, j])
    # 스프링 배치는 연결된 노드를 한 점으로 뭉치게 하므로, 배치 뒤 노드 간 최소 거리를 확보하는 겹침 제거 단계를 둔다(결정적).
    pp = nx.spring_layout(G, seed=42, k=1.1 / np.sqrt(K), iterations=300)
    xy = np.array([pp[n] for n in range(1, K + 1)], dtype=float)
    rng = np.random.default_rng(42)
    xy += rng.normal(0, 1e-3, xy.shape)
    for _ in range(2000):
        moved = False
        for a_ in range(K):
            for b_ in range(a_):
                dmin = 0.15 if G.has_edge(a_ + 1, b_ + 1) else 0.24
                v = xy[a_] - xy[b_]; dist = float(np.hypot(*v))
                if dist < dmin:
                    u = v / max(dist, 1e-9); push = (dmin - dist) / 2
                    xy[a_] += u * push; xy[b_] -= u * push; moved = True
        if not moved:
            break
    pos = {n: xy[n - 1] for n in range(1, K + 1)}
    fig, ax = plt.subplots(figsize=(7.9, 7.4))
    for u, v, dd in G.edges(data=True):
        ax.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]], color="#B0B0B0", lw=0.8 + 60 * dd["w"], zorder=1, solid_capstyle="round")
    for n in G.nodes:
        ax.scatter(*pos[n], s=520, color=COL[cd[n]], zorder=2, ec="none")
        ax.text(*pos[n], f"T{n}", color="white", fontsize=7.5, ha="center", va="center", fontweight="bold", zorder=3)
    ax.set_axis_off(); ax.margins(0.08)
    ax.set_title(f"{nm['corr']} 토픽 간 상관관계\n상관계수 > 0.01 양의 상관쌍 {G.number_of_edges()}개를 선으로 연결", fontfamily=TITLE_FONT, fontsize=11, pad=10)
    hs = [Line2D([0], [0], marker="o", color="w", markerfacecolor=COL[c], markersize=8, label=LEG[c]) for c in "AMIO"]
    fig.legend(handles=hs, loc="lower center", ncol=4, frameon=False, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(out, dpi=DPI); plt.close(fig)
    return G.number_of_edges()


if __name__ == "__main__":
    fd, od = sys.argv[1], sys.argv[2]
    doms = sys.argv[3:] or ["en_policy", "en_academic"]
    os.makedirs(od, exist_ok=True)
    for dom in doms:
        nm = NAMES[dom]; p = os.path.join(fd, dom)
        prev = pd.read_csv(f"{p}/prev.csv"); grid = pd.read_csv(f"{p}/grid.csv")
        ye = pd.read_csv(f"{p}/year_effect.csv"); se = pd.read_csv(f"{p}/source_effect.csv")
        corr = pd.read_csv(f"{p}/corr.csv").values
        fig_prev(prev, nm, f"{od}/{dom}_prevalence.png")
        fig_words(prev, grid, nm, f"{od}/{dom}_words.png")
        fig_year(prev, ye, nm, f"{od}/{dom}_year_effect.png")
        fig_source(prev, se, nm, f"{od}/{dom}_source_effect.png")
        n1 = fig_heat(prev, corr, nm, f"{od}/{dom}_corr_heatmap.png")
        n2 = fig_net(prev, corr, nm, f"{od}/{dom}_corr_network.png")
        print(dom, "figures done; positive pairs:", n1, n2)
