"""Susun buku kerja. Putusan, volume, dan ringkasan berupa rumus, jadi mengubah lembar Batas menghitung ulang semuanya."""
import csv, json, datetime as dt
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.formatting.rule import FormulaRule, DataBarRule
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
R = Path(__file__).resolve().parents[1]; rd = lambda p: list(csv.DictReader(open(R / p, encoding="utf-8")))
h, kc, rg = rd("data/clean/petak.csv"), rd("data/raw/karcis_timbang.csv"), json.load(open(R / "data/clean/ringkas.json", encoding="utf-8"))
KEP, ISI, GRS = "1C2A63", "FFF3BF", Side(style="thin", color="D5D9E8"); isi = lambda c: PatternFill("solid", fgColor=c)
wb = Workbook(); wb.remove(wb.active)
def lembar(n, j, k, lebar):
    w = wb.create_sheet(n); w.sheet_view.showGridLines = False; w["A1"] = j; w["A1"].font = Font(size=15, bold=True, color=KEP); w["A2"] = k; w["A2"].font = Font(size=10)
    for i, x in enumerate(lebar, 1): w.column_dimensions[L(i)].width = x
    w.page_setup.orientation = "landscape"; w.page_setup.paperSize = 9; w.page_setup.fitToWidth = 1; w.page_setup.fitToHeight = 0; w.sheet_properties.pageSetUpPr.fitToPage = True; w.print_title_rows = "4:4"; return w
def kepala(w, r, n, t=34, c0=1):
    for i, x in enumerate(n, c0): c = w.cell(r, i, x); c.font = Font(bold=True, color="FFFFFF"); c.fill = isi(KEP); c.alignment = Alignment(wrap_text=True, vertical="center")
    w.row_dimensions[r].height = t
def baris(w, r, v, f={}, wrap=False, tebal=False, c0=1):
    for i, x in enumerate(v, c0):
        c = w.cell(r, i, x); c.border = Border(bottom=GRS); c.alignment = Alignment(wrap_text=wrap, vertical="top")
        if i in f: c.number_format = f[i]
        if tebal: c.font = Font(bold=True)
num = lambda s: None if s == "" else float(s) if "." in s else int(s)

ri = lembar("Ringkasan", "Asal buah sawit petani, ringkasan 2026", "Petani, petak, desa, dan timbangan fiktif. Lapisan satelitnya asli. Semua angka di lembar ini rumus dari lembar lain.", [66, 14, 62])
ba = lembar("Batas", "Batas yang dipakai", "Sel kuning boleh diubah. Semua putusan ikut berubah.", [50, 14, 84]); kepala(ba, 4, ["Batas", "Nilai", "Alasan"])
BT = [("Batas akhir pembukaan lahan, tahun", 2020, "Isi 2020 (aturan Uni Eropa, 31 Desember 2020) atau 2018 (kebijakan perusahaan yang lebih ketat)."), ("Alarm mulai dari, piksel", 2, "Satu piksel 0,09 ha. Dua piksel dipakai supaya satu piksel meleset tidak membuat alarm."), ("Kelonggaran hasil kebun", 1.35, "Batas wajar = hasil menurut umur sawit x angka ini. Kebun petani yang rawatannya baik bisa jauh di atas rata-rata."), ("Kelebihan paling kecil, ton", 4, "Di bawah angka ini perbedaan dianggap wajar."), ("Kelebihan paling kecil, bagian dari kiriman", .15, "Keduanya harus terlampaui."), ("Petak yang dikunjungi per hari", 6, "Satu hari satu desa, petak berdekatan. Dipakai untuk menghitung hari kerja di lembar Kunjungan."), ("Faktor risiko audit kelompok (z)", 2, "Permentan 33/2025 Pasal 20: 1 rendah, 2 menengah, 3 tinggi. Contoh = 0,8 x akar jumlah petak x z.")]
for i, (a, v, k) in enumerate(BT, 5): baris(ba, i, [a, v, k], wrap=True); ba[f"B{i}"].fill = isi(ISI)
ba["B7"].number_format = "0.00"; ba["B9"].number_format = "0%"
for s, d in (("B5", '"2020,2018"'), ("B11", '"1,2,3"')): v = DataValidation(type="list", formula1=d, allow_blank=False); ba.add_data_validation(v); v.add(s)
TH, PX, LG, KT, KB, PH, ZZ = (f"Batas!$B${i}" for i in range(5, 12))

