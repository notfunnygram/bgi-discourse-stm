#!/usr/bin/env python3
"""72. 국문 정책 최종 모델(63건, K=8) 그림 재생성 — 49번 함수를 K=8 격자(2×4)로 재사용 (2026-11-25).
사용: python3 72_국문정책_그림_재생성.py <figdata_dir> <out_dir>"""
import sys, importlib.util
import matplotlib.pyplot as plt
spec = importlib.util.spec_from_file_location("f49", "PROJECT_ROOT/STM_분석/코드/49_그림_재생성.py")
f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
RATIO = {10.74: 2.638, 12.98: 2.732, 12.9: 2.714}   # 논문 원본 그림 자리(BinData)의 가로/세로 비율에 맞춤
f.grid_axes = lambda fs, rows=2, cols=4, **kw: plt.subplots(2, 4, figsize=(fs[0], fs[0] / RATIO.get(fs[0], 2.5)), **kw)
import inspect
src = inspect.getsource(f.fig_prev).replace("figsize=(10, 9.7)", "figsize=(10, 10 / 2.146)")
exec(src, f.__dict__)
f.NAMES["kr_policy"] = dict(prev="국문 정책(국가급+KEI+KRIHS, K=8) 토픽 비중", short="국문 정책", eff="국문 정책(국가급+KEI+KRIHS)", corr="국문 정책(K=8)")
import pandas as pd, os
fd, od = sys.argv[1], sys.argv[2]; os.makedirs(od, exist_ok=True); p = os.path.join(fd, "kr_policy"); nm = f.NAMES["kr_policy"]
prev = pd.read_csv(f"{p}/prev.csv"); grid = pd.read_csv(f"{p}/grid.csv"); ye = pd.read_csv(f"{p}/year_effect.csv")
se = pd.read_csv(f"{p}/source_effect.csv"); corr = pd.read_csv(f"{p}/corr.csv").values
f.fig_prev(prev, nm, f"{od}/kr_policy_prevalence.png"); f.fig_words(prev, grid, nm, f"{od}/kr_policy_words.png")
f.fig_year(prev, ye, nm, f"{od}/kr_policy_year_effect.png"); f.fig_source(prev, se, nm, f"{od}/kr_policy_source_effect.png")
print("pairs", f.fig_heat(prev, corr, nm, f"{od}/kr_policy_corr_heatmap.png"), f.fig_net(prev, corr, nm, f"{od}/kr_policy_corr_network.png"))
