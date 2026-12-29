"""Buang jalur lokal komputer dari buku kerja sesudah dihitung Excel."""
import re, shutil, zipfile
from pathlib import Path
f = Path(__file__).resolve().parents[1] / "files/asal-buah-sawit.xlsx"; t = f.with_suffix(".tmp")
with zipfile.ZipFile(f) as a, zipfile.ZipFile(t, "w", zipfile.ZIP_DEFLATED) as z:
    for n in a.namelist(): k = a.read(n); z.writestr(n, re.sub(rb"<x15ac:absPath[^>]*/>", b"", k) if n == "xl/workbook.xml" else k)
shutil.move(t, f); print("bersih")
