# -*- coding: utf-8 -*-
"""
83. 연관어 네트워크 — Louvain 군집 + 그림 (2026-12-15, 최종심사 심사위원 의견)
입력: 결과_TF_연관어/cooc_top200_<d>.csv (82번: 문장 단위 공출현 상위 200쌍, Jaccard)
방법: 상위 200쌍으로 무방향 그래프를 만들고 간선 가중치 = Jaccard 유사도(출현 빈도 차이를 보정한 연관성)로 Louvain 군집
      (networkx louvain_communities, resolution 1, seed 42). 노드 크기 = 그 어휘가 나온 문장 수, 간선 굵기 = 공출현 문장 수.
출력: 결과_TF_연관어/network_nodes_<d>.csv, network_군집요약.csv, 그림/그림4-x_연관어네트워크_<d>.png (인쇄 폭 12.6cm, 400dpi)
"""
import math, os
import networkx as nx
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

B = "PROJECT_ROOT/STM_분석/결과_TF_연관어"; FIG = f"{B}/그림"; os.makedirs(FIG, exist_ok=True)
from matplotlib import font_manager as fm
for f in ("NanumSquare_acR.ttf", "NanumSquare_acB.ttf"):
    p = os.path.expanduser("~/Library/Fonts/" + f)
    if os.path.exists(p): fm.fontManager.addfont(p)
plt.rcParams.update({"font.family": "NanumSquare_ac", "axes.unicode_minus": False})
DOMS = [("kr_academic", "국문 학술"), ("kr_news", "국문 언론"), ("kr_policy", "국문 정책"),
        ("en_academic", "영문 학술"), ("en_policy", "영문 정책"), ("en_news", "영문 언론")]
