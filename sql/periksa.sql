-- Pemeriksaan petak dan timbangan dengan DuckDB Spatial. Koordinat dalam meter.
-- Batas: selisih luas 20%, tumpang tindih 10% dari petak yang lebih kecil, petak ganda bila irisan / gabungan di atas 0,7.
CREATE OR REPLACE VIEW lokasi AS
SELECT p.*, g.geom, ST_GeometryType(g.geom)::VARCHAR AS bentuk, ST_IsValid(g.geom) AS sah,
       ST_X(ST_Centroid(g.geom)) BETWEEN 0 AND 33360 AND ST_Y(ST_Centroid(g.geom)) BETWEEN 0 AND 33180 AS di_lanskap
FROM petani p JOIN petak g USING (id);

CREATE OR REPLACE TABLE bersih AS          -- hanya bentuk yang bisa diukur
SELECT *, ST_Area(geom) / 10000 AS luas_peta_ha FROM lokasi WHERE bentuk = 'POLYGON' AND sah AND di_lanskap;

CREATE OR REPLACE TABLE pasangan AS
SELECT a.id AS id_a, b.id AS id_b, a.pengepul AS pengepul_a, b.pengepul AS pengepul_b,
       ST_Area(ST_Intersection(a.geom, b.geom)) / 10000 AS irisan_ha,
       ST_Area(ST_Intersection(a.geom, b.geom)) / ST_Area(ST_Union(a.geom, b.geom)) AS iou,
       ST_Area(ST_Intersection(a.geom, b.geom)) / LEAST(ST_Area(a.geom), ST_Area(b.geom)) AS bagian
FROM bersih a JOIN bersih b ON a.id < b.id AND ST_Intersects(a.geom, b.geom)
WHERE ST_Area(ST_Intersection(a.geom, b.geom)) / LEAST(ST_Area(a.geom), ST_Area(b.geom)) > 0.10;

CREATE OR REPLACE TABLE data_petak AS
SELECT l.id,
  CASE WHEN l.bentuk = 'POINT' THEN 'Titik saja'
       WHEN NOT l.di_lanskap THEN 'Koordinat tertukar'
       WHEN NOT l.sah THEN 'Garis batas bersilang'
       WHEN EXISTS (SELECT 1 FROM pasangan s WHERE l.id IN (s.id_a, s.id_b) AND s.iou > 0.7) THEN 'Petak ganda'
       WHEN EXISTS (SELECT 1 FROM pasangan s WHERE l.id IN (s.id_a, s.id_b)) THEN 'Tumpang tindih'
       WHEN abs(l.luas_lapor_ha / b.luas_peta_ha - 1) > 0.20 THEN 'Luas tidak cocok'
       ELSE 'Baik' END AS status_data
FROM lokasi l LEFT JOIN bersih b USING (id);

CREATE OR REPLACE TABLE kirim AS
SELECT id, count(*) AS karcis, sum(kg) / 1000 AS ton, count(DISTINCT month(tanggal)) AS bulan FROM karcis GROUP BY id;
