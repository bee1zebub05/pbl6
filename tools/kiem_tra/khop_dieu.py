# -*- coding: utf-8 -*-
"""Đo tỷ lệ nội dung Điều trong JSON v4 khớp nguyên văn với text_final.

    python tools/kiem_tra/khop_dieu.py

Tỷ lệ = số ký tự nằm trong các dòng tìm thấy y hệt trong text_final / tổng số ký tự, sau khi bỏ
dấu câu, khoảng trắng, mốc trang và không phân biệt hoa thường. Đo riêng hai nhóm: mục có tiêu đề
"Điều N" tương ứng trong text_final (chương trình cắt) và mục không có (phụ lục, kế hoạch...).
"""
import collections
import glob
import json
import re
from pathlib import Path

GOC = Path(__file__).resolve().parents[2] / "data" / "clean"
ma = lambda f: Path(f).name[:4]
gon = lambda s: re.sub(r"[\W_]+", "", re.sub(r"-{3,}\s*\[Trang[^\]]*\]\s*-{3,}", " ", s)).lower()
TXT = {ma(f): open(f, encoding="utf8").read() for f in glob.glob(f"{GOC}/text_final/**/*.txt", recursive=True)}
nhom = {True: [0, 0, 0], False: [0, 0, 0]}  # số mục, số ký tự, số ký tự khớp

for f in glob.glob(f"{GOC}/json/v4/**/*.json", recursive=True):
    j = json.load(open(f, encoding="utf8"))
    goc, t = TXT[ma(f)], gon(TXT[ma(f)])
    co = collections.Counter(re.findall(r"^\W*Điều\s+(\d+[a-zđ]?)\b", goc, re.M | re.I))
    da_dung = collections.Counter()
    phan = [j.get("articles") or []] + [c.get("articles") or [] for c in j.get("normativeContents") or []]
    for a in (a for p in phan for a in p):
        m = re.search(r"\d+[a-zđ]?", str(a.get("number") or ""))
        so = m and m.group()
        g = nhom[bool(so) and da_dung[so] < co[so]]
        da_dung[so] += 1
        dong = [gon(l) for l in (a.get("text") or "").split("\n") if gon(l)]
        g[0] += 1
        g[1] += sum(map(len, dong))
        g[2] += sum(len(l) for l in dong if l in t)

for co_dieu, (n, tong, khop) in nhom.items():
    print("Có tiêu đề Điều trong text_final" if co_dieu else "Không có tiêu đề Điều",
          f": {n} mục, {khop}/{tong} ký tự khớp = {khop / tong:.1%}")
