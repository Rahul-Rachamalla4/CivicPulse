Dashboard Review Figures

| Measure | Dashboard Value |
|---|---:|
| Total Service Requests | Enter actual value |
| Open Service Requests | Enter actual value |
| Closed Service Requests | Enter actual value |

SQL Queries

1. Total Requests
SELECT COUNT(*) FROM read_parquet('data/data.parquet');

2. Open Requests
SELECT COUNT(*) FROM read_parquet('data/data.parquet')
WHERE UPPER(TRIM(STATUS)) = 'OPEN';

3. Closed Requests
SELECT COUNT(*) FROM read_parquet('data/data.parquet')
WHERE UPPER(TRIM(STATUS)) = 'CLOSED';
