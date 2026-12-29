"""Simpan GeoPackage, proyek QGIS, dan dua peta A4. Jalankan dengan python-qgis.bat."""
from pathlib import Path
import csv, json, re, shutil, zipfile
import geopandas as gpd
from qgis.core import (Qgis, QgsApplication, QgsProject, QgsVectorLayer, QgsRasterLayer, QgsRectangle, QgsCoordinateReferenceSystem, QgsFillSymbol, QgsMarkerSymbol, QgsCategorizedSymbolRenderer, QgsRendererCategory, QgsPalLayerSettings, QgsTextFormat, QgsTextBufferSettings, QgsVectorLayerSimpleLabeling, QgsPrintLayout, QgsLayoutItemMap,
    QgsLayoutItemLabel, QgsLayoutItemLegend, QgsLayoutItemScaleBar, QgsLayoutPoint, QgsLayoutSize, QgsUnitTypes, QgsLayoutExporter, QgsLayoutItemPicture, QgsLegendStyle, QgsLayoutItemMapGrid)
from qgis.PyQt.QtGui import QColor, QFont
R = Path(__file__).resolve().parents[1]; gp = R / "files/peta-petak.gpkg"; gp.unlink(missing_ok=True); rg = json.load(open(R / "data/clean/ringkas.json", encoding="utf-8")); h = {r["id"]: r for r in csv.DictReader(open(R / "data/clean/petak.csv", encoding="utf-8"))}
b = gpd.read_file(R / "data/clean/petak_rapi.geojson").set_crs("EPSG:32749", allow_override=True); hari = {p: x["hari"] for x in rg["hari"] for p in x["petak"]}
for k in ("desa", "pengepul", "status_data", "kawasan", "surat_tanah", "stdb", "sppl", "alasan", "kurang", "putusan"): b[k] = [h[i][k] for i in b.id]
for k in ("luas_lapor", "luas_peta", "hilang_2021", "peremajaan", "bukaan_2021", "bukaan_2019", "ton", "wajar", "lebih"): b[k] = [float(h[i][k]) for i in b.id]
b["hari_kunjungan"] = [hari.get(i, 0) for i in b.id]; b.to_file(gp, layer="petak"); t = b.copy(); t["geometry"] = b.centroid; t.to_file(gp, layer="titik")
for n, f in (("citra-2026.jpg", 10), ("hilang.png", 15)): (R / "img" / n).with_suffix(".jgw" if n.endswith("jpg") else ".pgw").write_text(f"{f}\n0\n0\n-{f}\n{f / 2}\n{33180 - f / 2 if n.startswith('c') else 33360 - f / 2}\n")
QgsApplication.setPrefixPath(r"C:\Program Files\QGIS 3.44.4\apps\qgis", True); app = QgsApplication([], False); app.initQgis()
crs = QgsCoordinateReferenceSystem("EPSG:32749"); P = QgsProject.instance(); P.setCrs(crs); P.setTitle("Petak sawit petani, data fiktif")
from PIL import Image; Image.MAX_IMAGE_PIXELS = None; tg = Image.open(R / "img/hilang.png").size; (R / "img/hilang.pgw").write_text(f"15\n0\n0\n-15\n7.5\n{33180 - 7.5}\n"); print("ukuran", tg, Image.open(R / "img/citra-2026.jpg").size)
def raster(f, n, o=1): v = QgsRasterLayer(str(R / "img" / f), n); assert v.isValid(), f; v.setCrs(crs); v.setOpacity(o); P.addMapLayer(v); return v
ct, hl = raster("citra-2026.jpg", "Sentinel-2, 2026"), raster("hilang.png", "Pohon hilang sejak 2021", .55); W = {"Terima": "#ffffff", "Terima, lengkapi data": "#ffd640", "Cek ke lapangan": "#ff4f86"}
def muat(l, n): v = QgsVectorLayer(f"{gp}|layername={l}", n, "ogr"); assert v.isValid(); P.addMapLayer(v); return v
pt = muat("petak", "Putusan petak"); pt.setRenderer(QgsCategorizedSymbolRenderer("putusan", [QgsRendererCategory(k, QgsFillSymbol.createSimple({"color": c, "outline_color": "#161c36", "outline_width": ".5"}), k) for k, c in W.items()])); pt.setOpacity(.86)
tt = muat("titik", "Putusan petak"); tt.setRenderer(QgsCategorizedSymbolRenderer("putusan", [QgsRendererCategory(k, QgsMarkerSymbol.createSimple({"color": c, "size": "2.1", "outline_color": "#161c36", "outline_width": ".25"}), k) for k, c in W.items()]))
s = QgsPalLayerSettings(); s.isExpression = True; s.fieldName = "if(\"hari_kunjungan\"=1, \"id\" || '\\n' || format_number(\"luas_peta\",2) || ' ha, ' || format_number(\"ton\",0) || ' ton', '')"; f = QgsTextFormat(); f.setFont(QFont("Arial", weight=QFont.Bold)); f.setSize(9.5); f.setColor(QColor("#161c36")); u = QgsTextBufferSettings(); u.setEnabled(True); u.setSize(1); u.setColor(QColor("#ffffff")); f.setBuffer(u); s.setFormat(f); s.placement = Qgis.LabelPlacement.OutsidePolygons; k = s.placementSettings(); k.setOverlapHandling(Qgis.LabelOverlapHandling.AllowOverlapAtNoCost); s.setPlacementSettings(k); s.dist = .6; pt.setLabeling(QgsVectorLayerSimpleLabeling(s)); pt.setLabelsEnabled(True)
mm = QgsUnitTypes.LayoutMillimeters
def teks(l, t, x, y, w, hh, uk, tebal=False):
    i = QgsLayoutItemLabel(l); i.setText(t); f = QgsTextFormat(); f.setFont(QFont("Arial", weight=QFont.Bold if tebal else QFont.Normal)); f.setSize(uk); f.setColor(QColor("#161c36")); i.setTextFormat(f); l.addLayoutItem(i); i.attemptMove(QgsLayoutPoint(x, y, mm)); i.attemptResize(QgsLayoutSize(w, hh, mm))
