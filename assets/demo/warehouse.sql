-- extract of the candidate sources (SQLite dialect)
CREATE TABLE clinic_dim (clinic TEXT, region TEXT, tier TEXT, opened_on TEXT);
CREATE TABLE visits_weekly (region TEXT, clinic TEXT, week_start TEXT, visits INTEGER, new_patients INTEGER, noshow_pct TEXT);

WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 42)
INSERT INTO clinic_dim
SELECT printf('C%02d', i),
       CASE (i - 1) / 14 WHEN 0 THEN 'North' WHEN 1 THEN 'South' ELSE 'East' END,
       CASE WHEN i % 3 = 0 THEN 'B' ELSE 'A' END,
       CASE WHEN i % 5 = 0 THEN '1900-01-01' ELSE date('2019-01-07', printf('+%d days', i * 23)) END
FROM n;
UPDATE clinic_dim SET tier = 'B ' WHERE clinic IN ('C06', 'C24');
INSERT INTO clinic_dim VALUES ('C07', 'North', 'B', '2019-06-17'), ('C19', 'South', 'B', '2020-03-19'), ('C33', 'East', 'A', '2021-02-03');

WITH RECURSIVE w(k) AS (SELECT 0 UNION ALL SELECT k + 1 FROM w WHERE k < 12)
INSERT INTO visits_weekly
SELECT d.region, d.clinic, date('2026-01-05', printf('+%d days', k * 7)),
       60 + (CAST(substr(d.clinic, 2) AS INTEGER) * 7 + k * 5) % 41,
       CASE WHEN k = 12 THEN 0 ELSE 4 + (CAST(substr(d.clinic, 2) AS INTEGER) + k) % 9 END,
       printf('%.1f%%', 6 + ((CAST(substr(d.clinic, 2) AS INTEGER) * 3 + k) % 80) / 10.0)
FROM (SELECT DISTINCT clinic, region FROM clinic_dim) d, w;

INSERT INTO visits_weekly
SELECT region, 'ALL', week_start, SUM(visits), SUM(new_patients), NULL
FROM visits_weekly GROUP BY region, week_start;
UPDATE visits_weekly SET visits = visits + 68 WHERE clinic = 'ALL' AND region = 'North' AND week_start = '2026-03-02';
