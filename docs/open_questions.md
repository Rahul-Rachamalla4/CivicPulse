# Client Questions and Answers - Aravali Estates (CivicPulse Phase 1)

Client: Aravali Estates Facility Services Pvt. Ltd. (AEFS)
Contact: Col. Arvind Rathee (Retd.), Head of Contracts
Prepared by: Pranali
Date: 10 Dec 2026

Below are the open points we raised from the BRD (v1.0) and the answers confirmed by Col. Rathee.

## 1. Category-to-Priority Mapping and Exclusions (Sections 5.2, 7.5, 15)
Question: Which exact categories map to P1, P2, and P3, and which exact category names identify excluded amenity bookings and visitor passes?

Answer: Priority is fixed by category, not by what was entered on the request:
- P1 (Emergency): Lift, flooding, power failure, fire alarm
- P2 (Urgent): Plumbing, electrical, intercom
- P3 (Routine): Carpentry, painting, pest control, and all other valid categories

Pending: Col. Rathee will confirm the exact category strings to exclude for amenity bookings and visitor passes.

## 2. Working Hours Definition (Sections 7.5, 15)
Question: For working-hours sites, what are the daily start and end times, and how are Sundays and public holidays treated?

Answer: Working hours for P2 and P3 requests are 9:00 AM to 6:00 PM, Monday to Saturday (Sundays are excluded; P1 emergencies run 24/7).

Pending: Whether public holidays are also excluded from working hours is being checked with the client.

## 3. Measuring On-Hold Time (Sections 7.6, 15)
Question: Since the files only show current status (ON HOLD) without hold start/end timestamps, how should we measure or treat hold time for breach reporting?

Answer: Only requests whose current status is ON HOLD can be identified. Show those separately as on hold. Do not estimate hold time for other requests and do not deduct any hold period from time to close. Breach figures should state how many on-hold requests are included.

## 4. Shift-End Completion Entries (Sections 3, 7.4, 15)
Question: Since technicians often close tickets at shift end, should we use COMPLETED_ON as-is for SLA and penalties, or apply an adjustment rule?

Answer: Use the recorded COMPLETED_ON timestamp as it stands. Flag any request completed between 5:45 PM and 6:15 PM, and show breach figures both with and without those flagged requests.

## 5. Emergency (P1) Response Reporting (Sections 7.5, 15)
Question: Since exports lack response timestamps, how should P1 emergency response compliance be reported in Release 1.0?

Answer: Report P1 completion compliance only and state plainly that response time is not recorded in Release 1.0. Do not estimate or infer a response figure from other timestamps.

## 6. June 2026 Timestamp Shift (Sections 8, 15)
Question: Timestamps in AEFS_requests_2026_06.csv appear shifted compared to other months. Can Neha's team confirm the cause so we apply the right fix?

Answer: The June export came from the system after its June upgrade and is in UTC. Add 5 hours 30 minutes (+5:30) to every June timestamp to bring it to local IST time, and mention in the report that this correction was applied.

## 7. Duplicate REQ_NO Rows, Mid-Year Sites, and Unallocated Sites (Sections 3.1, 8, 11)
Question: Which row's timestamps and status take precedence for duplicate REQ_NO rows? What are the start dates for the two mid-year sites, and do "Unallocated" site rows carry zero penalty?

Answer:
- Duplicates: Keep the earliest RAISED_ON, earliest COMPLETED_ON (when work was actually done), and prioritize COMPLETED status over OPEN or ON HOLD.
- Mid-Year Sites: Two sites joined in March 2026 and have a one-month grace period (penalties start from April 2026).
- Unallocated Sites: Show Unallocated rows separately and do not charge any penalty to a site until confirmed otherwise.

## 8. Monthly Statement and Weekly Cut-Off Rules (Sections 7.7, 9)
Question: How are month-end open requests counted across Within time/Breaches, does the monthly penalty cap apply to the combined P1-P3 total, and which day/time marks "Week ending" for the weekly report?

