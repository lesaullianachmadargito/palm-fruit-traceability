"""Periksa petak: mutu data (DuckDB Spatial), satelit, volume timbangan, lalu putuskan. Jalankan: python python/2_periksa.py <ls.npz>"""
import csv, json, math, sys
from pathlib import Path
import duckdb, numpy as np
from shapely.geometry import Point, Polygon, shape
from shapely import contains_xy
R = Path(__file__).resolve().parents[1]; RAW = R / "data/raw"; OUT = R / "data/clean"; OUT.mkdir(exist_ok=True)
d = np.load(sys.argv[1]); tc, ly, air, yop = (d[k].astype(int) for k in ("tc", "ly", "water", "yop")); H, W = ly.shape
q = duckdb.connect(); q.execute("INSTALL spatial; LOAD spatial;")
q.execute(f"CREATE TABLE petani AS SELECT * FROM read_csv('{(RAW / 'petani.csv').as_posix()}'); CREATE TABLE karcis AS SELECT * FROM read_csv('{(RAW / 'karcis_timbang.csv').as_posix()}'); CREATE TABLE petak(id VARCHAR, geom GEOMETRY);")
gj = {f["properties"]["id"]: f["geometry"] for f in json.load(open(RAW / "petak.geojson"))["features"]}
q.executemany("INSERT INTO petak VALUES (?, ST_GeomFromGeoJSON(?))", [(k, json.dumps(v)) for k, v in gj.items()])
q.execute((R / "sql/periksa.sql").read_text(encoding="utf-8"))
status = dict(q.execute("SELECT id, status_data FROM data_petak").fetchall()); kirim = {a: (b, c, e) for a, b, c, e in q.execute("SELECT id, karcis, ton, bulan FROM kirim").fetchall()}
pasang = q.execute("SELECT id_a, id_b, pengepul_a, pengepul_b, irisan_ha, iou FROM pasangan ORDER BY id_a").fetchall()
PX = .09; AMBANG = 2  # alarm mulai 2 piksel = 0,18 ha
def hasil(u): return 0.0 if u < 3 else float(np.interp(u, [3, 5, 8, 12, 18, 25, 32], [4, 10, 16, 18, 17, 13, 9]))
LONGGAR = 1.35  # batas wajar = hasil menurut umur x 1,35
def bentuk(g, ha, st):
    if g["type"] == "Point": return Point(g["coordinates"]).buffer(math.sqrt(ha * 1e4 / math.pi))
    c = g["coordinates"][0]
    if st == "Koordinat tertukar": c = [(y, x - 40000) for x, y in c]
    p = Polygon(c); return p if p.is_valid else p.convex_hull
def piksel(p):
    x0, y0, x1, y1 = p.bounds; r = np.arange(max(0, int(H - y1 / 30) - 1), min(H, int(H - y0 / 30) + 2)); c = np.arange(max(0, int(x0 / 30) - 1), min(W, int(x1 / 30) + 2)); rr, cc = np.meshgrid(r, c, indexing="ij")
    m = contains_xy(p, (cc + .5) * 30, (H - rr - .5) * 30)
    return (rr[m], cc[m]) if m.any() else (np.array([int(H - p.centroid.y / 30)]), np.array([int(p.centroid.x / 30)]))
