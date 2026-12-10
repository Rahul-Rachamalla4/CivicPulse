# Client Questions and Answers — Aravali Estates (CivicPulse Phase 1)

**Client Contact:** Col. Arvind Rathee (Retd.), Head of Contracts, Aravali Estates Facility Services Private Limited  
**Submitted by:** Pranali  
**Date:** 2026-12-10  


### 1. Category-to-Priority Mapping & Exclusions (Section 5.2, 7.5, 15)

**Question:**  
Which exact categories map to P1, P2, P3 and which exact names identify excluded amenity bookings and visitor passes?

**Follow-up Question:**  
Please share the exact category list for P1, P2, P3 plus the exact names to exclude for amenity bookings and visitor passes.

**Client Answer:**  
> "The priority mapping is fixed by category, not by the priority."  
> "P1 is lift, flooding, power failure and fire alarm. P2 is plumbing, electrical and intercom. P3 is carpentry, painting, pest control and everything else. Ignore the priority that was entered on each request."  
> "I have not confirmed the exact names to exclude for amenity bookings and visitor passes... I will check these with Col. Arvind Rathee (Retd.) and come back to you."


### 2. Working Hours Definition (Section 7.5, 15)

**Question:**  
For working hours sites, what are the daily start/end times and how are Sundays and public holidays treated?

**Follow-up Question:**  
Are public holidays excluded from the Mon-Sat 9am-6pm working hours?

**Client Answer:**  
> "Working hours for P2 and P3 are 9 am to 6." *(Monday to Saturday working week).*  
> "I have not confirmed... whether public holidays are excluded from the 9 am to 6 pm working hours. I will check these with Col. Arvind Rathee (Retd.) and come back to you."


### 3. Measuring "On Hold" Time (Section 7.6, 15)

**Question:**  
Since the files only show current status (ON HOLD) without hold start/end timestamps, how should we measure or treat hold time for breach reporting?

**Client Answer:**  
> "Only requests whose current status is ON HOLD can be identified, so please show those separately as on hold. Do not estimate hold time for the other requests, and do not deduct any hold period from their time to close. Breach figures should state how many on-hold requests are included."


### 4. Shift-End Completion Entries (Section 3, 7.4, 15)

**Question:**  
Since technicians often close tickets at shift end, should we use COMPLETED_ON as for SLA and penalties, or apply an adjustment rule?

**Client Answer:**  
> "Use the recorded COMPLETED_ON time as it stands. Technicians close the day's work at 6 pm, so please flag any request completed between 5:45 and 6:15 pm. Show the breach figures both with and without those flagged requests."


### 5. Emergency (P1) Response Reporting (Section 7.5, 15)

**Question:**  
Since exports lack response timestamps, how should P1 emergency response compliance be reported in Release 1.0?

**Client Answer:**  
> "Emergency response cannot be measured from our current files, so please report P1 completion only and state plainly that response time is not recorded. I will start recording response time from January. Please do not estimate or infer a response figure from other timestamps."


### 6. June 2026 Timestamp Shift (Section 8, 15)

**Question:**  
Timestamps in the June 2026 file appear shifted compared to other months. Can Neha's team confirm the cause so we apply the right fix?

**Client Answer:**  
> "The June export came from the system after its June upgrade, and that export is in UTC. Add five and a half hours to the June timestamps to bring them to local time. I can't speak for Neha's team on the technical cause, so please confirm the fix with them. Please apply the same correction to every June timestamp, and state in the report that it was applied."


### 7. Duplicate REQ_NO Rows, Mid-Year Sites & Unallocated Sites (Section 3.1, 8, 11)

**Question:**  
For duplicate REQ_NO rows (logged via app and phone), which row's timestamps and status take precedence? Also what are the start dates for the two mid-year sites and do "Unallocated" site rows carry zero penalty?

**Follow-up Proposal (Duplicates):**  
For duplicates logged via app and phone, we propose keeping the earliest RAISED_ON, latest COMPLETED_ON (if closed) and "COMPLETED" status over "OPEN" / "ON HOLD"?

**Client Answer:**  
> **Mid-Year Sites:** "Two sites joined in March 2026. Their contracts give a one-month grace from start."  
> **Unallocated Sites:** "I have not yet confirmed whether 'Unallocated' rows carry any penalty, so please show them separately and do not charge them to any site until I reply."  
> **Duplicate REQ_NO Rows:** "A resident who raises the same request on the app and by phone is one job, so it should count once in the figures."  
> "Earliest RAISED ON and COMPLETED over OPEN or ON HOLD are acceptable. I cannot accept the latest COMPLETED_ON, though. Use the earliest completion time, because that is when the work was actually done, and a later duplicate entry should not extend the time to close."


### 8. Monthly Site Statement & Weekly Report Cut-Off Rules (Section 7.7, 9)

**Question:**  
On the Monthly site statement, how are month end open requests counted across "Within time/ Breaches", and does the monthly penalty cap apply to the combined P1-P3 total? Also which day/time marks "Week ending" for the weekly report?

**Client Answer:**  
> **Monthly Penalty Cap:** "The monthly penalty cap is set per site contract, at 5 or 10 per cent of that site's monthly fee. It applies to the site's total penalty for the month, so please calculate it per site, not per priority."  
> **Weekly Cut-Off:** "The weekly report should end on Saturday at 6 pm, the close of our Monday to Saturday working week. Please use that same cut-off for the week's figures, so Sunday work falls into the following week."  
> **Pending (Month-End Open Requests):** "I have not confirmed... how still-open requests are counted at month end... I will check these with Col. Arvind Rathee (Retd.) and come back to you."