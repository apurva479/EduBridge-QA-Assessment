# EduBridge senior QA automation assessment

Python 3.12, Playwright for Python, Pytest and Pydantic. The assessment specifies strict TypeScript. This submission uses Python in its place with strict mypy, Ruff and Black. Playwright Python provides browser control and APIRequestContext. Postman sandbox assertions and axe-core use JavaScript through their native interfaces. Neither runs the browser automation suite.

## Open and run

Extract the ZIP and open the **Assessment** directory in PyCharm as an existing project. Select the virtual environment's interpreter after setup. The unpacked directory already contains all project files.

PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium firefox
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m pytest tests/ai
```

Linux/macOS

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium firefox
cp .env.example .env
python -m pytest tests/ai
```

On Linux without browser libraries use `python -m playwright install --with-deps chromium firefox`. WebKit can be installed and selected separately. Install `axe-core` with `npm install --no-save --no-package-lock axe-core@4.10.3` or point `AXE_SCRIPT` at an existing axe-core bundle. Node is required only for Newman and installing the axe bundle.

| Command | Scope |
| --- | --- |
| `python -m pytest tests/ai` | Offline mock AI, no provider secret |
| `python -m pytest tests/api/test_client_contract.py` | Local HTTP contract with a fake Moodle server |
| `python -m pytest tests/api` | Moodle plus local HTTP checks |
| `python -m pytest tests/ui --browser chromium --browser firefox -n 2` | Cross-browser UI |
| `python -m pytest tests/ui --browser firefox -m "smoke or a11y"` | Selected markers |
| `python -m pytest --collect-only -q` | Inventory |
| `ruff check . && black --check . && mypy .` | Quality checks |
| `python -m uvicorn ai.service:app --port 8000` | Assistant over HTTP at `POST /ask` |

Add `--html=reports/run.html --self-contained-html --alluredir=reports/allure` for results. Add `--tracing retain-on-failure --screenshot only-on-failure --video retain-on-failure` for browser evidence. Open a trace with `python -m playwright show-trace path/to/trace.zip`. Keep authentication traces private: browser snapshots can contain session material. Local runs have zero retries. CI selectively reruns Playwright timeouts up to twice. The Python plugin captures traces on initial failures and retry failures. `utils.reports` creates a merged HTML index and XML from JUnit shards, replacing TypeScript blob merging.

## Moodle configuration

### Dedicated Moodle on Windows

Use Docker Desktop with Linux containers. After installing Python dependencies and both browsers, configure the project from PowerShell.

```powershell
Copy-Item .env.example .env  # First-time setup only
notepad .env
```

Set `MOODLE_URL=http://localhost:8080`. Set distinct strong passwords for `MOODLE_DB_PASSWORD`, `MOODLE_ADMIN_PASSWORD`, `MOODLE_TEACHER_PASSWORD`, and `MOODLE_STUDENT_PASSWORD`. Use single quotes around values containing Compose interpolation characters such as dollar signs. Leave `MOODLE_ADMIN_TOKEN` empty to generate a token through the authorized service. Keep the default service name, category ID and role IDs for a clean stack.

```powershell
docker compose up --build --wait --wait-timeout 300
docker compose ps
npm install --no-save --no-package-lock axe-core@4.10.3 newman@6.2.1
$python = ".\.venv\Scripts\python.exe"
& $python -m pip check
& $python -m pytest tests/ui tests/api --browser chromium -n 2 --html=reports/chromium/index.html --self-contained-html --alluredir=reports/chromium/allure --junitxml=reports/chromium/junit.xml
& $python -m pytest tests/ui tests/api --browser firefox -n 2 --html=reports/firefox/index.html --self-contained-html --alluredir=reports/firefox/allure --junitxml=reports/firefox/junit.xml
$env:AI_MODE = "mock"
$env:EDU_REPORT_DIR = "reports/offline"
& $python -m pytest tests/ai -n 2 --html=reports/offline/index.html --self-contained-html --alluredir=reports/offline/allure --junitxml=reports/offline/junit.xml
& $python -m utils.ai_report reports/offline
Remove-Item Env:EDU_REPORT_DIR
& $python -m utils.newman
& $python -m utils.reports reports
```

The stack publishes only to loopback. It installs Moodle with PostgreSQL and runs the CLI setup on every start. The setup creates the teacher and student on first run, enables completion and REST, and authorizes the administrator for an explicit allowlist of service functions. The baseline teacher receives the editing teacher role only in courses created by the factory. Baseline accounts and the database persist across restarts. First-install passwords remain in effect for existing accounts and database volumes. Change those credentials through the relevant admin tools if you need to rotate them.

Run `docker compose logs --tail 100 moodle db` if startup fails. After testing, `docker compose down` stops the stack and preserves the volumes.

### Public sandbox or a privately managed Moodle

For public smoke testing, use the demo credentials published on the sandbox login page and run `python -m pytest tests/ui/test_access.py --browser chromium`. The shared site resets hourly. Run small smoke batches near the start of an hour. The public sandbox returned `servicenotavailable` for `edubridge_qa` during verification. The full suite needs a dedicated target.

On a privately managed Moodle, copy `tools/provision.php` to the Moodle root as `local/eduqa_provision.php` and run it with the web server's CLI account. Set the base URL, role credentials, service, category and role IDs in `.env`. Set the name assertions through `MOODLE_*_DISPLAY_NAME` if the instance uses other names. Set `MOODLE_INVALID_LOGIN_TEXT` for a custom theme or locale. The full-name boundary defaults to 1333 characters on Moodle 5 and 254 on Moodle 4.5, and can be overridden by `MOODLE_COURSE_FULLNAME_MAX` if the target schema differs. A pre-generated token can be supplied in `MOODLE_ADMIN_TOKEN` when its owner and allowed functions match. Set `MOODLE_PROXY` only when your network requires an explicit Playwright proxy.


