#!/usr/bin/env python3
"""55. TF-IDF 워드클라우드(논문 그림 4-1e 영문 정책) 재생성. 입력: 52번 스크립트가 만든 s3_top200_current_<domain>.csv.
표시 전용 제외어(문서 구조·기관명 등, 기존 그림에서 빠진 24개)는 기존 s3_top200_current와 *_fixed 목록의 차집합으로 복원한 것이다.
사용: python3 55_워드클라우드_재생성.py <new_top200.csv> <old_top200.csv> <old_fixed.csv> <out.png> "<제목>" [max_words=120]
"""
import sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from wordcloud import WordCloud

FONT = "FONT_DIR/NanumSquare_acR.ttf"
PALETTE = ["#2a9d8f", "#1b6ca8", "#34495e", "#e67e22", "#c0392b", "#2980b9", "#d35400", "#27ae60", "#8e44ad"]


def color_func(word=None, font_size=None, position=None, orientation=None, font_path=None, random_state=None):
    return PALETTE[random_state.randint(0, len(PALETTE) - 1)]


def build(new_csv, old_csv, fixed_csv, max_words=120, width=3600, height=2640, seed=42):
    new = pd.read_csv(new_csv); old = pd.read_csv(old_csv); fx = pd.read_csv(fixed_csv)
    excl = set(old.term) - set(fx.term)
    d = new[~new.term.isin(excl)].head(max_words)
    t = d.tfidf.to_numpy(); w = (t - t.min()) / (t.max() - t.min()) + 0.04
    wc = WordCloud(font_path=FONT, width=width, height=height, background_color="white", max_words=max_words,
                   prefer_horizontal=0.88, relative_scaling=0.8, margin=6, color_func=color_func, random_state=seed)
    return wc.generate_from_frequencies(dict(zip(d.term, w))), d


if __name__ == "__main__":
    new_csv, old_csv, fixed_csv, out, title = sys.argv[1:6]
    mw = int(sys.argv[6]) if len(sys.argv) > 6 else 120
    wc, d = build(new_csv, old_csv, fixed_csv, mw)
    fig = plt.figure(figsize=(9.27, 7.4))
    ax = fig.add_axes([0.012, 0.012, 0.976, 0.89]); ax.imshow(wc.to_array(), interpolation="bilinear"); ax.axis("off")
    fig.text(0.5, 0.955, title, ha="center", va="center", fontfamily="NanumSquare_ac ExtraBold", fontsize=16)
    fig.savefig(out, dpi=400)
    print("words:", len(d))