ti = lembar("Timbangan", "Karcis timbang 2026", f"{len(kc):,} karcis fiktif".replace(",", ".") + ". Satu baris satu karcis.", [11, 12, 14, 9, 10]); kepala(ti, 4, ["No karcis", "Tanggal", "Pengepul", "Petak", "Berat, kg"])
for i, k in enumerate(kc, 5): ti.append([k["no"], dt.date.fromisoformat(k["tanggal"]), k["pengepul"], k["id"], int(k["kg"])]); ti.cell(i, 2).number_format = "dd/mm/yyyy"; ti.cell(i, 5).number_format = "#,##0"
nT = 4 + len(kc); ti.freeze_panes = "A5"; ti.auto_filter.ref = f"A4:E{nT}"

KOL = [("Petak", "id", 8), ("Desa", "desa", 17), ("Pengepul", "pengepul", 13), ("Mutu data lokasi", "status_data", 21), ("Luas lapor, ha", "luas_lapor", 9), ("Luas peta, ha", "luas_peta", 9), ("Kawasan", "kawasan", 10), ("Bukti tanah", "surat_tanah", 12), ("STD-B", "stdb", 8), ("SPPL", "sppl", 8), ("Piksel di petak", "piksel", 9), ("Piksel hilang sejak 2021", "px_2021", 10), ("di antaranya sawit tua", "px_lama", 10), ("Bukaan sejak 2021", "px_buka21", 10), ("Bukaan sejak 2019", "px_buka19", 10), ("Umur sawit, tahun", "umur", 9), ("Hasil menurut umur, ton", "dasar", 11)]
FO = [("Karcis", 9), ("Kiriman, ton", 10), ("Batas wajar, ton", 10), ("Alarm satelit", 9), ("Bukaan baru", 9), ("Volume berlebih, ton", 11), ("Yang dicek di lapangan", 46), ("Data yang kurang", 34), ("Putusan", 23)]
pe = lembar("Petak", "Putusan setiap petak", "Kolom A sampai Q dari pemeriksaan lokasi dan satelit. Kolom R sampai Z rumus.", [k[2] for k in KOL] + [f[1] for f in FO]); kepala(pe, 4, [k[0] for k in KOL] + [f[0] for f in FO], 48)
for i, x in enumerate(h, 5):
    v = [x[k] if k in ("id", "desa", "pengepul", "status_data", "kawasan", "surat_tanah", "stdb", "sppl") else num(x[k]) for _, k, _ in KOL]
    al = f'=MID(IF(V{i}=1,"; Bukaan baru sesudah "&{TH},"")&IF(W{i}>0,"; Kiriman melebihi kemampuan kebun","")&IF(OR(D{i}="Petak ganda",D{i}="Tumpang tindih"),"; "&D{i},"")&IF(G{i}<>"APL","; Di kawasan hutan",""),3,200)'
    kr = f'=MID(IF(OR(D{i}="Baik",D{i}="Petak ganda",D{i}="Tumpang tindih"),"","; "&D{i})&IF(I{i}="Belum","; STD-B","")&IF(J{i}="Belum","; SPPL","")&IF(H{i}="Tidak ada","; Bukti hak tanah",""),3,200)'
    f = [f"=COUNTIFS(Timbangan!$D$5:$D${nT},A{i})", f"=SUMIFS(Timbangan!$E$5:$E${nT},Timbangan!$D$5:$D${nT},A{i})/1000", f"=Q{i}*{LG}", f"=IF(L{i}>={PX},1,0)", f"=IF(IF({TH}=2018,O{i},N{i})>={PX},1,0)", f"=IF(AND(S{i}>1,S{i}-T{i}>MAX({KT},{KB}*S{i})),S{i}-T{i},0)", al, kr, f'=IF(X{i}<>"","Cek ke lapangan",IF(Y{i}<>"","Terima, lengkapi data","Terima"))']
    baris(pe, i, v + f, {5: "0.00", 6: "0.00", 16: "0.0", 17: "0.0", 19: "0.0", 20: "0.0", 23: "0.0;;"})
