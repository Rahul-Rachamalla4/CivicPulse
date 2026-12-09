# Open Questions — CivicPulse Phase 1

**Status:** Waiting for client / BRD  
**Owner:** Intern team  
**Last updated:** 2026-12-09

These questions must be answered before Week 2 column-level code is written.
No guesses are made in code until these are resolved.

---

## Data schema & files

**Q1.** What is the exact file format for the 12 monthly files — CSV, Excel (.xlsx), or Parquet?
What is the naming convention (e.g. `service_requests_2024_01.csv`)?

**Q2.** What are the exact column names and their data types in the monthly files?
Please share the data dictionary or one sample file (with real data replaced by dummy values).

**Q3.** Which column is the primary business key for a service request (the ID that is unique
per request and stable across files, so we can detect duplicates)?

**Q4.** Which column(s) hold the "opened / raised" timestamp and the "closed / resolved"
timestamp? Are they dates, datetimes, or strings in a specific format?

---

## Business rules & SLAs

**Q5.** What are the SLA / "time allowed" values for each service category?
(e.g. "Plumbing must be closed within 4 hours", "Electrical within 24 hours")
Where are these defined — in the contract, in the BRD, or elsewhere?

**Q6.** How is a "penalty" calculated? Is it a fixed amount per late job, a percentage,
or a sliding scale? Which column(s) drive it?

**Q7.** Which exact categories of work exist? Please provide the full list as it appears
in the data (exact strings, case-sensitive).

**Q8.** What are the 14 society names as they appear in the data? Are they stored as a
code / ID or a free-text name?

---

## Contracts renewing in March

**Q9.** Which two societies have contracts renewing in March, and what specific evidence
does the client want to show the association (e.g. SLA compliance %, penalty audit,
volume trend)?

**Q10.** Is there a penalty register / statement from the associations that the client
wants to reconcile against? If so, can we receive a copy (anonymised is fine)?

---

## Reporting

**Q11.** What is the reporting period — calendar months, billing months, or financial year?

**Q12.** Are there any columns that contain personal data (tenant names, phone numbers,
flat numbers, email addresses)? We need to identify and mask them before the clean layer.

---

## Acceptance

**Q13.** Who is the walkthrough audience (facility manager, association secretary, finance team)?
What level of technical detail do they expect in the dashboard?

**Q14.** Are there any existing reports or Excel dashboards the client uses today that we
should match in layout or terminology?

---

*Add answers as a reply below each question. Once answered, move to `requirements_summary.md`.*
