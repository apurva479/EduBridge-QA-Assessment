# Verification

The original 12-page EduBridge PDF was reviewed alongside the uploaded Python project and the implementation instructions. The reported 31 passed, 3 failed and 20 setup errors came from the request. The original ZIP included historical reports. The tables below record new execution separately.

## Environments

- Linux Python 3.12.16, Pytest 8.4.2 and Playwright Python 1.62.0.
- Firefox was installed by Playwright. The managed Chromium download returned HTTP 403, so Chromium used a separately installed headless Chrome binary.
- The public Moodle target was accessed with its published demo accounts. Public verification created no persistent test data.
- A disposable, dedicated Moodle 5.0.12 instance ran on PHP 8.4 and PostgreSQL 17. Moodle CLI installation, repeated provisioning, token retrieval and question-bank task execution were exercised. Docker Desktop/Compose startup and Windows/PyCharm execution were not available in this Linux executor. The Compose and Actions files were parsed and the container start script was syntax-checked.
- The live AI tests require an authorized provider key. Hosted Actions and external submission require the user's GitHub/recruiter accounts. They were not executed.

## Results

| Run | Observed result | Evidence |
| --- | --- | --- |
| Quality and collection | pip check, Ruff, Black and strict mypy passed. 54 tests collected. Chromium shard collection 7/6/8, with Firefox also partitioned. | [Quality](reports/quality/results.txt) |
| Offline regression | 23 passed with two workers, including 20 deterministic AI tests and three local Playwright HTTP contract checks. | [Pytest HTML](reports/offline/index.html), [Allure report](reports/offline-allure-html/index.html), [AI evaluation](reports/offline/ai-evaluation.md) |
| Public Chromium UI | 10 access cases passed in the full attempt and all 10 passed again with the exact login-rejection assertion. The 11 mutation scenarios stopped at restricted-service setup. | [Full attempt](reports/public-chromium/index.html), [access recheck](reports/public-chromium-access/index.html) |
| Public Firefox UI | Early full attempt recorded 7 passes, 3 profile failures and 11 restricted-service setup errors. After the profile fallback, a fresh Firefox access run passed all 10 cases. | [Initial attempt](reports/public-firefox-initial/index.html), [access recheck](reports/public-firefox-access/index.html) |
| Public API | Student-token flow and three contract cases passed. Nine real integration checks stopped at service setup with HTTP 200 `servicenotavailable`. | [Public API](reports/public-api/index.html) |
| Dedicated API core | 11 passed, two UI-seeded API scenarios deselected for this targeted run. A separate recheck passed the PDF's full-name boundary on Moodle 5.0.12. | [Dedicated API core](reports/local-api-core/index.html) |
| Dedicated Newman | Seven real requests and 21 assertions passed, including deletion and readback. | [Newman XML](reports/newman-moodle/newman.xml) |
| Public Newman | The token request received HTTP 200 and `servicenotavailable`. Two assertions failed, and dependent requests stopped. | [Public Newman XML](reports/newman-sandbox/newman.xml) |
| Newman wiring check | Seven requests and 21 assertions passed against the local REST test double. | [Loopback wiring XML](reports/newman-local/newman.xml) |
| Failed-test and diagnostic evidence | Three original AI defects have actual before-fix assertions. The anonymous Firefox login had zero axe violations. The anonymous negative-login screenshot and trace contain no authenticated state. | [Defects](reports/defects-before-fix/index.html), [Browser evidence](reports/login-evidence/README.md) |

## Dedicated browser evidence

The upload includes the full runs and the targeted rechecks separately. Browser code moved forward between these runs.

| Run | Observed outcome | Evidence |
| --- | --- | --- |
| Latest completed Chromium regression | 53 passed, one accessibility failure. Axe flagged an unnamed TinyMCE word-count button while the submission editor was initializing. | [Full run](reports/chromium-complete/index.html) |
| Latest completed Firefox UI and API run | 33 passed, one quiz-creation timeout while opening the second question type. A later full Firefox attempt was interrupted and has no final total. | [Full run](reports/firefox-release/index.html) |
| Quiz rechecks after the chooser initialization fix | Both quiz cases passed on each browser. | [Chromium](reports/chromium-quiz/index.html), [Firefox](reports/firefox-quiz/index.html) |
| Accessibility rechecks after waiting for the editor to initialize | One pass on Chromium and one on Firefox. New critical findings still fail the test. | [Chromium](reports/chromium-a11y/index.html), [Firefox](reports/firefox-a11y/index.html) |
| Other targeted rechecks | Chromium announcement and Firefox logout and grading each passed after their locator or navigation changes. | [Announcement](reports/chromium-announcement/index.html), [Logout](reports/firefox-logout/index.html), [Grading](reports/firefox-grading/index.html) |

## Changes and rationale

| Files | Change |
| --- | --- |
| `components/moodle.py`, `pages/login.py`, `tests/ui/test_access.py` | Scope Profile and logout to rendered Moodle destinations, wait for login navigation and verify profile identity. Assert the exact configured rejection message. |
| `pages/course.py`, `pages/assignment.py`, `tests/ui/test_journeys.py` | Handle editing tours, Boost dropdown initialization, scoped assignment validation, participant selection, TinyMCE synchronization, quiz menus, completion, announcements and grading controls. |
| `tools/provision.php`, `compose.yaml`, `docker/Dockerfile`, `docker/start.sh`, `.dockerignore` | Pin a dedicated Moodle source revision, provide a loopback Compose stack, configure mobile REST through Moodle's setting, precreate the authorized admin token, seed role users and run initial Moodle tasks. |
| `fixtures/moodle.py`, `fixtures/browser.py`, `utils/settings.py`, `.env.example` | Verify the service account and REST function allowlist before mutations, close failed login contexts, document optional configuration and suppress the token in the settings representation. |
| `api/models.py`, `data/factory.py`, `tests/api/test_moodle.py`, `postman/moodle.postman_collection.json` | Support Moodle's deletion warnings payload, verify cleanup, use the documented unenrolment parameters, check a real function outside the allowlist, and verify the full-name limit for the target release. |
| `requirements.txt` | Pin supported Pytest 8.4 and install the Starlette TestClient httpx2 transport. Local checks no longer report the two dependency deprecation warnings. |
| `.github/workflows/assessment.yml`, `utils/reports.py` | Check dependencies, run configured Newman before the sharded browser jobs, add the AI category report and keep workflow variables and secrets environment-driven. |
| `README.md`, `COVERAGE.md`, `REQUIREMENTS_TRACEABILITY.md`, `DEBUGGING.md`, `TEST_STRATEGY.md`, `VERIFICATION.md`, `INTERVIEW.md`, `bugs/` | Reconcile requirements, document Win/CI commands, distinguish contemporary results from supplied historical bug evidence and record limitations. |

The interrupted disposable run left two courses. Both were removed through the Moodle REST client and verified absent by lookup. The dedicated database then had zero active QA users and zero QA courses.

The public sandbox resets hourly. If a token becomes invalid, the fixture reports it and active fixture cleanup may fail because the entities or credentials have already disappeared. Reprovision a dedicated site and start a fresh run. The Python client avoids automatic retries for mutations with an uncertain result.

Every collected test has a passing observation across the completed runs and targeted rechecks. The package preserves the differing run outcomes and makes no claim of a single all-green cross-browser run.

Open [the merged report](reports/index.html) for per-test outcomes and links. Use the original bug reports for the pre-fix assistant regressions and the fresh offline run for their current results.
