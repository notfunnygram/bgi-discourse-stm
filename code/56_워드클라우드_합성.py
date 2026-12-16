#!/usr/bin/env python3
"""56. 합친 그림 4-1(6개 도메인 워드클라우드)에서 갱신된 도메인 패널만 교체한다. 나머지 패널·제목은 원본 픽셀 그대로 둔다.
사용: python3 56_워드클라우드_합성.py <old_combined.png> <out.png> <x0> <x1> <y0> <y1> <new_top200.csv> <old_top200.csv> <old_fixed.csv>
  (x0..y1: 교체할 워드클라우드 영역의 픽셀 경계, 포함)
"""
import sys, importlib.util
import numpy as np
from PIL import Image

spec = importlib.util.spec_from_file_location("wc55", __file__.replace("56_워드클라우드_합성.py", "55_워드클라우드_재생성.py"))
wc55 = importlib.util.module_from_spec(spec); spec.loader.exec_module(wc55)

old, out = sys.argv[1], sys.argv[2]
x0, x1, y0, y1 = map(int, sys.argv[3:7])
new_csv, old_csv, fixed_csv = sys.argv[7:10]
im = Image.open(old).convert("RGB"); a = np.array(im)
w, h = x1 - x0 + 1, y1 - y0 + 1
wc, d = wc55.build(new_csv, old_csv, fixed_csv, max_words=120, width=w, height=h)
a[y0:y1 + 1, x0:x1 + 1] = wc.to_array()
Image.fromarray(a).save(out, dpi=(400, 400))
print("replaced", (x0, x1, y0, y1), "words", len(d))
