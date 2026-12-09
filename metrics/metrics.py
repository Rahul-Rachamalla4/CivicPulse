"""
metrics/metrics.py
==================
Every metric is defined ONCE here.
The dashboard and the report import from this file — they never re-implement a metric.

STATUS: Skeleton only.
Real column names are added in Week 2 once the BRD data dictionary is confirmed.
Do not hard-code column names until open_questions.md Q2–Q4 are answered.

Metrics to implement (Week 3):
  - volume              : count of service requests
  - time_to_close_median: median hours from opened to closed
  - time_to_close_p90   : 90th-percentile hours from opened to closed
  - open_backlog        : count of requests not yet closed
  - sla_compliance_rate : share of closed requests that closed within the allowed time
"""