hsl, geo = [], []
for a in csv.DictReader(open(RAW / "petani.csv", encoding="utf-8")):
    i = a["id"]; st = status[i]; lapor = float(a["luas_lapor_ha"]); p = bentuk(gj[i], lapor, st); ha = p.area / 1e4; r, c = piksel(p); L, T, C = ly[r, c], yop[r, c], tc[r, c]; f = ha / len(r)
    sawit_lama = (T > 0) & (T + 3 <= 2000 + L); hilang19, hilang21 = (L >= 19) & (L <= 20), L >= 21
    baru21, baru19 = hilang21 & ~sawit_lama & (C >= 30), hilang19 & ~sawit_lama & (C >= 30); ulang = hilang21 & sawit_lama
    tanam = np.where(L >= 19, np.where((T > 0) & (T >= 2000 + L), T, np.where((T > 0) | (L < 24), 2001 + L, 0)), T); umur = np.where(tanam > 0, 2026 - tanam, -1)
    dasar = round(sum(hasil(u) for u in umur) / len(r) * ha, 2); wajar = dasar * LONGGAR; k, ton, bl = kirim.get(i, (0, 0.0, 0)); lebih = max(0.0, ton - wajar)
    alarm = hilang21.sum() >= AMBANG; buka21 = baru21.sum() >= AMBANG; buka19 = (baru19 | baru21).sum() >= AMBANG; vol = ton > 1 and lebih > max(4, .15 * ton)
    alasan = []
    if buka21: alasan.append("Bukaan baru sesudah 2020")
    if vol: alasan.append("Kiriman melebihi kemampuan kebun")
    if st in ("Petak ganda", "Tumpang tindih"): alasan.append(st)
    if a["kawasan"] != "APL": alasan.append("Di kawasan hutan")
    surat = [n for n, v in (("STD-B", a["stdb"]), ("SPPL", a["sppl"])) if v == "Belum"] + (["Bukti hak tanah"] if a["surat_tanah"] == "Tidak ada" else [])
    data = st if st not in ("Baik", "Petak ganda", "Tumpang tindih") else ""
    putus = "Cek ke lapangan" if alasan else "Terima, lengkapi data" if data or surat else "Terima"
    hsl.append(dict(id=i, desa=a["desa"], pengepul=a["pengepul"], status_data=st, luas_lapor=lapor, luas_peta=round(ha, 2), kawasan=a["kawasan"], surat_tanah=a["surat_tanah"], stdb=a["stdb"], sppl=a["sppl"], piksel=len(r), px_2019_2020=int(hilang19.sum()), px_2021=int(hilang21.sum()), px_lama=int(ulang.sum()), px_buka21=int(baru21.sum()), px_buka19=int((baru19 | baru21).sum()), hilang_2019_2020=round(hilang19.sum() * f, 2), hilang_2021=round(hilang21.sum() * f, 2), peremajaan=round(ulang.sum() * f, 2), bukaan_2021=round(baru21.sum() * f, 2), bukaan_2019=round((baru19 | baru21).sum() * f, 2), umur=round(float(umur[umur >= 0].mean()), 1) if (umur >= 0).any() else "", alarm=int(alarm), buka21=int(buka21), buka19=int(buka19), karcis=k, ton=round(ton, 3), dasar=dasar, wajar=round(wajar, 2), lebih=round(lebih, 2) if vol else 0, volume=int(vol), alasan="; ".join(alasan), kurang="; ".join(([data] if data else []) + surat), putusan=putus))
    geo.append({"type": "Feature", "properties": {"id": i}, "geometry": {"type": "Polygon", "coordinates": [[(round(x), round(y)) for x, y in p.exterior.coords]]}})
with open(OUT / "petak.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, hsl[0].keys()); w.writeheader(); w.writerows(hsl)
json.dump({"type": "FeatureCollection", "features": geo}, open(OUT / "petak_rapi.geojson", "w"))
J = json.load(open(RAW / "kunci_jawaban.json")); T = sum(h["ton"] for h in hsl); S = lambda f, k=None: sum((h[k] if k else 1) for h in hsl if f(h))
print("petak", len(hsl), "ton", round(T))
from collections import Counter
print(Counter(h["status_data"] for h in hsl)); print(Counter(h["putusan"] for h in hsl), {p: round(S(lambda h: h["putusan"] == p, "ton")) for p in ("Terima", "Terima, lengkapi data", "Cek ke lapangan")})
peta = {"titik saja": "Titik saja", "luas lapor": "Luas tidak cocok", "poligon silang": "Garis batas bersilang", "koordinat tertukar": "Koordinat tertukar", "petak ganda": "Petak ganda", "tumpang tindih": "Tumpang tindih"}
ben = sum(status[i] == peta[s] for i, s in J["salah"].items()); print("kesalahan ditanam", len(J["salah"]), "ditemukan tepat", ben, "salah tuduh", [i for i, s in status.items() if s != "Baik" and i not in J["salah"]], "luput", [(i, s, status[i]) for i, s in J["salah"].items() if status[i] != peta[s]])
print("alarm", S(lambda h: h["alarm"]), "ton", round(S(lambda h: h["alarm"], "ton")), "| buka21", S(lambda h: h["buka21"]), round(S(lambda h: h["buka21"], "ton")), "| buka19", S(lambda h: h["buka19"]), "| alarm bukan bukaan", S(lambda h: h["alarm"] and not h["buka21"]))
print("sah hukum(APL+surat) x buka21", {(l, b): S(lambda h: ((h["kawasan"] == "APL" and h["surat_tanah"] != "Tidak ada") == l) and h["buka21"] == b) for l in (True, False) for b in (0, 1)})
tit = J["titip_ton"]; vol = {h["id"]: h["lebih"] for h in hsl if h["volume"]}; print("titipan petani", len(tit), round(sum(tit.values())), "terdeteksi", len(set(tit) & set(vol)), "ton terduga", round(sum(vol.values())), "salah tuduh", {i: v for i, v in vol.items() if i not in tit}, "luput", {i: v for i, v in tit.items() if i not in vol})
for p in sorted({h["pengepul"] for h in hsl}): print(p, S(lambda h: h["pengepul"] == p), round(S(lambda h: h["pengepul"] == p, "ton")), "lebih", round(S(lambda h: h["pengepul"] == p, "lebih")))