PAL = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#8C6D31", "#7F3C8D"]  # Okabe–Ito 계열 + 2색
OTHER = "#9A9A9A"
summ = []
for d, lab in DOMS:
    e = pd.read_csv(f"{B}/cooc_top200_{d}.csv")
    G = nx.Graph()
    n = {}
    for r in e.itertuples():
        G.add_edge(r.term1, r.term2, jaccard=r.jaccard, cooc=r.cooc); n[r.term1] = r.n1; n[r.term2] = r.n2
    comms = nx.community.louvain_communities(G, weight="jaccard", resolution=1, seed=42)
    comms = sorted(comms, key=lambda c: -sum(n[t] for t in c))
    cid = {t: i + 1 for i, c in enumerate(comms) for t in c}
    Q = nx.community.modularity(G, comms, weight="jaccard")
    wdeg = dict(G.degree(weight="jaccard"))
    nodes = pd.DataFrame({"term": list(G.nodes), "community": [cid[t] for t in G.nodes], "n_sent": [n[t] for t in G.nodes],
                          "degree": [G.degree(t) for t in G.nodes], "w_degree": [round(wdeg[t], 4) for t in G.nodes]})
    nodes = nodes.sort_values(["community", "n_sent"], ascending=[True, False]); nodes.to_csv(f"{B}/network_nodes_{d}.csv", index=False)
    for i, c in enumerate(comms, 1):
        sub = nodes[nodes.community == i]
        summ.append(dict(domain=d, label=lab, community=i, n_terms=len(sub), modularity=round(Q, 3),
                         top_terms=", ".join(sub.term.str.replace("_", " ").head(12))))
    # 그림: 3개 이상 노드가 이어진 연결 성분은 성분별 Kamada–Kawai 배치 후 크기 순으로 선반 배치,
    #       두 어휘만 이어진 고립 쌍은 그림 아래에 목록으로 적는다(노드가 화면 가장자리로 밀려 본체가 뭉치는 것을 막기 위함).
    comps = sorted([c for c in nx.connected_components(G)], key=len, reverse=True)
    big = [c for c in comps if len(c) >= 3]; pairs = [sorted(c, key=lambda t: -n[t]) for c in comps if len(c) < 3]
    for u, v, a in G.edges(data=True): a["dist"] = 1.0 - a["jaccard"] * 0.9
    boxes = []
    for c in big:
        H_ = G.subgraph(c); pp = nx.kamada_kawai_layout(H_, weight="dist") if len(c) > 3 else nx.spring_layout(H_, seed=42)
        if len(c) >= 20:   # 허브 주변이 뭉치지 않도록 가중치 없는 스프링으로 한 번 더 펼침
            pp = nx.spring_layout(H_, pos=pp, k=2.2 / math.sqrt(len(c)), weight=None, iterations=300, seed=42)
        xs = [v[0] for v in pp.values()]; ys = [v[1] for v in pp.values()]
        sz = len(c) ** 0.62; w0 = max(max(xs) - min(xs), max(ys) - min(ys)) or 1
        # 노드 간 최소 간격 보정(라벨 겹침 완화): 박스 크기 대비 dmin보다 가까운 쌍을 서로 밀어낸다
        P = {t: [ (v[0]-min(xs)) / w0 * sz, (v[1]-min(ys)) / w0 * sz ] for t, v in pp.items()}; dmin = 0.72; T = list(P)
        for _ in range(300):
            moved = False
            for i in range(len(T)):
                for j in range(i + 1, len(T)):
                    a_, b_ = P[T[i]], P[T[j]]; dx, dy = b_[0] - a_[0], b_[1] - a_[1]; dd = math.hypot(dx, dy) or 1e-6
                    if dd < dmin:
                        f = (dmin - dd) / 2 / dd; a_[0] -= dx * f; a_[1] -= dy * f * 1.6; b_[0] += dx * f; b_[1] += dy * f * 1.6; moved = True
            if not moved: break
        pp = {t: tuple(v) for t, v in P.items()}
        xs = [v[0] for v in pp.values()]; ys = [v[1] for v in pp.values()]
        sc = 1.0   # 간격 보정 후 크기를 그대로 둔다
        boxes.append({t: ((v[0] - min(xs)) * sc, (v[1] - min(ys)) * sc) for t, v in pp.items()})
    ROW = max(len(big[0]) ** 0.62 * 1.45, 7.0) if big else 7.0
    pos = {}; x0 = y0 = 0.0; rowh = 0.0; gap = 0.9
    for bx in boxes:
        w = max(v[0] for v in bx.values()); h = max(v[1] for v in bx.values())
        if x0 > 0 and x0 + w > ROW: x0 = 0.0; y0 -= rowh + gap; rowh = 0.0
        for t, v in bx.items(): pos[t] = (x0 + v[0], y0 - (h - v[1]))
        x0 += w + gap; rowh = max(rowh, h)
    xs = [v[0] for v in pos.values()]; ys = [v[1] for v in pos.values()]
    span_x = max(xs) - min(xs); span_y = max(ys) - min(ys)
    W = 12.6 / 2.54; H = min(max(W * (span_y + 1.2) / (span_x + 1.2), 6.5 / 2.54), (16.5 if d == "en_policy" else 13.5) / 2.54) + (0.55 / 2.54 if pairs else 0)
    fig, ax = plt.subplots(figsize=(W, H)); ax.set_axis_off()
    mx = max(n.values()); cmax = e.cooc.max()
    for u, v, a in G.edges(data=True):
        if u in pos and v in pos:
            ax.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]], color="#BDBDBD", lw=0.25 + 1.5 * a["cooc"] / cmax, zorder=1)
    for t in pos:
        c = PAL[cid[t] - 1] if cid[t] <= len(PAL) else OTHER
        s_ = 5 + 70 * math.sqrt(n[t] / mx)
        ax.scatter(*pos[t], s=s_, color=c, edgecolors="white", linewidths=0.35, zorder=2)
        ax.annotate(t.replace("_", " "), pos[t], xytext=(0, 1.2 + 0.55 * math.sqrt(s_)), textcoords="offset points", fontsize=4.8,
                    ha="center", va="bottom", color="#1a1a1a", zorder=3)
    ax.set_xlim(min(xs) - 0.6, max(xs) + 0.6); ax.set_ylim(min(ys) - 0.4, max(ys) + 0.7)
    k = len(comms)
    foot = f"{lab}: 노드 {G.number_of_nodes()}개, 간선 200개, Louvain 군집 {k}개(모듈성 {Q:.2f}). 색은 상위 8개 군집, 회색은 그 밖의 군집."
    if pairs:
        pl = ", ".join("–".join(x.replace("_", " ") for x in p_) for p_ in pairs)
        foot += f"\n고립된 두 어휘 쌍({len(pairs)}개, 그림에서 생략): " + pl
    fig.text(0.01, 0.005, foot, fontsize=5.2, color="#444444", ha="left", va="bottom", wrap=True)
    bottom = (0.62 if pairs else 0.34) / (H * 2.54) * (1 + 0.6 * (len(pairs) > 8))
    fig.subplots_adjust(0.005, bottom, 0.995, 0.995); fig.savefig(f"{FIG}/연관어네트워크_{d}.png", dpi=400); plt.close(fig)
    print(d, G.number_of_nodes(), "nodes", k, "communities Q", round(Q, 3))
pd.DataFrame(summ).to_csv(f"{B}/network_군집요약.csv", index=False, encoding="utf-8-sig")
