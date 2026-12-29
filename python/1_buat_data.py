"""Buat petani, petak, dan karcis timbang fiktif di atas lapisan satelit asli.

Jalankan: python python/1_buat_data.py <ls.npz>
Lapisan satelit: tutupan pohon 2000 dan tahun hilang (Hansen 1.13), tahun tanam sawit (Descals 2024), air (JRC).
Petak diletakkan acak di mosaik kebun kecil. Petak dibuat supaya semua kasus muncul, jadi persentasenya bukan gambaran petani sungguhan.
Koordinat ditulis dalam meter dari sudut kiri bawah lanskap, bukan lokasi asli.
"""
import csv, json, math, random, sys
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from shapely.geometry import Polygon, Point
from shapely import affinity, STRtree

R = Path(__file__).resolve().parents[1]; rng = np.random.default_rng(3107); random.seed(3107)
d = np.load(sys.argv[1]); tc, ly, air, yop = (d[k].astype(int) for k in ("tc", "ly", "water", "yop")); H, W = ly.shape
sawit = yop > 0
# Mosaik kebun kecil: tanpa blok besar. Blok besar = sisa sesudah pembukaan morfologi 21 x 21 piksel (630 m)
blok = ndi.binary_dilation(ndi.binary_opening(ndi.binary_closing(sawit, np.ones((3, 3))), np.ones((21, 21))), np.ones((3, 3)))
tepi = ndi.binary_dilation(blok, np.ones((25, 25))) & blok & ~ndi.binary_erosion(blok, np.ones((25, 25)))
sah = (air < 20) & ~ndi.binary_dilation(air >= 50, np.ones((5, 5)))
DESA = {"TM": "Tanjung Merbau", "SG": "Sungai Gelam", "RP": "Rantau Pinang", "BK": "Batu Kelapa", "LM": "Lubuk Meranti"}
jauh = 85
def xy(r, c): return c * 30.0, (H - r) * 30.0
# Pusat desa: mosaik sawit kecil dan bukaan baru, saling berjauhan
nilai = ndi.uniform_filter(((sawit & ~blok) | ((ly >= 19) & ~blok)).astype(float), 61); nilai[~sah] = 0; nilai[:70] = nilai[-70:] = 0; nilai[:, :70] = nilai[:, -70:] = 0
pusat = []
while len(pusat) < 5:
    r, c = np.unravel_index(nilai.argmax(), nilai.shape); pusat.append((int(r), int(c))); rr, cc = np.ogrid[:H, :W]; nilai[(rr - r) ** 2 + (cc - c) ** 2 < 170 ** 2] = 0
pusat.sort(key=lambda p: p[1])
PENGEPUL = [f"Pengepul {x}" for x in "ABCDEFGH"]
KELAS = {"sawit": (sawit & (yop <= 2020) & (ly < 19) & ~blok, .60), "remaja": (sawit & (yop <= 2016) & (ly >= 21) & (~blok | tepi), .20), "buka": ((~sawit) & (tc >= 50) & (ly >= 21) & ~blok, .10), "buka1920": ((~sawit | (yop >= 2019)) & (tc >= 40) & (ly >= 19) & (ly <= 20) & ~blok, .06), "hutan": ((~sawit) & (tc >= 60) & (ly == 0) & ~blok, .04)}
CALON = {k: m & sah & (ndi.uniform_filter(m.astype(np.float32), 5) > .55) for k, (m, _) in KELAS.items()}
N = 240; petak = []; pohon = []
def bentuk(x, y, ha):
    n = random.choice((4, 4, 4, 5, 6)); a = np.sort(rng.uniform(0, .35, n) + np.arange(n) * 2 * math.pi / n); p = Polygon([(math.cos(t) * rng.uniform(.82, 1.15), math.sin(t) * rng.uniform(.82, 1.15)) for t in a])
    p = affinity.scale(p, 1, rng.uniform(.6, .95)); s = math.sqrt(ha * 1e4 / p.area); return affinity.translate(affinity.rotate(affinity.scale(p, s, s), rng.uniform(0, 90)), x, y)
