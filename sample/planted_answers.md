# Planted answers

as_of_date = 2026-12-01. stall_days_n = 7. Board rows = 100.

Rank: urgency (1 first), then days stalled (more first), then candidate_id.
Same urgency and same days: STALL-01 then STALL-06 (42 days, Interview); STALL-02 then STALL-07 (21 days, Offer).
STALL-13 is 7 days (exactly N) and is a stall.
STALL-20 (Screen, 80 days) and STALL-29 (Applied, 90 days) have more days than every Interview and Offer. Urgency ranks them later.

## Follow-up (must appear, this order)

| rank | candidate_id | stage | days_stalled | recommended_action |
|---|---|---|---|---|
| 1 | STALL-01 | Interview | 42 | Send the pending slot or the pending feedback. |
| 2 | STALL-06 | Interview | 42 | Send the pending slot or the pending feedback. |
| 3 | STALL-08 | Interview | 35 | Send the pending slot or the pending feedback. |
| 4 | STALL-09 | Interview | 30 | Send the pending slot or the pending feedback. |
| 5 | STALL-14 | Offer | 28 | Ask for a decision date. |
| 6 | STALL-02 | Offer | 21 | Ask for a decision date. |
| 7 | STALL-07 | Offer | 21 | Ask for a decision date. |
| 8 | STALL-10 | Interview | 20 | Send the pending slot or the pending feedback. |
| 9 | STALL-15 | Offer | 18 | Ask for a decision date. |
| 10 | STALL-16 | Offer | 16 | Ask for a decision date. |
| 11 | STALL-11 | Interview | 14 | Send the pending slot or the pending feedback. |
| 12 | STALL-17 | Offer | 12 | Ask for a decision date. |
| 13 | STALL-12 | Interview | 10 | Send the pending slot or the pending feedback. |
| 14 | STALL-18 | Offer | 9 | Ask for a decision date. |
| 15 | STALL-19 | Offer | 8 | Ask for a decision date. |
| 16 | STALL-13 | Interview | 7 | Send the pending slot or the pending feedback. |
| 17 | STALL-20 | Screen | 80 | Offer two times for a call. |
| 18 | STALL-21 | Screen | 50 | Offer two times for a call. |
| 19 | STALL-22 | Screen | 40 | Offer two times for a call. |
| 20 | STALL-03 | Screen | 30 | Offer two times for a call. |
| 21 | STALL-23 | Screen | 25 | Offer two times for a call. |
| 22 | STALL-24 | Screen | 15 | Offer two times for a call. |
| 23 | STALL-25 | Screen | 12 | Offer two times for a call. |
| 24 | STALL-26 | Screen | 11 | Offer two times for a call. |
| 25 | STALL-27 | Screen | 9 | Offer two times for a call. |
| 26 | STALL-28 | Screen | 8 | Offer two times for a call. |
| 27 | STALL-29 | Applied | 90 | Ask if the candidate is still interested. |
| 28 | STALL-30 | Applied | 70 | Ask if the candidate is still interested. |
| 29 | STALL-04 | Applied | 61 | Ask if the candidate is still interested. |
| 30 | STALL-31 | Applied | 55 | Ask if the candidate is still interested. |
| 31 | STALL-32 | Applied | 40 | Ask if the candidate is still interested. |
| 32 | STALL-33 | Applied | 33 | Ask if the candidate is still interested. |
| 33 | STALL-34 | Applied | 22 | Ask if the candidate is still interested. |
| 34 | STALL-35 | Applied | 19 | Ask if the candidate is still interested. |
| 35 | STALL-05 | Applied | 16 | Ask if the candidate is still interested. |
| 36 | STALL-36 | Applied | 13 | Ask if the candidate is still interested. |
| 37 | STALL-37 | Applied | 10 | Ask if the candidate is still interested. |
| 38 | STALL-38 | Applied | 8 | Ask if the candidate is still interested. |

send_check is empty. The tool does not send.

## Must not appear on Follow-up

