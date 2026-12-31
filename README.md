# AIapply

Job discovery and application preparation for Dev / AI internships in Hanoi. The current campaign is **review only**: it can check public job pages, assess fit, prepare a tailored CV draft, and write a report for the candidate. It does not submit applications, upload files, or contact employers.

The candidate profile, factual claim sources, and operating rules are in [AGENTS.md](AGENTS.md), [docs/AI_CONTEXT.md](docs/AI_CONTEXT.md), and [candidate/facts.yaml](candidate/facts.yaml). The user guide is [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

## Candidate material

- Source resume: `candidate/master_resume.md`
- Evidence ledger: `candidate/facts.yaml`
- Tailored starting CVs: `candidate/cv_*.md`
- Public PDFs: `output/pdf/`
- Campaign watchlist: `campaign/companies.csv` (100 employer targets; not a ranking or 100 open vacancies)
- Curated leads and review state: `campaign/opportunities.json`

The public CVs include the candidate-approved phone number and email, and omit date of birth. Only sourced experience and skills should be used. Availability is about five sessions per week; hours per session and start date are unspecified. VNPT is recorded as already applied; Viettel is excluded by request.

## Runtime

Python runs model requests through the **OpenCode v2 CLI** with `opencode/deepseek-v4.1-flash-free`. OpenCode is started per request in standalone mode; its text-only agent has no tools. The process is closed at the end of the request, and the app does not keep an OpenCode server running. The provider's free quota still applies; quota errors are reported without switching models or making a direct HTTP fallback.

Install dependencies and configure the local model key:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
cp .env.example .env
```

Set the OpenCode key and executable path in `.env`. Keep `.env`, `config.local.yaml`, `data/original_cv.pdf`, local database files, runtime state, logs, and generated run reports out of Git.

## Review workflow

Run the local triage without calling the model or scanning more career pages:

```sh
.venv/bin/python main.py review --no-model --skip-company-scan
```

Create tailored drafts for eligible leads with OpenCode:

```sh
.venv/bin/python main.py review
```

Reports are written to `reports/runs/latest.html` and companion Markdown/JSON files. Unknown schedule, location, internship status, hours, or vacancy status stays on hold. For the full workflow and evidence rules, see [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

Add a public job URL for later review:

```sh
.venv/bin/python main.py add-job 'https://company.example/jobs/123' 'Company' 'Software Engineer Intern'
```

The command records the link only. It does not apply or infer missing eligibility facts. The career-page checker uses a small rotating batch of public pages:

```sh
.venv/bin/python scripts/check_company_links.py
```

## Background on macOS

To deploy the repository version to the lightweight hourly LaunchAgent:

```sh
.venv/bin/python scripts/background.py install --interval 3600
```

The runtime is installed under `~/Library/Application Support/AIapply` and exits between runs. Reinstall after changing the source profile, code, or configuration. See the user guide for viewing reports and removing the LaunchAgent.

## Safety and scope

The current config sets `applications.mode: review_only`, `allow_submit: false`, and `dry_run: true`. `submit-ready` refuses to run while review-only or submission-disabled. Do not relax these settings as part of a discovery or review run. The campaign watchlist contains 100 employers to monitor; it does not mean all are large by an official ranking or currently recruiting a matching part-time intern. A human must verify the live listing and review each draft.

The project is based on [Dharma-aaryan/Job-Agent](https://github.com/Dharma-aaryan/Job-Agent), snapshot `628c203`; see [docs/UPSTREAM_README.md](docs/UPSTREAM_README.md).

## Tests

```sh
.venv/bin/python -m unittest discover -s tests -v
```
