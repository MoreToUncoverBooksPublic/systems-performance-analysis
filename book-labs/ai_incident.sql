-- Open a fresh in-memory SQLite database and run this whole worksheet.
-- Constructed data from Chapter 27. Each row is one complete five-minute cohort.
CREATE TABLE outcomes (
  window_id INTEGER PRIMARY KEY, build TEXT NOT NULL,
  timely INTEGER NOT NULL, late INTEGER NOT NULL, expired INTEGER NOT NULL
);
CREATE TABLE profiles (
  window_id INTEGER PRIMARY KEY, total INTEGER NOT NULL, codec INTEGER NOT NULL
);
INSERT INTO outcomes VALUES (1,'Old',950,40,10),(2,'New',920,30,50);
INSERT INTO profiles VALUES (1,2000,400),(2,1000,300);

-- Same numerator, two populations. Which column answers the release promise?
SELECT build,
       timely + late + expired AS admitted,
       late + expired AS misses,
       ROUND(100.0 * timely / (timely + late + expired), 2) AS timely_pct,
       ROUND(100.0 * timely / (timely + late), 2) AS timely_pct_among_verified
FROM outcomes
ORDER BY window_id;

-- Equal sampling frequency, process scope and wall-clock window.
SELECT o.build, p.total, p.codec,
       ROUND(100.0 * p.codec / p.total, 2) AS codec_share_pct
FROM outcomes AS o
JOIN profiles AS p USING (window_id)
ORDER BY o.window_id;
