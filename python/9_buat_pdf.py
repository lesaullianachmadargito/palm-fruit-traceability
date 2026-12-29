"""Cetak laporan dan gabungkan peta A4. Jalankan sesudah qgis/8_peta.py."""
import functools, http.server, subprocess, tempfile, threading
from pathlib import Path
import pymupdf
from PIL import Image
R = Path(__file__).resolve().parents[1]; CH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
class Diam(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
g = Image.open(R / "img/peta1.png").convert("RGB"); w, h = g.size; g.crop((int(w * .0475), int(h * .138), int(w * .7205), int(h * .845))).save(R / "img/peta1-potong.png")
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Diam, directory=str(R))); threading.Thread(target=s.serve_forever, daemon=True).start()
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as p:
    o = Path(p) / "x.pdf"; subprocess.run([CH, "--headless=new", "--disable-gpu", f"--user-data-dir={p}/u", "--no-pdf-header-footer", "--virtual-time-budget=9000", f"--print-to-pdf={o}", f"http://127.0.0.1:{s.server_port}/laporan.html"], check=True, capture_output=True, timeout=80)
    d = pymupdf.open(o); d.set_metadata({"title": "Asal buah sawit petani, data fiktif", "author": "Les' Aullian Achmad Argito"}); d.save(R / "files/laporan-asal-buah.pdf", garbage=4, deflate=True); print("laporan", len(d), "halaman")
m = pymupdf.open(); [m.insert_pdf(pymupdf.open(R / f"files/_p{i}.pdf")) for i in (1, 2)]; m.set_metadata({"title": "Peta petak sawit petani, data fiktif", "author": "Les' Aullian Achmad Argito"}); m.save(R / "files/peta-petak.pdf", garbage=4, deflate=True); print("peta", len(m), "halaman", (R / "files/peta-petak.pdf").stat().st_size // 1024, "KB")
