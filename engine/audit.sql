CREATE VIEW users AS SELECT * FROM 'cache/users.parquet';
-- Counts retain the joint outcomes. Exposure is only for a descriptive comparison.
COPY (
  SELECT treatment, exposure, conversion, visit, count(*) AS users
  FROM users
  GROUP BY ALL ORDER BY 1,2,3,4
) TO 'data/counts.csv' (HEADER);
COPY (
  SELECT treatment, avg(COLUMNS('^f[0-9]+$')) AS "mean_\0",
         stddev_samp(COLUMNS('^f[0-9]+$')) AS "sd_\0",
         count(COLUMNS('^f[0-9]+$')) AS "n_\0"
  FROM users GROUP BY treatment ORDER BY treatment
) TO 'cache/moments.csv' (HEADER);