nP = 4 + len(h); pe.freeze_panes = "B5"; pe.auto_filter.ref = f"A4:Z{nP}"; A = lambda c: f"Petak!${c}$5:${c}${nP}"
for t, w in (("Cek ke lapangan", "FCDBE5"), ("Terima, lengkapi data", "FFF3BF")): pe.conditional_formatting.add(f"Z5:Z{nP}", FormulaRule(formula=[f'$Z5="{t}"'], fill=PatternFill("solid", bgColor=w)))

pg = lembar("Pengepul", "Kiriman menurut pengepul", "Volume berlebih adalah alasan bertanya, bukan bukti kecurangan.", [16, 10, 12, 14, 12, 12, 14, 14]); kepala(pg, 4, ["Pengepul", "Petak", "Kiriman, ton", "Berlebih, ton", "Bagian berlebih", "Petak dicek", "Ton dicek", "Titik saja"])
nm = sorted({x["pengepul"] for x in h}); a, z = 5, 4 + len(nm)
for i, p in enumerate(nm, 5): baris(pg, i, [p, f'=COUNTIFS({A("C")},A{i})', f'=SUMIFS({A("S")},{A("C")},A{i})', f'=SUMIFS({A("W")},{A("C")},A{i})', f"=D{i}/C{i}", f'=COUNTIFS({A("C")},A{i},{A("Z")},"Cek ke lapangan")', f'=SUMIFS({A("S")},{A("C")},A{i},{A("Z")},"Cek ke lapangan")', f'=COUNTIFS({A("C")},A{i},{A("D")},"Titik saja")'], {3: "#,##0", 4: "#,##0.0", 5: "0.0%", 7: "#,##0"})
baris(pg, z + 1, ["Jumlah"] + [f"=SUM({c}{a}:{c}{z})" for c in "BCD"] + [f"=D{z+1}/C{z+1}"] + [f"=SUM({c}{a}:{c}{z})" for c in "FGH"], {3: "#,##0", 4: "#,##0.0", 5: "0.0%", 7: "#,##0"}, tebal=True); pg.conditional_formatting.add(f"E{a}:E{z}", DataBarRule("num", 0, "num", .4, color="E61E5A"))

ku = lembar("Kunjungan", "Rencana kunjungan lapangan", "Pembagian hari disusun dengan Python untuk batas bawaan: satu desa sehari, petak terdekat, mulai dari kiriman terbesar.", [7, 9, 17, 13, 48, 12, 13, 4, 8, 17, 9, 12, 13]); kepala(ku, 4, ["Hari", "Petak", "Desa", "Pengepul", "Yang dicek", "Kiriman, ton", "Masih dicek"]); kepala(ku, 4, ["Hari", "Desa", "Petak", "Ton", "Ton terjawab"], c0=9)
r = 5; cari = lambda c, i: f'=INDEX({A(c)},MATCH(B{i},{A("A")},0))'
for x in rg["hari"]:
    for p in x["petak"]: baris(ku, r, [x["hari"], p, cari("B", r), cari("C", r), cari("X", r), cari("S", r), f'=IF({cari("Z", r)[1:]}="Cek ke lapangan","Ya","Tidak")'], {6: "0.0"}); r += 1
