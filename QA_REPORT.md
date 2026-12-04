# MASAR AI — Quality Assurance Report

**Release:** 2.5.4 — Motivational in-app notifications  
**QA date:** 2026-12-04  
**Automated test command:** `python -m pytest -q`  
**Automated test result:** `99 passed`

## Release checks

| Check | Result | Evidence |
|---|---|---|
| Python syntax compilation | PASS | Application, assistant, matching, validation, catalog, and workspace modules compile successfully. |
| Automated test suite | PASS | 99 tests passed, including notification-history and workspace-restore cases. |
| 100-point average validation | PASS | Tests cover 95, 87.5, 72, 0 and 100; negative, above-100, non-numeric, NaN and infinite values are rejected. |
| GPA matching | PASS | Tests confirm direct comparisons for 95, 87.5 and 72 against 100-point scholarship thresholds, with no conversion. |
| Legacy GPA handling | PASS | Existing 4.0-scale scholarship records remain unchanged; different scales produce `Needs Information`. Old student-profile values are cleared for re-entry rather than relabeled. |
| Catalog integrity | PASS | 40 unique schema-valid records: 20 preserved original records and 20 new 100-point synthetic records. |
| Scholarship trust labels | PASS WITH DEMO LIMITS | All 40 records are marked `Demo`; 0 application links are treated as verified. |
| In-app notification logic | PASS | Tests cover event deduplication, unread counts, mark-all-read, bounded history and sanitization of restored content. |
| Profile/journey encouragement events | PASS BY CODE REVIEW | Profile completion milestones (25/50/75/100), task-completion notices and journey progress milestones (20/40/60/80/100) are wired to observed session events. |
| Notification center and workspace backup | PASS BY CODE REVIEW + UNIT TESTS | Sidebar popover lists recent notices, unread count, mark-all-read and clear actions; workspace JSON exports/restores sanitized notice history. |
| External/mobile push notifications | NOT IMPLEMENTED | Notices are generated inside the active Streamlit session. No push service, background scheduler, user account, or device-token registration exists. |
| Profile wizard UX | PASS BY CODE REVIEW | Six steps, inline help, required/optional labels, progress display, stable widget keys, and session persistence on edits/navigation are implemented. |
| In-app and browser navigation | PASS BY CODE REVIEW | Page-history stack, query-parameter synchronization, browser Back/Forward handling, and conditional in-app Back button are implemented. |
| Local assistant import | PASS | Fixed a pre-existing syntax error that blocked Python import and test collection. |
| Streamlit browser launch | NOT RUN | Streamlit is not installed in this build environment. |
| Live browser Back/Forward | NOT RUN | Requires a running Streamlit app in a browser. |
| Phone/tablet interaction test | NOT RUN | Requires a real device or responsive browser session after deployment. |

## Notification behavior

MASAR creates bilingual in-app notifications when a profile reaches 25%, 50%, 75% or 100% completion; when a profile is saved and matching results are ready; when a scholarship is saved, at least two scholarships are selected for comparison, or an application status changes; and when journey tasks/progress milestones are completed. Event keys prevent duplicates across normal Streamlit reruns. The sidebar notification center shows up to 20 recent notices, an unread counter, and mark-all-read/clear controls. Workspace backups preserve sanitized notification history. Notifications do not reach the phone while the app is closed and are not browser push notifications.

## GPA and matching behavior

The student profile accepts a direct numeric average from 0 to 100, including decimal values. No student-facing scale selector remains. `validation.py` rejects non-numeric, non-finite and out-of-range values. The matching engine compares values directly only when the student and scholarship record use the same normalized basis.

The original records `M001`–`M020` were preserved with their 4.0 minima. New records `M021`–`M040` use explicitly authored 100-point minimums. Since there is no verified conversion source for the original records, those scholarship GPA checks remain **Needs Information** for a 100-point student profile. No conversion has been guessed or applied.

## Data and product boundaries

- All 40 scholarships are synthetic demonstration records and must not be used as real application opportunities.
- All catalog records remain marked `Demo`; `example.org` placeholder links are blocked from display as official verified application links.
- The catalog audit found one original record with an unspecified language test/minimum and blank `last_updated` values across the synthetic dataset. These fields remain explicitly unknown rather than being invented.
- The assistant is a bilingual local retrieval-and-rules component, not an unrestricted generative model. It does not call an external AI provider.
- No login, authentication, persistent per-user database, account deletion workflow, or multi-user data isolation layer is implemented.
- Profile, favorites, comparison choices, assistant chat, journey progress and in-app notifications remain in Streamlit session state and may be lost if the session resets. Users can export a JSON workspace backup that includes notification history.
- MASAR does not submit applications or verify admission outcomes or deadlines.

## Release recommendation

The source and automated logic checks pass. Before presenting the release as fully browser-tested, run the app locally or deploy the demo and manually test page navigation, browser Back/Forward, mobile layout, profile-step persistence, and scholarship interactions on a real browser/device. Do not collect sensitive student records or present the synthetic catalog as verified opportunities.