Answer:
- Monthly Penalty Cap: Set per site contract (5% or 10% of the monthly fee) and applies to the site's total monthly penalty across P1-P3 combined, not per priority.
- Weekly Cut-Off: The weekly report ends on Saturday at 6:00 PM (Monday to Saturday working week). Sunday work rolls into the following week.

<<<<<<< Updated upstream
Pending: How still-open requests at month-end are counted across Within time/Breaches on the Monthly Site Statement is being confirmed by Col. Rathee.
=======
Pending: How still-open requests at month-end are counted across Within time/Breaches on the Monthly Site Statement is being confirmed by Col. Rathee.

---

## 9. Week 3 Change Request — Restated Hold-Exclusion View (Renewal Talks)
- Date raised:** 19 December 2026
- Response date:** 20 December 2026 (within two working days)

- Client request: One association agreed in renewal talks that time waiting for the resident will not count, provided it is evidenced. From January 2027, technicians will record hold start and end timestamps. For the past year, restate breaches for that one site assuming every request that ended on hold is excluded.
- Agreed scope (what changes in the workbook and dashboard):
  - Applies only to that one association; every other site's figures remain unchanged.
  - Excludes only requests that ended on hold (the only on-hold requests identifiable in the past year's exports).
  - Shown side by side with the official baseline figures in a separate restated view—it does not replace the baseline, which stays completely untouched.
  - Includes a reproducing SQL query so the client can verify the restated breach count against the baseline.
- Effort: Approximately 0.5 day (update `metrics/measures.py`, add a unit test, and display the side-by-side comparison on the dashboard and workbook).
- Risk & mandatory limitation note (must appear directly on the view itself):
  > Hold start and end timestamps are not recorded until January. Because of that, for the past year we can only identify requests that ended on hold; we cannot identify requests that went on hold earlier and later closed, and hold time for those other requests must not and will not be estimated. As a result, the restated breach figure is an incomplete historical view and should be used with this limitation note in the renewal talks.
- Status: Scope and risk **accepted** by the client (Col. Arvind Rathee (Retd.)). Pending written confirmation of the exact `SITE` name from the monthly files against the contract list before release.


## 10. Follow-up Client Clarifications (26 December 2026)

## Q: What are exact category names to exclude for amenity bookings and visitor passes?
Client:
> Amenity bookings and visitor passes are not excluded under our requirements. The only exclusion for the restated view is requests that ended on hold, at that one site.

(Note: This conflicts with BRD Section 5.2 and Business Rule 4, which state amenity bookings and visitor passes are excluded from every measure. Recorded here as-is pending final written alignment.)

## Q: Whether public holidays are excluded from Mon-Sat 9am - 6pm working hours?
Client:
> I have not set a public holiday exception, so the rule is Monday to Saturday, 9 am to 6 pm, for P2 and P3 at the four sites whose contracts say so. P1 runs on the clock at all times. I will check each of those four contracts for any holiday wording and confirm in writing. Until then, do not exclude holidays, but please flag any requests that fall on a public holiday so I can see their effect.

## Q: How month-end open requests are counted across "Within time/ Breaches"?
Client:
> Open requests at month end should appear as open backlog, not in "Within time" or "Breaches." An open request already past its time allowed at month end counts as a breach. The monthly statement format is the reference, so if it sets a different treatment, follow the format and tell me where it differs. I will confirm this in writing against the contract wording for each site.

### Q: Exact "SITE" name confirmation for the Week 3 restated hold-exclusion view?
Client:
> I will confirm the exact site name in writing, as it appears on that association's contract, so the filter matches the contract and the site column in the data. Please do not apply the restated view by guessing or shortening the name. If you need it before the December release, tell me the date and I will send it then.

## Q: Please get me this by tomorrow that is 27th December 2026.
Client:
> I will send the exact site name in writing by the end of tomorrow, 27 December 2026, as it appears on that association's contract. Until then, please keep the site as a setting you can change, not a hard-coded name. The restated view applies only to that one site.

>>>>>>> Stashed changes