kuota = {k: round(v * N) for k, (_, v) in KELAS.items()}; kuota["sawit"] += N - sum(kuota.values()); urut = [k for k, n in kuota.items() for _ in range(n)]; random.shuffle(urut)
for i, k in enumerate(urut):
    ds = list(DESA)[i % 5]; r0, c0 = pusat[i % 5]; ok = False
    for lebar in (jauh, 120, 170, 260):
        ra, ca = max(0, r0 - lebar), max(0, c0 - lebar); r, c = np.nonzero(CALON[k][ra:r0 + lebar, ca:c0 + lebar]); r, c = r + ra, c + ca
        for _ in range(60):
            if not len(r): break
            j = rng.integers(len(r)); x, y = xy(r[j] + .5, c[j] + .5); p = bentuk(x, y, float(np.clip(rng.lognormal(.62, .42), .6, 5.6)))
            if p.is_valid and not any(p.buffer(8).intersects(q) for q in pohon): ok = True; break
        if ok: break
    assert ok, k
    pohon.append(p); petak.append({"id": f"P{i + 1:03d}", "desa": ds, "rancangan": k, "geom": p, "ha": p.area / 1e4})
# Nilai satelit yang dipakai untuk membuat panen sebenarnya
def piksel(p):
    x0, y0, x1, y1 = p.bounds; h = []
    for c in range(int(x0 // 30), int(x1 // 30) + 1):
        for r in range(int(H - y1 // 30) - 1, int(H - y0 // 30) + 1):
            if 0 <= r < H and 0 <= c < W and p.contains(Point(*xy(r + .5, c + .5))): h.append((r, c))
    return h or [(int(H - p.centroid.y / 30), int(p.centroid.x / 30))]
def hasil(u):  # ton TBS per ha per tahun, kebun rakyat
    return 0 if u < 3 else float(np.interp(u, [3, 5, 8, 12, 18, 25, 32], [4, 10, 16, 18, 17, 13, 9]))
for q in petak:
    t = 0
    for r, c in piksel(q["geom"]):
        th = yop[r, c]
        if ly[r, c] >= 19 and (th == 0 or th < 2000 + ly[r, c]): th = 2000 + ly[r, c] + 1 if th or ly[r, c] < 24 else 0
        t += hasil(2026 - th) if th else 0
    q["panen"] = t / len(piksel(q["geom"])) * q["ha"] * rng.normal(1, .13)
# Atribut petani dan surat
for i, q in enumerate(petak):
    k = q["rancangan"]; q["pengepul"] = PENGEPUL[int(rng.choice(8, p=[.2, .17, .15, .13, .11, .1, .08, .06]))] if i % 5 else PENGEPUL[(i // 5) % 8]
    q["kawasan"] = "Hutan produksi" if rng.random() < {"buka": .38, "buka1920": .25, "hutan": .5}.get(k, .06) else "APL"
    q["surat"] = str(rng.choice(["SHM", "SKT desa", "Tidak ada"], p=[.05, .35, .6] if q["kawasan"] != "APL" else [.42, .46, .12])); q["stdb"] = "Ada" if rng.random() < (.05 if q["kawasan"] != "APL" else .46 if q["surat"] != "Tidak ada" else .1) else "Belum"; q["sppl"] = "Ada" if rng.random() < (.62 if q["stdb"] == "Ada" else .14) else "Belum"
    q["jenis"] = "Poligon"; q["lapor"] = round(q["ha"] * rng.normal(1, .04), 2); q["tanam"] = ""; q["salah"] = ""
# Kesalahan data yang sengaja ditanam, disimpan terpisah untuk menguji pemeriksaan
bebas = [q for q in petak if q["rancangan"] == "sawit"]; random.shuffle(bebas); amb = lambda n: [bebas.pop() for _ in range(n)]
for q in amb(22): q["jenis"] = "Titik"; q["salah"] = "titik saja"
for q in amb(9): q["lapor"] = round(q["ha"] * rng.uniform(1.45, 2.1), 2); q["salah"] = "luas lapor"
for q in amb(5): q["salah"] = "poligon silang"
for q in amb(4): q["salah"] = "koordinat tertukar"
dup = amb(6); tump = amb(7)
baris = [q for q in petak]
for q in dup:
    n = dict(q); n["id"] = f"P{len(baris) + 1:03d}"; n["geom"] = affinity.translate(q["geom"], *rng.uniform(-6, 6, 2)); n["pengepul"] = random.choice([p for p in PENGEPUL if p != q["pengepul"]]); n["panen"] = q["panen"] * .55; q["panen"] *= .5; q["salah"] = n["salah"] = "petak ganda"; n["lapor"] = round(q["lapor"] * rng.uniform(.96, 1.04), 2); baris.append(n)
for q in tump:
    b = q["geom"].bounds; n = dict(q); n["id"] = f"P{len(baris) + 1:03d}"; w = b[2] - b[0]; g = affinity.translate(q["geom"], w * rng.uniform(.45, .7), rng.uniform(-10, 10)); n["geom"] = affinity.rotate(g, 12); n["ha"] = n["geom"].area / 1e4; n["lapor"] = round(n["ha"], 2); n["panen"] = q["panen"] * .9; n["salah"] = "tumpang tindih"; q["salah"] = "tumpang tindih"; baris.append(n)
# Buah titipan: karcis atas nama petani terdaftar, buahnya dari luar daftar
TITIP = {"Pengepul B": .42, "Pengepul E": .58, "Pengepul G": .3}
for q in baris: q["titip"] = 0.0
for p, f in TITIP.items():
    ang = [q for q in baris if q["pengepul"] == p]; tot = sum(q["panen"] for q in ang) * f; pil = random.sample(ang, max(3, round(len(ang) * .28))); w = rng.dirichlet(np.ones(len(pil)) * 3)
    for q, b in zip(pil, w): q["titip"] += tot * b
BUL = np.array([.075, .07, .075, .078, .08, .082, .085, .092, .098, .098, .088, .079]); BUL /= BUL.sum(); karcis = []
for q in baris:
    for b in range(12):
        for asal, tt in (("kebun", q["panen"]), ("titipan", q["titip"])):
            t = tt * BUL[b] * rng.normal(1, .1)
            if t < .05: continue
            n = max(1, round(t / rng.uniform(1.6, 3.4))) if asal == "titipan" else random.choice((2, 2, 3)) if t > .6 else 1
            for x in rng.dirichlet(np.ones(n) * 12) * t: karcis.append((f"2026-{b + 1:02d}-{int(rng.integers(1, 29)):02d}", q["pengepul"], q["id"], round(float(x) * 1000), asal))
karcis.sort(); 
def geom(q):
    p = [(round(x, 1), round(y, 1)) for x, y in q["geom"].exterior.coords]
    if q["jenis"] == "Titik": return {"type": "Point", "coordinates": [round(v, 1) for v in q["geom"].centroid.coords[0]]}
    if q["salah"] == "poligon silang": p[1], p[2] = p[2], p[1]; p[-1] = p[0]
    if q["salah"] == "koordinat tertukar": p = [(y + 40000, x) for x, y in p]
    return {"type": "Polygon", "coordinates": [p]}
json.dump({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"id": q["id"]}, "geometry": geom(q)} for q in baris]}, open(R / "data/raw/petak.geojson", "w"))
with open(R / "data/raw/petani.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow("id desa pengepul jenis_lokasi luas_lapor_ha kawasan surat_tanah stdb sppl".split()); [w.writerow([q["id"], DESA[q["desa"]], q["pengepul"], q["jenis"], q["lapor"], q["kawasan"], q["surat"], q["stdb"], q["sppl"]]) for q in baris]
with open(R / "data/raw/karcis_timbang.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow("no tanggal pengepul id kg".split()); [w.writerow([f"T{i:05d}", *k[:4]]) for i, k in enumerate(karcis, 1)]
json.dump({"salah": {q["id"]: q["salah"] for q in baris if q["salah"]}, "titip_ton": {q["id"]: round(q["titip"], 1) for q in baris if q["titip"]}, "rancangan": {q["id"]: q["rancangan"] for q in baris}, "pusat": {k: [round(v) for v in xy(*p)] for k, p in zip(DESA, pusat)}}, open(R / "data/raw/kunci_jawaban.json", "w"), indent=0)
print(len(baris), "petak", len(karcis), "karcis", round(sum(k[3] for k in karcis) / 1000), "ton", "titipan", round(sum(k[3] for k in karcis if k[4] == "titipan") / 1000), pusat)