def buat(no, judul, ket, lap, leg, kotak, skala, kisi, isi):
    l = QgsPrintLayout(P); l.initializeDefaults(); l.setName(judul); m = QgsLayoutItemMap(l); m.attemptMove(QgsLayoutPoint(14, 29, mm)); m.attemptResize(QgsLayoutSize(200, 170, mm)); l.addLayoutItem(m); m.setCrs(crs); m.setLayers(lap); m.setKeepLayerSet(True); m.zoomToExtent(kotak); m.setFrameEnabled(True)
    g = m.grid(); g.setEnabled(True); g.setIntervalX(kisi); g.setIntervalY(kisi); g.setStyle(QgsLayoutItemMapGrid.Cross); g.setCrossLength(1.5); g.setAnnotationEnabled(True); g.setAnnotationPrecision(0); q = QgsTextFormat(); q.setFont(QFont("Arial")); q.setSize(7); g.setAnnotationTextFormat(q)
    for sisi in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Right): g.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, sisi)
    teks(l, judul, 14, 7, 270, 10, 17, True); teks(l, ket, 14, 17, 270, 8, 10)
    lg = QgsLayoutItemLegend(l); lg.setAutoUpdateModel(False); r = lg.model().rootGroup(); r.clear(); [r.addLayer(v) for v in leg]; lg.setLinkedMap(m)
    for a, z in ((QgsLegendStyle.Subgroup, 10.5), (QgsLegendStyle.SymbolLabel, 9.5)): c = lg.style(a); q = c.textFormat(); q.setFont(QFont("Arial")); q.setSize(z); c.setTextFormat(q); lg.setStyle(a, c)
    l.addLayoutItem(lg); lg.attemptMove(QgsLayoutPoint(222, 28, mm)); lg.adjustBoxSize(); teks(l, isi, 224, 62, 64, 92, 9.5)
    n = QgsLayoutItemPicture(l); n.setPicturePath(r"C:\Program Files\QGIS 3.44.4\apps\qgis\svg\arrows\NorthArrow_02.svg"); l.addLayoutItem(n); n.attemptMove(QgsLayoutPoint(224, 156, mm)); n.attemptResize(QgsLayoutSize(11, 14, mm))
    s = QgsLayoutItemScaleBar(l); s.setStyle("Single Box"); s.setLinkedMap(m); s.setUnits(QgsUnitTypes.DistanceKilometers if skala >= 1 else QgsUnitTypes.DistanceMeters); s.setUnitsPerSegment(skala if skala >= 1 else skala * 1000); s.setNumberOfSegments(2); s.setNumberOfSegmentsLeft(0); s.setUnitLabel("km" if skala >= 1 else "m"); s.setHeight(2.2); l.addLayoutItem(s); s.attemptMove(QgsLayoutPoint(224, 172, mm))
    teks(l, "Koordinat setempat dalam meter. Petani, petak, dan desa fiktif. Citra Copernicus Sentinel 2026 yang diolah, kehilangan pohon Hansen dkk.", 224, 185, 66, 16, 7.5); P.layoutManager().addLayout(l)
    o = QgsLayoutExporter.PdfExportSettings(); o.dpi = 170; assert QgsLayoutExporter(l).exportToPdf(str(R / f"files/_p{no}.pdf"), o) == QgsLayoutExporter.Success; i = QgsLayoutExporter.ImageExportSettings(); i.dpi = 110; QgsLayoutExporter(l).exportToImage(str(R / f"img/peta{no}.png"), i)