nK = r - 1
for i, x in enumerate(rg["hari"], 5): baris(ku, i, [x["hari"], x["desa"], f"=COUNTIFS($A$5:$A${nK},I{i})", f"=SUMIFS($F$5:$F${nK},$A$5:$A${nK},I{i})", f"=SUM($L$5:L{i})/SUM($F$5:$F${nK})"], {12: "0.0", 13: "0%"}, c0=9)
ku["I25"] = "Hari kerja bila semua dicek"; ku["M25"] = f'=ROUNDUP(COUNTIFS({A("Z")},"Cek ke lapangan")/{PH},0)'; ku.freeze_panes = "A5"

kl = lembar("Kelompok", "Kesiapan ISPO pekebun menurut kelompok tani", "Permentan 33/2025 meminta STD-B dan SPPL untuk seluruh anggota sejak sertifikasi awal.", [18, 9, 10, 10, 13, 14, 14, 16, 18, 18]); kepala(kl, 4, ["Kelompok tani", "Petak", "STD-B ada", "SPPL ada", "Bukti tanah ada", "Lengkap ketiganya", "Di luar APL", "Batas petak perlu diukur", "Contoh audit, petak", "Siap diajukan"], 48)
for i, x in enumerate(rg["desa"], 5):
    d = f'{A("B")},A{i}'
    baris(kl, i, [x["desa"], f"=COUNTIFS({d})", f'=COUNTIFS({d},{A("I")},"Ada")', f'=COUNTIFS({d},{A("J")},"Ada")', f'=COUNTIFS({d},{A("H")},"<>Tidak ada")', f'=COUNTIFS({d},{A("I")},"Ada",{A("J")},"Ada",{A("H")},"<>Tidak ada")', f'=COUNTIFS({d},{A("G")},"<>APL")', f'=COUNTIFS({d},{A("D")},"<>Baik")', f"=ROUNDUP(0.8*SQRT(B{i})*{ZZ},0)", f'=IF(AND(F{i}=B{i},G{i}=0,H{i}=0),"Ya","Belum")'])
baris(kl, 10, ["Jumlah"] + [f"=SUM({c}5:{c}9)" for c in "BCDEFGHI"] + ['=COUNTIF(J5:J9,"Ya")&" kelompok"'], tebal=True)

kepala(ri, 4, ["Ukuran", "Nilai", "Keterangan"]); cek = '"Cek ke lapangan"'; sah = f'{A("G")},"APL",{A("H")},"<>Tidak ada"'
RI = [("Petak yang mengirim buah", f'=COUNTA({A("A")})', "Delapan pengepul, lima desa", "0"), ("Kiriman 2026, ton", f'=SUM({A("S")})', "Dari lembar Timbangan", "#,##0"), ("Petak yang kena alarm satelit", f'=SUM({A("U")})', "Pohon hilang sejak 2021", "0"), ("Alarm yang bukan bukaan hutan", f'=COUNTIFS({A("U")},1,{A("V")},0)', "Kebanyakan sawit tua yang ditanam ulang", "0"), ("Petak kena alarm yang boleh diterima", f'=COUNTIFS({A("U")},1,{A("Z")},"<>"&{cek})', "Tidak perlu kunjungan", "0"), ("Petak tanpa alarm yang perlu dicek", f'=COUNTIFS({A("U")},0,{A("Z")},{cek})', "Volume, batas petak, atau kawasan", "0"), ("Petak dibuka sesudah batas akhir", f'=SUM({A("V")})', "Berubah bila tahun di lembar Batas diganti", "0"), ("Petak bersurat dan APL, tetapi dibuka sesudah batas", f'=COUNTIFS({sah},{A("V")},1)', "Sah menurut hukum, gagal menurut batas deforestasi", "0"),
 ("Terima", f'=COUNTIFS({A("Z")},"Terima")', "Petak", "0"), ("Terima, lengkapi data", f'=COUNTIFS({A("Z")},"Terima, lengkapi data")', "Petak, pembelian tetap berjalan", "0"), ("Cek ke lapangan", f'=COUNTIFS({A("Z")},{cek})', "Petak", "0"), ("Kiriman dari petak yang dicek, ton", f'=SUMIFS({A("S")},{A("Z")},{cek})', "", "#,##0"), ("Petani dengan volume berlebih", f'=COUNTIFS({A("W")},">0")', "Kiriman di atas batas wajar", "0"), ("Volume berlebih, ton", f'=SUM({A("W")})', "Diduga buah titipan", "#,##0"), ("Bagian kiriman yang berlebih", "=B18/B6", "", "0.0%"), ("Kiriman terjawab sesudah 10 hari kunjungan", "=Kunjungan!M14", "Dari ton yang perlu dicek", "0%"), ("Kelompok tani yang siap ISPO", '=COUNTIF(Kelompok!J5:J9,"Ya")', "Dari lima kelompok", "0")]
