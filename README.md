# Asal buah sawit petani

Alarm satelit menolak 100 dari 253 petak petani. Sesudah umur sawit, timbangan, batas petak, dan kawasan ikut diperiksa, 47 petak itu boleh diterima. Sebaliknya, 35 petak tanpa alarm ternyata perlu dicek.

**Halaman:** https://lesaullianachmadargito.github.io/palm-fruit-traceability/

Citra dan lapisan satelitnya asli. Petani, petak, desa, pengepul, dan karcis timbang fiktif. Koordinat ditulis dalam meter dari sudut lanskap, jadi lokasi aslinya tidak ditampilkan.

## Hasil

| Pertanyaan | Jawaban |
|---|---|
| Alarm yang ternyata bukan bukaan hutan baru | 55 dari 100 petak |
| Petak bersurat dan di luar kawasan hutan, tetapi dibuka sesudah 2020 | 31 |
| Petak yang dibuka sesudah batas 2020, lalu sesudah batas 2018 | 45, lalu 60 |
| Kiriman yang melebihi kemampuan kebun | 492 ton, 482 ton lewat tiga pengepul |
| Kiriman belum jelas yang terjawab dalam 10 hari kunjungan | 86% |
| Kelompok tani yang siap ISPO | 0 dari 5 |

Kueri menemukan 66 dari 66 catatan rusak yang ditanam di data. Uji volume menemukan 15 dari 21 petani yang namanya dipakai untuk buah titipan, melewatkan 6, dan salah menuduh 1. Hasilnya dipakai untuk bertanya, bukan untuk memutus kontrak.

## Isi

- `files/asal-buah-sawit.xlsx`: 8 lembar, 2.972 rumus. Ganti tahun batas atau kelonggaran di lembar Batas, semua putusan ikut berubah. Lembar Cek mencocokkan 34 angka dengan Python.
- `files/laporan-asal-buah.pdf`: tiga halaman untuk manajer sustainability dan pembelian.
- `files/formulir-cek-petak.xlsx`: XLSForm untuk KoboToolbox, 29 pertanyaan, 11 tampil bersyarat, 9 dengan batas isian.
- `files/peta-petak.pdf`, `.qgz`, `.gpkg`: dua peta A4 dari PyQGIS.
- `sql/periksa.sql`: pemeriksaan petak dengan DuckDB Spatial.

## Cara menghitung

- Alarm: pohon hilang sejak 2021 pada paling sedikit dua piksel (0,18 ha).
- Bukaan baru: alarm pada tutupan pohon 30% ke atas yang belum menjadi sawit tiga tahun sebelumnya.
- Batas wajar: hasil menurut luas dan umur sawit, dikali 1,35.
- Cek ke lapangan: ada bukaan baru, volume berlebih, petak ganda atau bertumpuk, atau letaknya di kawasan hutan.
- Satu hari kunjungan: satu desa, paling banyak enam petak berdekatan, mulai dari kiriman terbesar.

Letak petak dipilih supaya semua kasus muncul. Persentasenya tidak menggambarkan petani sungguhan.

## Menjalankan

```
pip install duckdb numpy shapely openpyxl pillow pyxform pymupdf
python python/1_buat_data.py ls.npz
python python/2_periksa.py ls.npz
python python/3_gambar_peta.py folder_citra
python python/4_ringkas.py
python python/5_buat_excel.py
powershell -File python/6_hitung.ps1
python python/6_bersihkan.py
python python/7_buat_formulir.py
python-qgis.bat qgis/8_peta.py
python python/9_buat_pdf.py
```

`ls.npz` berisi potongan raster 30 m: tutupan pohon 2000, tahun hilang, air, dan tahun tanam sawit. Raster aslinya diunduh dari sumber di bawah. Hasil langkah 1 dan 2 sudah ada di folder `data`.

## Sumber

- Hansen/UMD/Google/USGS/NASA Global Forest Change 1.13, CC BY 4.0
- Descals dkk. 2024, peta tahun tanam sawit global, CC BY 4.0
- JRC Global Surface Water
- Data Copernicus Sentinel-2 2018 dan 2026 yang diolah
- Permentan 33/2025 tentang ISPO, lampiran pekebun
- Peraturan (EU) 2023/1115 dan 2025/2650
- MapLibre GL JS, lisensi BSD 3-Clause

Kode memakai lisensi MIT. Dibuat oleh Les' Aullian Achmad Argito, S.T.P.
