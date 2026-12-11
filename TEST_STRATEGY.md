# F2. Test strategy

| Layer | Coverage and rationale |
| --- | --- |
| Unit and wire contract | Validate response structure, HTTP-200 exception mapping and deterministic AI rules close to the code. The local fake validates transport behavior independent of Moodle. |
| Moodle API | Cover permission, input validation, creation, content and enrolment lifecycles where failures are easy to isolate. |
| Browser | Cover teacher and student activities, role separation, grade feedback and UI accessibility on Chromium and Firefox. |
| AI | Validate factual coverage, citations, refusals, session isolation and latency at the HTTP boundary. Keep live verification separate from deterministic mock CI. |

| Technique | Application |
| --- | --- |
| Equivalence partitioning | Valid, unknown, invalid and empty login credentials. Known and unknown lesson topics. |
| Boundary-value analysis | Course-name limit and adjacent value. Verify database/version behavior against the target. |
| Decision table | Authorized admin service and enrolled student get allowed outcomes. A non-enrolled student is denied. A matching course topic yields cited content unless the request asks for restricted material. |
| State transitions | Assignment starts unsubmitted, rejects blank input, moves to submitted after valid input, and displays grade plus feedback after teacher grading. Enrolment is created and revoked. |

Run login, logout, course CRUD, authorized enrollment, assignment submission, feedback and core assistant grounding first after provisioning. In nightly regression widen to both browsers, all browser paths, permissions, negative and accessibility checks. Give highest priority to access isolation and the correctness of submissions and results.

Test data is uniquely scoped to execution, worker and test. Maintain two independent contexts for a two-role workflow. Delete only generated records and verify absence through Moodle. Tests running across an hourly reset report authorization and fixture failures. Verify reset independently if possible and reprovision, then rerun from clean state. Shards partition test node IDs and workers use isolated data. Avoid overloading a public environment by limiting workers; run the full CI matrix on a dedicated target.

Exclude load testing against the public demo, exhaustive browser permutations, third-party notification delivery, visual pixel diffs and real learner data. Axe checks automated rules. Keyboard and screen-reader behavior still call for manual verification. AI live testing uses the approved model and corpus with no sensitive data, and comparisons focus on grounded evidence over prose variation.

## Execution gates

Use local mock AI and API contract checks on every change. Run the real Moodle suite and Newman on a dedicated instance with the restricted service provisioned. A sandbox login pass covers authentication only. Promote a run to cross-browser evidence after reviewing each browser's independent results and the provisioning and cleanup outcomes. Use the release report to distinguish a Moodle response difference, a locator failure and a setup error. When an environment resets mid-run, rebuild disposable fixtures and start a new report.
