"""Susun rencana kunjungan dan ringkasan untuk halaman, buku kerja, dan laporan. Jalankan sesudah 2_periksa.py."""
import csv, json, math
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[1]; h = list(csv.DictReader(open(R / "data/clean/petak.csv", encoding="utf-8")))
for x in h:
    for k in ("luas_peta", "luas_lapor", "ton", "dasar", "wajar", "lebih", "hilang_2021", "peremajaan", "bukaan_2021", "bukaan_2019"): x[k] = float(x[k])
    for k in ("alarm", "buka21", "buka19", "volume", "karcis"): x[k] = int(x[k])
G = {f["properties"]["id"]: f["geometry"]["coordinates"][0] for f in json.load(open(R / "data/clean/petak_rapi.geojson"))["features"]}; tgh = {i: np.mean(g[:-1], 0) for i, g in G.items()}
J = json.load(open(R / "data/raw/kunci_jawaban.json")); n = lambda f: sum(1 for x in h if f(x)); t = lambda f, k="ton": sum(x[k] for x in h if f(x)); cek = lambda x: x["putusan"].startswith("Cek"); sah = lambda x: x["kawasan"] == "APL" and x["surat_tanah"] != "Tidak ada"
# Kunjungan: tiap hari satu desa, paling banyak 6 petak berdekatan, mulai dari kiriman terbesar yang belum jelas
sisa = {x["id"]: x for x in h if cek(x)}; hari = []
while sisa:
    a = max(sisa.values(), key=lambda x: x["ton"]); d = sorted((x for x in sisa.values() if x["desa"] == a["desa"]), key=lambda x: np.hypot(*(tgh[x["id"]] - tgh[a["id"]])))[:6]
    hari.append({"desa": a["desa"], "petak": [x["id"] for x in d], "ton": sum(x["ton"] for x in d)}); [sisa.pop(x["id"]) for x in d]
hari.sort(key=lambda x: -x["ton"]); tot = sum(x["ton"] for x in hari); k = 0
for i, x in enumerate(hari, 1): k += x["ton"]; x.update(hari=i, kum=round(k / tot, 4), ton=round(x["ton"], 1))
desa = []
for d in sorted({x["desa"] for x in h}):
    a = [x for x in h if x["desa"] == d]; y = len(a); m = lambda f: sum(1 for x in a if f(x))
    desa.append(dict(desa=d, petani=y, stdb=m(lambda x: x["stdb"] == "Ada"), sppl=m(lambda x: x["sppl"] == "Ada"), surat=m(lambda x: x["surat_tanah"] != "Tidak ada"), lengkap=m(lambda x: x["stdb"] == x["sppl"] == "Ada" and x["surat_tanah"] != "Tidak ada"), luar_apl=m(lambda x: x["kawasan"] != "APL"), contoh=math.ceil(.8 * math.sqrt(y) * 2)))
peng = [dict(nama=p, petani=n(lambda x: x["pengepul"] == p), ton=round(t(lambda x: x["pengepul"] == p), 1), lebih=round(t(lambda x: x["pengepul"] == p, "lebih"), 1)) for p in sorted({x["pengepul"] for x in h})]
tit = J["titip_ton"]; vol = {x["id"] for x in h if x["volume"]}; S = t(lambda x: 1)
r = dict(petak=len(h), karcis=sum(x["karcis"] for x in h), ton=round(S), alarm=n(lambda x: x["alarm"]), alarm_ton=round(t(lambda x: x["alarm"])), bukan_bukaan=n(lambda x: x["alarm"] and not x["buka21"]), buka21=n(lambda x: x["buka21"]), buka19=n(lambda x: x["buka19"]), selisih_batas=n(lambda x: x["buka19"] and not x["buka21"]), alarm_boleh=n(lambda x: x["alarm"] and not cek(x)), cek_tanpa_alarm=n(lambda x: cek(x) and not x["alarm"]), cek=n(cek), cek_ton=round(t(cek)), lengkapi=n(lambda x: "lengkapi" in x["putusan"]), lengkapi_ton=round(t(lambda x: "lengkapi" in x["putusan"])), terima=n(lambda x: x["putusan"] == "Terima"), terima_ton=round(t(lambda x: x["putusan"] == "Terima")), sah=n(sah), sah_buka=n(lambda x: sah(x) and x["buka21"]), sah_bebas=n(lambda x: sah(x) and not x["buka21"]), tidak_buka=n(lambda x: not sah(x) and x["buka21"]), tidak_bebas=n(lambda x: not sah(x) and not x["buka21"]), volume=len(vol), lebih=round(t(lambda x: 1, "lebih")), lebih_pct=round(t(lambda x: 1, "lebih") / S, 4), tiga=round(sum(sorted((p["lebih"] for p in peng), reverse=True)[:3])),
    data=dict(Counter(x["status_data"] for x in h)), uji=dict(ditanam=len(J["salah"]), titip_petani=len(tit), titip_ton=round(sum(tit.values())), ketemu=len(set(tit) & vol), salah=len(vol - set(tit)), luput=len(set(tit) - vol)), alasan=dict(Counter(a for x in h for a in x["alasan"].split("; ") if a)), kurang=dict(Counter(a for x in h for a in x["kurang"].split("; ") if a)), hari=hari, desa=desa, pengepul=peng, hari_80=next(x["hari"] for x in hari if x["kum"] >= .8), lanskap=dict(hilang=16072, lama=11202, buka=4264))
json.dump(r, open(R / "data/clean/ringkas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
pt = [dict(i=x["id"], d=x["desa"], p=x["pengepul"][-1], h=round(x["luas_peta"], 2), l=x["luas_lapor"], w=x["kawasan"], s=x["surat_tanah"], b=x["stdb"], m=x["sppl"], u=x["umur"], hl=x["hilang_2021"], pr=x["peremajaan"], bk=x["bukaan_2021"], b9=x["bukaan_2019"], a=x["alarm"], b21=x["buka21"], b19=x["buka19"], k=x["karcis"], t=round(x["ton"], 1), j=round(x["wajar"], 1), v=x["volume"], q=x["status_data"], al=x["alasan"], kr=x["kurang"], z=0 if x["putusan"] == "Terima" else 2 if cek(x) else 1, g=[c for q in G[x["id"]] for c in q]) for x in h]
(R / "data.js").write_text("const R=" + json.dumps(r, ensure_ascii=False, separators=(",", ":")) + ";\nconst P=" + json.dumps(pt, ensure_ascii=False, separators=(",", ":")) + ";\nconst PUSAT=" + json.dumps(J["pusat"]) + ";\n", encoding="utf-8")
print(json.dumps({k: v for k, v in r.items() if k not in ("hari", "desa", "pengepul")}, ensure_ascii=False)); print([(x["desa"], len(x["petak"]), x["ton"], x["kum"]) for x in hari]); print(desa)
