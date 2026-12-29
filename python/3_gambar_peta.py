"""Buat gambar dasar peta dari citra Sentinel-2 dan lapisan satelit. Jalankan: python python/3_gambar_peta.py <folder>"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
R = Path(__file__).resolve().parents[1]; S = Path(sys.argv[1])
for y in ("2018", "2026"):
    a = np.load(S / f"rgb_{y}.npy").astype(np.float32); o = np.empty(a.shape, np.uint8)
    for i in range(3): lo, hi = np.percentile(a[..., i][a[..., i] > 0], [1, 99]); o[..., i] = (np.clip((a[..., i] - lo) / (hi - lo), 0, 1) ** .8 * 255).astype(np.uint8)
    Image.fromarray(o).save(R / f"img/citra-{y}.jpg", quality=70, optimize=True, progressive=True)
d = np.load(S / "ls.npz"); ly, yop, tc = d["ly"], d["yop"].astype(int), d["tc"]; hil = ly >= 21; lama = (yop > 0) & (yop + 3 <= 2000 + ly.astype(int))
o = np.zeros((*ly.shape, 4), np.uint8); o[hil & lama] = (124, 199, 255, 225); o[hil & ~lama & (tc >= 30)] = (255, 122, 26, 240)
Image.fromarray(o).resize((ly.shape[1] * 2, ly.shape[0] * 2), 0).save(R / "img/hilang.png", optimize=True)
t = hil.sum() * .09; print("hilang sejak 2021", round(t), "ha; di sawit lama", round((hil & lama).sum() * .09), round((hil & lama).sum() / hil.sum(), 3), "bukaan", round((hil & ~lama & (tc >= 30)).sum() * .09))
