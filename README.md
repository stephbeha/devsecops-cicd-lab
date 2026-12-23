# End-to-End DevSecOps CI/CD Pipeline

A shift-left DevSecOps lab demonstrating how to secure a containerized Python Flask REST API with automated security gates in **GitHub Actions** — validated against both a hardened `main` branch (all checks passing) and an intentionally vulnerable `demo/vulnerable` branch (merge blocked).

## Pipeline Architecture

```mermaid
flowchart LR
    A["Push / Pull Request"] --> B["Secret Scan (Gitleaks)"]
    A --> C["SAST (Bandit + Semgrep)"]
    A --> D["SCA & IaC (Trivy + Hadolint)"]
    A --> E["Tests + Docker Build + Trivy Image + SBOM"]
    E --> F["DAST (OWASP ZAP Baseline)"]
    B --> G{"Merge Gate"}
    C --> G
    D --> G
    F --> G
```

## Security Gates

| Stage | Tool(s) | Scope | Failure Policy | Artifact |
| :--- | :--- | :--- | :--- | :--- |
| **Secret Scanning** | Gitleaks (`gitleaks-action@v2`) | Full Git history (`fetch-depth: 0`) | Fail on detected secret | `gitleaks-results.sarif` |
| **SAST** | Bandit + Semgrep (`p/python`, `p/flask`, `p/owasp-top-ten`) | `app/` source code | Fail on Medium/High (Bandit) or any rule match (Semgrep) | `sast-reports` |
| **SCA & IaC** | Hadolint + Trivy FS + Trivy Config | `Dockerfile`, `requirements.txt`, repo config | Fail on Hadolint `error`, Trivy `CRITICAL,HIGH` (fixable) | Action logs |
| **Test, Build & SBOM** | `pytest` + Docker + Trivy Image | Unit tests & built container image | Fail on test failure or fixable `CRITICAL,HIGH` CVEs | `sbom-cyclonedx`, `docker-image` |
| **DAST** | OWASP ZAP Baseline (`zap-baseline.py`) | Live running container (`127.0.0.1:5000`) | Fail on ZAP `FAIL` rules (`-I` ignores warnings) | `zap-dast-report` |
| **Dependency Hygiene** | Dependabot | `pip`, `docker`, `github-actions` | Automated weekly update PRs | Pull requests |

> The workflow uses **least-privilege permissions** (`permissions: contents: read`) and passes the exact built container artifact from `build-scan-sbom` to `dast` (*build once, scan and test the same artifact*).

## Application & Container Hardening

- **SQL injection prevention:** Parameterized SQLite queries (`?` placeholders) in `app/db.py` and `app/main.py` — verified by `test_sqli_payload_is_neutralized`.
- **Input validation:** Strict title (1–100 chars) and content (1–1000 chars) validation on `POST /notes`.
- **HTTP security headers** on every response:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'`
  - `Permissions-Policy: geolocation=(), microphone=(), camera=()`
- **Safe defaults:** `DEBUG = False`, `SECRET_KEY` read from environment with `secrets.token_hex(32)` fallback, WSGI server (`gunicorn`) instead of Flask's dev server.
- **Hardened Dockerfile:**
  - Multi-stage build using `python:3.12-slim` (smaller attack surface, no build cache in runtime layer)
  - Dedicated non-root runtime user (`uid=999(appuser)`)
  - Built-in `HEALTHCHECK` against `/health`
  - Minimal build context via `.dockerignore`

## Validation: Passing vs. Blocked

| Branch / Commit | Result | Purpose |
| :--- | :--- | :--- |
| `main` | **All 5 stages passing** | Clean, hardened baseline + SBOM & ZAP report artifacts |
| `demo/vulnerable` (`0c1d7b8`) | **Blocked by CI gates** | Introduces SQLi, command injection (`shell=True`), fake hardcoded key, `requests==2.19.1` (CVEs), and root container (`# USER appuser`) |

See [docs/REMEDIATION_REPORT.md](docs/REMEDIATION_REPORT.md) for the full vulnerability-to-control mapping and real-world troubleshooting notes.

## Repository Structure

```text
devsecops-cicd-lab/
├── .github/
│   ├── dependabot.yml           # Weekly automated dependency updates
│   └── workflows/
│       └── devsecops.yml        # 5-stage DevSecOps pipeline
├── app/
│   ├── __init__.py
│   ├── db.py                    # Parameterized SQLite layer
│   └── main.py                  # Hardened Flask REST API
├── docs/
│   └── REMEDIATION_REPORT.md    # Finding mapping, fixes & lessons learned
├── tests/
│   └── test_app.py              # Functional, header & SQLi unit tests
├── .dockerignore
├── .gitignore
├── Dockerfile                   # Multi-stage, non-root container
├── pyproject.toml               # pytest configuration
├── requirements.txt
└── SECURITY.md                  # Vulnerability reporting policy
```

## Run Locally

```bash
# 1. Run unit tests
python3 -m pytest -v

# 2. Build the hardened container
docker build -t devsecops-notes:local .

# 3. Run and verify headers + non-root user
docker run -d --name notes-test -p 127.0.0.1:5000:5000 devsecops-notes:local
curl -i http://127.0.0.1:5000/health
docker exec notes-test id
# -> uid=999(appuser) gid=999(appuser) groups=999(appuser)

# 4. Clean up
docker rm -f notes-test
```

## Key Lessons Learned

1. **Supply-chain / action tag pinning:** The initial workflow referenced `aquasecurity/trivy-action@0.28.0`, which could not be resolved; updating to `aquasecurity/trivy-action@v0.36.0` (with the `v` prefix) resolved both SCA and image scanning jobs.
2. **Gitleaks root-commit edge case:** On the very first push containing the repository's root commit (`ea114e0`), `gitleaks-action@v2` failed when evaluating `<root>^..<head>` because the initial commit has no parent. Subsequent pushes scan cleanly with zero leaks.
3. **Shift-left triage:** Keeping an isolated `demo/vulnerable` branch proves that CI gates fail closed on real risk classes rather than acting as passive checklists.