`fixtures/` owns per-worker API resources. The function-scoped Python factory registers a compensating delete immediately after creation. It deletes in reverse order and verifies each deletion by lookup. Names include run ID, worker and random suffix. An invalid token emits a reset/configuration hint. If reset occurs mid-run, mark the attempt inconclusive and re-run after provisioning. Avoid automatic mutation retries since a timeout can leave the first request committed. CI runs at 02:23 UTC, away from the hourly reset.

In UI tests, `pages/` holds workflows and `components/` holds reusable editor, activity chooser and menu operations. Baseline roles cache in-memory storage state per Pytest worker, and each test opens a fresh browser context. Logout must obtain a dedicated session so its server-side logout cannot invalidate cached sessions. API setup creates courses, users and enrolments. When no standard activity creation endpoint is exposed, course-specific activity setup uses teacher UI. Course deletion is the cleanup boundary for its activities. Locator checks and retrying Playwright assertions wait on concrete application states. Code records CSS exceptions where Moodle repeats labels or encapsulates its editor.

## Accessibility and AI

Axe violations are attached by surface to Allure with their impact and selector targets. A baseline fingerprint uses the rule ID and target selector, scoped to a page surface. Start with an empty baseline. Review and document a known reproducible violation before baselining it. New critical violations fail the test and lesser impacts remain visible.

Five lesson files are the only content source. The mock assistant resolves a curated heading or session follow-up and returns a verbatim lesson excerpt. The live adapter gives the provider two permitted excerpts and accepts only the expected exact excerpt. Hidden HTML comments never enter retrieval. Provider errors fail closed. Session state is bounded, local and ephemeral. It is not authenticated and is suitable only for the assessment deployment. Do not put confidential material in the corpus. The evaluation checks golden facts, citations, refusals and latency without free-text similarity judgments. A calibrated LLM judge is useful for large qualitative paraphrase sets with human spot checks. Deterministic criteria remain appropriate for schema, exact quotes, refusals and response limits.

## CI and results

The workflow runs on PRs, pushes to main and a nightly schedule. Ruff, Black and mypy precede Newman and AI. Configured browser and live Moodle API jobs run after Newman. Local AI and HTTP contract tests run without Moodle secrets. Configured Moodle runs use a Playwright Python image pinned to the Python package version. Each browser is split into three deterministic CI shards, each with two xdist workers. Shards spread work across machines. Workers run tests concurrently within a machine. Reports include self-contained pytest HTML, Allure raw results, JUnit and failure evidence. CI uploads a merged HTML index. Nightly alone runs live provider tests. Configure environment variables and GitHub secrets with names in the workflow. Raw UI recordings upload automatically on private repositories. To render Allure locally with the Allure CLI, run `allure generate reports/offline/allure --clean -o reports/allure-html`. Public repositories require explicit UPLOAD_MOODLE_EVIDENCE opt-in after reviewing artifact sensitivity.

Import both files under `postman/`, configure the environment and run the collection with Newman. It acquires a token or uses a preprovisioned token, chains the created course ID, checks cleanup and verifies absence. Newman's JSON report can expose variables or request bodies. Prefer JUnit and treat it as private until reviewed.

See [COVERAGE.md](COVERAGE.md), [VERIFICATION.md](VERIFICATION.md), [TEST_STRATEGY.md](TEST_STRATEGY.md), [DEBUGGING.md](DEBUGGING.md) and [INTERVIEW.md](INTERVIEW.md).


## GitHub upload and submission

1. Run both local browser commands and review each report. Keep local reports and browser evidence private until reviewed.
2. Create an empty GitHub repository. Start with private visibility while checking the staged files. Make it public for the assessment once the contents and artifacts are ready. Open PowerShell in **Assessment** and run the following commands with your own repository URL.

```powershell
git init -b main
git add .gitignore .env.example requirements.txt pyproject.toml conftest.py api fixtures pages components data ai utils
git diff --cached --stat
git commit -m "Add Python Playwright framework and study assistant"
git add tests tools docker compose.yaml .dockerignore postman .github
git diff --cached --stat
git commit -m "Add assessment suites and Moodle provisioning"
git add README.md COVERAGE.md REQUIREMENTS_TRACEABILITY.md VERIFICATION.md TEST_STRATEGY.md DEBUGGING.md INTERVIEW.md bugs
git status --short
git commit -m "Document assessment coverage and verification"
git remote add origin https://github.com/YOUR-ACCOUNT/YOUR-REPO.git
git push -u origin main
```

3. In **Settings → Secrets and variables → Actions**, add `MOODLE_URL` as a repository variable for a dedicated instance reachable from the GitHub runner. Add each role password as a secret, along with optional `MOODLE_ADMIN_TOKEN` and nightly `AI_API_KEY`. A loopback address on your PC is suitable for local runs. Configure an authorized hosted target or adapt the workflow to a self-hosted runner for CI integration.
4. In **Actions → EduBridge assessment**, choose **Run workflow** and inspect the job summaries and artifacts. Fork PRs without secrets run the offline checks.
5. Before submitting, confirm the linked README, traceability, debugging analysis, strategy, verification and bug evidence. Verify browser and API outcomes against a provisioned instance, inspect the Newman and AI reports, and report any outstanding checks separately from passing results. Email the public repository and green Actions run links once available.

For the interview, see [INTERVIEW.md](INTERVIEW.md). Begin with the normal Pytest entry points, then walk through role state, one isolated course flow, Moodle's HTTP 200 error handling and the deterministic AI report.
