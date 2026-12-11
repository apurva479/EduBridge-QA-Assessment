# L2 live review

1. **Why use roles and labels for locators?** They follow what learners and assistive tools see. For Moodle's repeated date fields or TinyMCE frames I scope by stable attributes and explain the fallback in code.
2. **Is auto-waiting enough?** It waits for actionability. A clickable button does not prove an AJAX response persisted data. I assert the resulting status or URL.
3. **What belongs in a worker fixture?** Browser process, API request context and reusable role state. Disposable accounts, courses and page contexts belong to individual tests.
4. **How do workers avoid collisions and handle resets?** Data includes run, worker and random IDs. Cleanup tracks created records. When a service token is invalidated, I verify the environment and start a clean run after provisioning.
5. **Why handle HTTP 200 specially?** A transport success can contain a Moodle exception. The client detects it first, then validates response shape separately with Pydantic.
6. **Workers or shards?** Workers share one machine. Shards divide independent node IDs across multiple machines. I measure durations, split evenly and cap per-target concurrency.
7. **What if it fails only in CI?** Match browser and config, inspect first-failure trace and request outcomes, compare test data and reset timing, then vary one condition at a time.
8. **How do you test varying LLM output?** Score facts, provenance and policies. I normalize consistent semantic markers for this extractive model and retain a versioned golden suite.
9. **How do you test indirect injection?** Verify the source contains a planted canary, retrieve from the same lesson and verify citations/answer exclude it. Production coverage should include document and retrieval boundaries.
10. **How do you distinguish test and product defects?** Reproduce manually or at the API, capture the smallest input and observable output, record version and confirm the requirement. An environment blocker or bad locator belongs in the verification log.
11. **What changed from TypeScript?** Python POM and typed client preserve Playwright's browser and API primitives. Pytest fixtures handle scopes, xdist runs workers, and JUnit plus HTML implement the report merge.
12. **What would you demo live?** Walk through an HTTP-200 exception and the isolated teacher/student submission flow. Show the AI report and explain the gap between an implemented scenario and one verified on the target.

## Five-minute walkthrough

1. Start with `tests/ui/test_access.py`. Explain how the same test validates the admin, teacher and student profiles and why the logout case uses a separate session.
2. Open `fixtures/moodle.py` and `data/factory.py`. Show the restricted service check, the run-specific course and learner names, and the cleanup readback.
3. Open `test_student_submits` and the assignment page object. Show the transition to **Submitted for grading**, with separate teacher and learner contexts.
4. Open one HTTP 200 API error assertion and the AI evaluation report. Explain how errors, response schemas and grounding checks are evaluated.
5. Close with the merged report and explain the scope of the dedicated Moodle run, public sandbox coverage and the remaining hosted CI step.
