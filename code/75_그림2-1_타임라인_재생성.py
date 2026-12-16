#!/usr/bin/env python3
"""75. 그림 2-1(BGI 관련 국내외 타임라인 2000-2025) 인쇄 크기 재생성 (2026-11-28, 심사위원 의견 6).
원본(생성 코드 없음)과 같은 사건·시기를 논문 인쇄 폭(12.7cm)으로 다시 그리고 글자를 7~8pt로 둔다.
시기 경계는 본문(제1장 제1절 2)의 구분에 맞춤: 형성기 2000~2012, 확산기 2013~2019, 전환기 2020~2025.
사용: python3 75_….py <out.png>
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

plt.rcParams.update({"font.family": "NanumSquare_ac", "axes.unicode_minus": False})
W, H = 5.0, 2.75
PER = [(2000, 2012.5, "형성기", "2000~2012", "#DDE4EC", "#33415C"), (2012.5, 2019.5, "확산기", "2013~2019", "#9DB2C7", "#1F2D44"),
       (2019.5, 2025.5, "전환기", "2020~2025", "#5A7896", "white")]
# (연도, 라벨, 줄기 높이) — 위: 국외, 아래: 국내
INTL = [(2000, "EU 물기본지침(WFD)\n제정", 1.05), (2015, "파리협정\n(Paris Agreement)", 1.05), (2019.9, "EU 그린딜\n(Green Deal)", 1.75), (2021.8, "COP26\n글래스고", 1.05)]
DOM = [(2007, "LH 아산탕정\nLID 최초 도입", -1.05), (2013, "우수유출저감시설 의무화·\nLID 매뉴얼 발간", -1.8), (2016, "물순환\n선도도시 사업", -1.05),
       (2018, "물관리기본법\n제정", -1.8), (2021, "탄소중립기본법\n제정", -1.05)]
DOT = "#4F6A86"

fig, ax = plt.subplots(figsize=(W, H))
for a, b, name, yrs, fc, tc in PER:
    ax.add_patch(Rectangle((a, -0.27), b - a, 0.54, facecolor=fc, edgecolor="white", lw=1.2, zorder=2))
    ax.text((a + b) / 2, 0.05, name, ha="center", va="center", fontsize=8.2, fontweight="bold", color=tc, zorder=3)
    ax.text((a + b) / 2, -0.15, yrs, ha="center", va="center", fontsize=6.3, color=tc, zorder=3)
for y, lab, h in INTL:
    ax.plot([y, y], [0.27, h], color="#8A99AA", lw=0.6, zorder=1); ax.scatter([y], [h], s=10, color=DOT, zorder=3)
    ax.text(y, h + 0.1, lab, ha="center", va="bottom", fontsize=6.6, color="#222222", linespacing=1.15)
for y, lab, h in DOM:
    ax.plot([y, y], [-0.27, h], color="#8A99AA", lw=0.6, zorder=1); ax.scatter([y], [h], s=10, color=DOT, zorder=3)
    ax.text(y, h - 0.1, lab, ha="center", va="top", fontsize=6.6, color="#222222", linespacing=1.15)
for t in range(2000, 2026, 5):
    ax.plot([t, t], [-0.27, -0.33], color="#777777", lw=0.5)
ax.text(1997.6, 0.85, "국외", ha="center", va="center", fontsize=7.4, fontweight="bold", color="#33415C")
ax.text(1997.6, -1.2, "국내", ha="center", va="center", fontsize=7.4, fontweight="bold", color="#33415C")
ax.plot([1998.6, 1998.6], [0.4, 2.2], color="#C9D2DC", lw=0.6); ax.plot([1998.6, 1998.6], [-0.4, -2.55], color="#C9D2DC", lw=0.6)
for t in range(2000, 2026, 5):
    ax.text(t, -0.42, str(t), ha="center", va="top", fontsize=5.8, color="#666666")
ax.set_xlim(1996.6, 2026.4); ax.set_ylim(-2.75, 2.55); ax.axis("off")
fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
fig.savefig(sys.argv[1], dpi=400)
print("saved", sys.argv[1])
