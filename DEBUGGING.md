# F1. Debugging the flaky assignment submission

| Problem | Correction |
| --- | --- |
| Hard-coded Moodle host | Read the target from settings. |
| Hard-coded account name | Create and enrol a unique account for the independent workflow. |
| Plaintext password | Supply base role secrets by environment and generate passwords for disposable users. |
| Login mixed with the assignment behavior | Use the role fixture to prepare storage state. |
| Shared student submission state | Give each test its own course and learner. |
| Fixed five-second delay | Assert the dashboard URL and main landmark. |
| No post-login identity/readiness check | Assert the dashboard and verify identity in access coverage. |
| First course ordered by UI | Create and retain a course ID. |
| Broad assignment XPath | Navigate to the specific fixture's activity ID. |
| Raw locator syntax for submit control | Use its accessible button role and name. |
| Any iframe | Target the editor frame and document the attribute fallback. |
| One-shot status text | Assert on a retrying status-cell locator. |
| No preparation of course, enrolment or submission mode | Own fixture setup and configure online text. |
| No cleanup or reset handling | Delete and verify generated entities, surface invalid token and reset examples. |
| No diagnostic context | Produce trace, screenshot, video and per-attempt reports. |

## Corrected implementation

`tests/ui/test_journeys.py::test_student_submits` is the runnable replacement. The classroom fixture creates an isolated course and learner via the API. The assignment fixture enrols that learner and uses the teacher's context to create the online-text activity. The student role obtains storage state and opens a fresh context. The test opens the known activity, uses the assignment page object's editor and asserts **Submitted for grading**. Finalizers delete and look up the test records. The public Moodle REST endpoints exposed for this assignment do not seed the activity itself, so the fixture uses the teacher UI for that step.

## Diagnose in CI

1. Read the CI HTML report and compare browser, attempt, shard, timestamps and setup phase.
2. Open the first failure's trace. Check network outcomes, console errors, snapshots before and after the action, and the exact resolved locator.
3. Verify role, course and activity identifiers. Watch for the reset invalidating a token or removing the test course.
4. Run the node ID with the same browser and environment. If independent runs pass, compare worker count and fixture ownership. Repeat under parallel load.
5. Fix the actual dependency or locator, rerun the target and relevant suite, and retain the evidence for the failure report.

## Findings from the uploaded framework

- The role login test depended on the Profile ARIA role and on the dropdown expanding. The Firefox sandbox run showed that the server had rendered the menu without expanding it. The profile component now uses the rendered URL and still checks both destination and identity.
- A missing service and a permission to mint a token are separate Moodle checks. The sandbox returned `servicenotavailable`. The dedicated instance reproduced `cannotcreatetoken` until the CLI created a token using Moodle's administrator-side API.
- Moodle 5 course deletion returned a warnings object. The original void schema raised a teardown error even after a successful deletion. The client validates the warnings shape, checks for unexpected warnings and still verifies deletion by lookup.
- Fresh Moodle instances could display editing tours over controls and queue question-bank migration tasks. The local bootstrap disables onboarding tours for repeatable automated testing and drains the existing task queue before the web server starts.
- Moodle reported no newly enrolled users when the role form was submitted before the requested user was committed to its hidden selection. The participant page object checks that selection, sets the student role and asserts the resulting participant row.