| candidate_id | why |
|---|---|
| RECENT-01 | 3 days stalled |
| RECENT-02 | 1 day stalled |
| RECENT-03 | 5 days stalled |
| TERM-hired | terminal stage |
| TERM-rejected | terminal stage |
| TERM-withdrawn | terminal stage |
| ERR-baddate | last-move date is not a date (n/a) |
| ERR-unknown | stage `not a fit` is unknown |
| RECENT-04 | 1 day stalled |
| RECENT-05 | 2 days stalled |
| RECENT-06 | 3 days stalled |
| RECENT-07 | 4 days stalled |
| RECENT-08 | 5 days stalled |
| RECENT-09 | 6 days stalled |
| RECENT-10 | 1 day stalled |
| RECENT-11 | 2 days stalled |
| RECENT-12 | 3 days stalled |
| RECENT-13 | 4 days stalled |
| RECENT-14 | 5 days stalled |
| RECENT-15 | 6 days stalled |
| RECENT-16 | 1 day stalled |
| RECENT-17 | 2 days stalled |
| RECENT-18 | 3 days stalled |
| RECENT-19 | 4 days stalled |
| RECENT-20 | 5 days stalled |
| RECENT-21 | 6 days stalled |
| RECENT-22 | 1 day stalled |
| RECENT-23 | 2 days stalled |
| TERM-hired-02 | terminal stage |
| TERM-hired-03 | terminal stage |
| TERM-hired-04 | terminal stage |
| TERM-hired-05 | terminal stage |
| TERM-hired-06 | terminal stage |
| TERM-hired-07 | terminal stage |
| TERM-hired-08 | terminal stage |
| TERM-rejected-02 | terminal stage |
| TERM-rejected-03 | terminal stage |
| TERM-rejected-04 | terminal stage |
| TERM-rejected-05 | terminal stage |
| TERM-rejected-06 | terminal stage |
| TERM-rejected-07 | terminal stage |
| TERM-rejected-08 | terminal stage |
| TERM-withdrawn-02 | terminal stage |
| TERM-withdrawn-03 | terminal stage |
| TERM-withdrawn-04 | terminal stage |
| TERM-withdrawn-05 | terminal stage |
| TERM-withdrawn-06 | terminal stage |
| TERM-withdrawn-07 | terminal stage |
| ERR-baddate-02 | last-move date is not a date (n/a) |
| ERR-baddate-03 | last-move date is not a date (n/a) |
| ERR-baddate-04 | last-move date is not a date (n/a) |
| ERR-baddate-05 | last-move date is not a date (blank) |
| ERR-baddate-06 | last-move date is not a date (blank) |
| ERR-baddate-07 | last-move date is not a date (blank) |
| ERR-baddate-08 | last-move date is not a date (blank) |
| ERR-unknown-02 | stage `not a fit` is unknown |
| ERR-unknown-03 | stage `not a fit` is unknown |
| ERR-unknown-04 | stage `not a fit` is unknown |
| ERR-unknown-05 | stage `not a fit` is unknown |
| ERR-unknown-06 | stage `not a fit` is unknown |
| ERR-unknown-07 | stage `not a fit` is unknown |
| ERR-unknown-08 | stage `not a fit` is unknown |

False flags if any of these 62 ids appear on Follow-up.

## Data errors on Config (must appear)

| candidate_id | reason |
|---|---|
| ERR-baddate | last-move date missing or not a date |
| ERR-unknown | unknown stage |
| ERR-baddate-02 | last-move date missing or not a date |
| ERR-baddate-03 | last-move date missing or not a date |
| ERR-baddate-04 | last-move date missing or not a date |
| ERR-baddate-05 | last-move date missing or not a date |
| ERR-baddate-06 | last-move date missing or not a date |
| ERR-baddate-07 | last-move date missing or not a date |
| ERR-baddate-08 | last-move date missing or not a date |
| ERR-unknown-02 | unknown stage |
| ERR-unknown-03 | unknown stage |
| ERR-unknown-04 | unknown stage |
| ERR-unknown-05 | unknown stage |
| ERR-unknown-06 | unknown stage |
| ERR-unknown-07 | unknown stage |
| ERR-unknown-08 | unknown stage |
