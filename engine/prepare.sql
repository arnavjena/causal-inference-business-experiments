-- A stable row position is a split key only. It is never a model feature.
SET threads = 1;
COPY (
  SELECT row_number() OVER () AS row_id,
         COLUMNS('^f[0-9]+$')::FLOAT,
         treatment::TINYINT AS treatment, conversion::TINYINT AS conversion,
         visit::TINYINT AS visit, exposure::TINYINT AS exposure
  FROM read_csv('cache/criteo.csv.gz', header=true, parallel=false)
) TO 'cache/users.parquet' (FORMAT parquet, COMPRESSION zstd);