d1 = rg["hari"][0]; x0, y0, x1, y1 = b[b.hari_kunjungan == 1].total_bounds; cx, cy, w = (x0 + x1) / 2, (y0 + y1) / 2, max((x1 - x0) * 1.25, (y1 - y0) * 1.5)
buat(1, "Putusan 253 petak", "Putusan sesudah memeriksa satelit, umur sawit, timbangan, batas petak, dan kawasan.", [tt, hl, ct], [tt], QgsRectangle(6000, 7200, 33330, 30430), 2.5, 5000, f"{rg['cek']} petak dicek ke lapangan.\n{rg['lengkapi']} petak dibeli sambil melengkapi data.\n{rg['terima']} petak diterima.\n\nBiru muda: pohon hilang di sawit tua, umumnya tanam ulang.\n\nJingga: pohon hilang di hutan atau semak.")
buat(2, f"Kunjungan hari 1, {d1['desa']}", f"Enam petak dengan kiriman {str(d1['ton']).replace('.', ',')} ton. Bawa formulir cek petak dan peta ini.", [pt, hl, ct], [pt], QgsRectangle(cx - w / 2, cy - w * .425, cx + w / 2, cy + w * .425), .5, 1000, "Yang dicek\n\n" + "\n\n".join(f"{i}: {h[i]['alasan'].lower().replace('; ', ', ')}." for i in d1["petak"]))
q = R / "files/peta-petak.qgz"; P.setFilePathStorage(Qgis.FilePathType.Relative); P.write(str(q)); app.exitQgis(); tmp = q.with_suffix(".tmp")
with zipfile.ZipFile(q) as a, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:  # buang jalur lokal komputer dari proyek
    for n in a.namelist():
        k = a.read(n)
        if n.endswith(".qgs"): k = k.decode("utf-8").replace(str(R), "..").replace(R.as_posix(), "..").encode("utf-8"); k = re.sub(r'[A-Za-z]:[\\/][^"<>|]*?[\\/](?=[^\\/"<>|]+\.(gpkg|svg|qgz))', "./", k.decode("utf-8")); k = re.sub(r'(saveUser(?:Full)?=")[^"]*', r"\1", k); k = re.sub(r"<author>[^<]*</author>", "<author>Les' Aullian Achmad Argito</author>", k); print("jalur lokal tersisa", re.findall(r'[A-Z]:[\\/][^"<>]{0,60}', k)[:3], "| sumber", sorted(set(re.findall(r"<datasource>([^<]*)", k)))); k = k.encode("utf-8")
        z.writestr(n, k)
shutil.move(tmp, q); print("peta selesai")
