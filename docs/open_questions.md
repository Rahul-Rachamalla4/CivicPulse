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

Pending: How still-open requests at month-end are counted across Within time/Breaches on the Monthly Site Statement is being confirmed by Col. Rathee.