for i, (a, f, k, nf) in enumerate(RI, 5): baris(ri, i, [a, f, k], {2: nf})
ck = lembar("Cek", "Pemeriksaan", "Rumus Excel dibandingkan dengan Python untuk batas bawaan. Bila lembar Batas diubah, lembar ini wajar berbeda.", [54, 14, 14, 10]); kepala(ck, 4, ["Ukuran", "Excel", "Python", "Cocok"])
CK = [("Petak", "=Ringkasan!B5", rg["petak"]), ("Karcis", f'=SUM({A("R")})', rg["karcis"]), ("Kiriman, ton", "=ROUND(Ringkasan!B6,0)", rg["ton"])] + [(RI[i][0], f"=Ringkasan!B{i + 5}", rg[k]) for i, k in ((2, "alarm"), (3, "bukan_bukaan"), (4, "alarm_boleh"), (5, "cek_tanpa_alarm"), (6, "buka21"), (7, "sah_buka"), (8, "terima"), (9, "lengkapi"), (10, "cek"), (12, "volume"))] + [("Kiriman dicek, ton", "=ROUND(Ringkasan!B16,0)", rg["cek_ton"]), ("Volume berlebih, ton", "=ROUND(Ringkasan!B18,0)", rg["lebih"]), ("Kiriman terjawab 10 hari", "=ROUND(Ringkasan!B20,4)", rg["hari"][9]["kum"])] + [(f"{p['nama']}, berlebih", f"=ROUND(Pengepul!D{i},1)", p["lebih"]) for i, p in enumerate(rg["pengepul"], 5)] + [(f"{d['desa']}, lengkap ketiganya", f"=Kelompok!F{i}", d["lengkap"]) for i, d in enumerate(rg["desa"], 5)] + [(f"{d['desa']}, contoh audit", f"=Kelompok!I{i}", d["contoh"]) for i, d in enumerate(rg["desa"], 5)]
for i, (a, f, v) in enumerate(CK, 5): baris(ck, i, [a, f, v, f'=IF(ABS(B{i}-C{i})<0.11,"Ya","Tidak")' if isinstance(v, float) and v > 1 else f'=IF(ABS(B{i}-C{i})<0.001,"Ya","Tidak")'])
ck[f"A{6 + len(CK)}"] = "Semua cocok"; ck[f"D{6 + len(CK)}"] = f'=IF(COUNTIF(D5:D{4 + len(CK)},"Ya")={len(CK)},"Ya","Tidak")'
wb._sheets = [wb[n] for n in ("Ringkasan", "Batas", "Petak", "Pengepul", "Kunjungan", "Kelompok", "Timbangan", "Cek")]; wb.properties.creator = "Les' Aullian Achmad Argito"; wb.properties.title = "Asal buah sawit petani, data fiktif"; wb.save(R / "files/asal-buah-sawit.xlsx")
print("rumus", sum(1 for w in wb for r in w.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("=")), "| pemeriksaan", len(CK))
